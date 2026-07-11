from __future__ import annotations

import json
from pathlib import Path

import typer
from dotenv import load_dotenv

from llm_logic import compare_texts_sync
from llm_logic.explanation.human import explain_result_human_sync
from llm_logic.extraction.schema import Lemma
from llm_logic.llm.factory import create_provider
from llm_logic.types import Verdict

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    context_settings={"help_option_names": ["--help"]},
)

VERDICT_EXIT_CODES = {
    Verdict.COMPATIBLE: 0,
    Verdict.NON_COMPATIBLE: 1,
    Verdict.NON_RELATED: 2,
}


def _read_text(value: str | None, file_path: Path | None) -> str:
    if value and file_path:
        raise typer.BadParameter("Provide either --text-* or --file-*, not both.")
    if file_path:
        return file_path.read_text(encoding="utf-8").strip()
    if value:
        return value.strip()
    raise typer.BadParameter("One of --text-* or --file-* is required.")


def _format_lemma(lemma: Lemma) -> str:
    polarity = "true" if lemma.polarity else "false"
    if lemma.object:
        line = f"{lemma.predicate}({lemma.subject}, {lemma.object}) = {polarity}"
    else:
        line = f"{lemma.predicate}({lemma.subject}) = {polarity}"
    if lemma.raw:
        return f"{line}\n    raw: {lemma.raw}"
    return line


def _print_lemmas(label: str, lemmas: list[Lemma]) -> None:
    typer.echo(f"{label} ({len(lemmas)}):")
    if not lemmas:
        typer.echo("  (none)")
        return
    for index, lemma in enumerate(lemmas, start=1):
        typer.echo(f"  [{index}] {_format_lemma(lemma)}")


def _print_relation_summary(result) -> None:
    shared = ", ".join(result.overlapping_atoms) if result.overlapping_atoms else "(none)"
    conflicting = ", ".join(result.conflicting_atoms) if result.conflicting_atoms else "(none)"
    typer.echo(f"shared_relations: {shared}")
    typer.echo(f"conflicting_relations: {conflicting}")


@app.callback(invoke_without_command=True)
def compare(
    text_a: str | None = typer.Option(None, "--text-a", help="Longer reference text."),
    text_b: str | None = typer.Option(None, "--text-b", help="Shorter text to compare."),
    file_a: Path | None = typer.Option(None, "--file-a", help="File containing text A."),
    file_b: Path | None = typer.Option(None, "--file-b", help="File containing text B."),
    provider: str | None = typer.Option(None, "--provider", help="LLM provider override."),
    model: str | None = typer.Option(None, "--model", help="Model name override."),
    base_url: str | None = typer.Option(None, "--base-url", help="Base URL for compatible providers."),
    api_key: str | None = typer.Option(None, "--api-key", help="API key override."),
    as_json: bool = typer.Option(False, "--json", help="Print machine-readable JSON output."),
    human: bool = typer.Option(
        False,
        "--human",
        "-h",
        help="Explain the verdict in plain language (uses an extra LLM call for non_compatible).",
    ),
    human_only: bool = typer.Option(
        False,
        "--human-only",
        help="Print only the human explanation (implies --human).",
    ),
) -> None:
    """Compare two texts and print a compatibility verdict."""
    load_dotenv()

    if human_only:
        human = True

    resolved_a = _read_text(text_a, file_a)
    resolved_b = _read_text(text_b, file_b)
    selected_provider = create_provider(
        provider=provider,
        model=model,
        base_url=base_url,
        api_key=api_key,
    )

    result = compare_texts_sync(resolved_a, resolved_b, provider=selected_provider)
    human_explanation = (
        explain_result_human_sync(
            result,
            text_a=resolved_a,
            text_b=resolved_b,
            provider=selected_provider,
        )
        if human
        else None
    )

    if as_json:
        if human_only:
            typer.echo(json.dumps({"human_explanation": human_explanation}, indent=2))
        else:
            payload = result.to_cli_dict()
            if human_explanation is not None:
                payload["human_explanation"] = human_explanation
            typer.echo(json.dumps(payload, indent=2))
    elif human_only:
        if human_explanation is not None:
            typer.echo(human_explanation)
    else:
        typer.echo(f"verdict: {result.verdict.value}")
        if human_explanation is not None:
            typer.echo(human_explanation)
        else:
            if result.explanation:
                typer.echo(f"explanation: {result.explanation}")
            typer.echo("")
            _print_relation_summary(result)
        typer.echo("")
        _print_lemmas("lemmas_a", result.lemmas_a)
        typer.echo("")
        _print_lemmas("lemmas_b", result.lemmas_b)

    raise typer.Exit(code=VERDICT_EXIT_CODES[result.verdict])


if __name__ == "__main__":
    app()
