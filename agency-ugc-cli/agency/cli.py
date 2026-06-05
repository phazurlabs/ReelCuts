"""`agency` — turn a CSV of products into Arcads UGC videos in Supabase.

Commands:
  agency run [CSV]   render every row, store videos + generations
  agency review      approve/reject pending renders (human gate)
  agency status      print a table of all generations
  agency init-db     print the SQL migration (apply it to Supabase)
"""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from agency.arcads import ArcadsRenderClient, build_arcads
from agency.config import load_settings
from agency.csv_loader import CsvError, load_rows
from agency.models import STATUSES, BrandRow, Status
from agency.prompt import build_prompt
from agency.runner import RowOutcome, run_all
from agency.store import Store, build_store

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Turn a CSV of products into Arcads UGC videos stored in Supabase.",
)
console = Console()

# A global --fake toggle, resolved in the callback and stashed on the context.
FAKE_OPTION = typer.Option(
    False,
    "--fake",
    help="Use offline stand-ins for Arcads + Supabase (no key/network needed).",
)


@app.callback()
def main(ctx: typer.Context, fake: bool = FAKE_OPTION) -> None:
    """Resolve settings once and decide real-vs-fake backends."""
    settings = load_settings()
    use_fake = fake or not (settings.has_arcads and settings.has_supabase)
    ctx.obj = {"settings": settings, "fake": use_fake, "explicit_fake": fake}


def _backends(ctx: typer.Context) -> tuple[ArcadsRenderClient, Store]:
    settings = ctx.obj["settings"]
    fake: bool = ctx.obj["fake"]
    if fake and not ctx.obj["explicit_fake"]:
        console.print(
            "[yellow]No Arcads/Supabase credentials found — running in "
            "--fake mode (local SQLite + files).[/yellow]"
        )
    arcads = build_arcads(
        fake=fake,
        api_key=settings.arcads_api_key,
        cost_per_video=settings.arcads_cost_per_video,
    )
    store = build_store(
        fake=fake,
        supabase_url=settings.supabase_url,
        supabase_key=settings.supabase_key,
        bucket=settings.supabase_bucket,
        local_dir=settings.local_dir,
    )
    return arcads, store


# --- run --------------------------------------------------------------------
@app.command()
def run(
    ctx: typer.Context,
    csv_path: Path = typer.Argument(
        Path("brands.csv"), help="CSV with brand,product,angle,actor_id."
    ),
) -> None:
    """Render every row in CSV and store the videos + generations rows."""
    try:
        rows = load_rows(csv_path)
    except CsvError as exc:
        console.print(f"[red]CSV error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    arcads, store = _backends(ctx)
    console.print(f"Processing [bold]{len(rows)}[/bold] product(s) from {csv_path}...\n")

    def on_event(stage: str, row: BrandRow, outcome: RowOutcome | None) -> None:
        if stage == "start":
            console.print(f"  → {row.brand} — {row.product} ([dim]{row.actor_id}[/dim])")
        elif outcome is not None:
            if outcome.ok:
                console.print(f"    [green]✓ rendered[/green] {outcome.video_url}")
            else:
                console.print(f"    [red]✗ failed[/red] {outcome.error}")

    outcomes = run_all(rows, arcads, store, on_event=on_event)

    ok = sum(1 for o in outcomes if o.ok)
    failed = len(outcomes) - ok
    console.print(
        f"\nDone: [green]{ok} rendered[/green], "
        f"[red]{failed} failed[/red]. Run [bold]agency status[/bold] to see them."
    )
    if failed and ok == 0:
        raise typer.Exit(code=1)


# --- review -----------------------------------------------------------------
@app.command()
def review(ctx: typer.Context) -> None:
    """Walk pending (rendered) generations and approve or reject each."""
    _, store = _backends(ctx)
    pending = store.list_generations(status="rendered")
    if not pending:
        console.print("Nothing to review. (No generations in 'rendered' status.)")
        return

    console.print(f"[bold]{len(pending)}[/bold] generation(s) awaiting review.\n")
    for gen in pending:
        assert gen.id is not None
        console.print(f"[bold]{gen.brand} — {gen.product}[/bold]")
        console.print(f"  url:    {gen.video_url}")
        console.print(f"  cost:   ${gen.cost_usd:.2f}")
        console.print(f"  prompt: [dim]{gen.prompt.splitlines()[0]}[/dim]")
        choice = typer.prompt(
            "  approve / reject / skip", default="skip"
        ).strip().lower()
        if choice in ("a", "approve"):
            store.update_generation(gen.id, status="approved")
            console.print("  [green]→ approved[/green]\n")
        elif choice in ("r", "reject"):
            store.update_generation(gen.id, status="rejected")
            console.print("  [red]→ rejected[/red]\n")
        else:
            console.print("  [dim]→ skipped[/dim]\n")


# --- status -----------------------------------------------------------------
@app.command()
def status(
    ctx: typer.Context,
    status_filter: str | None = typer.Option(
        None, "--status", help=f"Filter by status: {', '.join(STATUSES)}."
    ),
) -> None:
    """Print a table of all generations and their status."""
    _, store = _backends(ctx)

    selected: Status | None = None
    if status_filter is not None:
        if status_filter not in STATUSES:
            console.print(
                f"[red]Unknown status '{status_filter}'.[/red] "
                f"Choose from: {', '.join(STATUSES)}"
            )
            raise typer.Exit(code=1)
        selected = status_filter

    rows = store.list_generations(status=selected)
    if not rows:
        console.print("No generations yet. Run [bold]agency run[/bold] first.")
        return

    table = Table(title="Generations")
    table.add_column("brand")
    table.add_column("product")
    table.add_column("status")
    table.add_column("cost", justify="right")
    table.add_column("video")

    status_color = {
        "rendered": "green",
        "approved": "green",
        "rendering": "yellow",
        "pending": "yellow",
        "failed": "red",
        "rejected": "red",
    }
    total = 0.0
    for gen in rows:
        total += gen.cost_usd
        color = status_color.get(gen.status, "white")
        table.add_row(
            gen.brand,
            gen.product,
            f"[{color}]{gen.status}[/{color}]",
            f"${gen.cost_usd:.2f}",
            (gen.video_url or "—"),
        )
    console.print(table)
    console.print(f"Total: [bold]{len(rows)}[/bold] rows, ${total:.2f} spent.")


# --- init-db ----------------------------------------------------------------
@app.command("init-db")
def init_db() -> None:
    """Print the SQL migration. Apply it in the Supabase SQL editor."""
    migration = Path(__file__).resolve().parent.parent / "migrations" / "0001_init.sql"
    console.print(migration.read_text(encoding="utf-8"))


# --- prompt (handy for slice 3 verification) --------------------------------
@app.command("prompt")
def prompt_cmd(
    csv_path: Path = typer.Argument(Path("brands.csv")),
    row: int = typer.Option(1, "--row", help="1-based row number to preview."),
) -> None:
    """Print the UGC prompt for one CSV row without rendering."""
    try:
        rows = load_rows(csv_path)
    except CsvError as exc:
        console.print(f"[red]CSV error:[/red] {exc}")
        raise typer.Exit(code=1) from exc
    if not (1 <= row <= len(rows)):
        console.print(f"[red]Row {row} out of range (1..{len(rows)}).[/red]")
        raise typer.Exit(code=1)
    selected = rows[row - 1]
    console.print(f"[bold]{selected.brand} — {selected.product}[/bold] "
                  f"([dim]{selected.actor_id}[/dim])\n")
    console.print(build_prompt(selected))


if __name__ == "__main__":
    app()
