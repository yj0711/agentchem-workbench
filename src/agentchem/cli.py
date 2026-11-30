"""AgentChem CLI: seed the knowledge base and query it without the API."""
from __future__ import annotations

import json
from pathlib import Path

import typer

from agentchem.backend.container import Container

app = typer.Typer(help="AgentChem command line", no_args_is_help=True)

_SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample_data"


@app.command()
def seed() -> None:
    """Ingest everything in sample_data/ into the knowledge base."""
    c = Container()
    if not _SAMPLE_DIR.exists():
        typer.echo(f"no sample dir at {_SAMPLE_DIR}")
        raise typer.Exit(1)
    for path in sorted(_SAMPLE_DIR.iterdir()):
        if path.is_file():
            doc = c.ingestion.ingest(path.name, path.read_bytes())
            typer.echo(f"ingested {path.name}: {doc.n_chunks} chunks")


@app.command()
def ask(query: str, smiles: str = "", auto_seed: bool = True,
        record: Path | None = None) -> None:
    """Ask a question. Use --record for JSON or --no-auto-seed to verify stored data."""
    c = Container()
    c.rehydrate()
    if auto_seed and c.store.size() == 0 and _SAMPLE_DIR.exists():
        for path in sorted(_SAMPLE_DIR.iterdir()):
            if path.is_file():
                c.ingestion.ingest(path.name, path.read_bytes())
    payload: dict = {"smiles": smiles} if smiles else {}
    # Attach CSV bytes only when the question looks tabular, so knowledge
    # questions route to retrieval/summarization instead of the analytics agent.
    tabular = ("experiment", "csv", "anomal", "best", "worst", "statistic",
               "mean", "average", "compare", "dataset", "row", "column")
    csv_files = list(_SAMPLE_DIR.glob("*.csv")) if _SAMPLE_DIR.exists() else []
    if csv_files and any(t in query.lower() for t in tabular):
        payload["csv_bytes"] = csv_files[0].read_bytes()
    ans = c.orchestrator.handle(query, payload)
    if record is not None:
        record.write_text(ans.model_dump_json(indent=2), encoding="utf-8")
    typer.echo(f"\nRoute: {ans.agent_route[0]}  (confidence {ans.confidence})")
    typer.echo(f"\n{ans.answer}\n")
    if ans.citations:
        typer.echo("Sources:")
        for cit in ans.citations:
            loc = f"p.{cit.page}" if cit.page else (cit.section or "")
            typer.echo(f"  - {cit.filename} {loc} (score {cit.score})")
    typer.echo(f"\nlatency={ans.latency_ms}ms tokens={ans.tokens_used}")


@app.command()
def stats() -> None:
    """Print knowledge-base counts as JSON."""
    c = Container()
    d, ch = c.repo.count()
    typer.echo(json.dumps({"documents": d, "chunks": ch}))


if __name__ == "__main__":
    app()
