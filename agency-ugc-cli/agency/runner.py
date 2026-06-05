"""The per-row pipeline: prompt -> Arcads render -> upload -> persist.

Rows are independent. `run_all` catches per-row failures so one bad product
never stops the rest.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from agency.arcads import ArcadsRenderClient
from agency.models import BrandRow, Generation
from agency.prompt import build_prompt
from agency.store import Store


@dataclass
class RowOutcome:
    """Result of processing a single CSV row."""

    row: BrandRow
    ok: bool
    generation_id: str | None = None
    video_url: str | None = None
    error: str | None = None


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "item"


def run_row(row: BrandRow, arcads: ArcadsRenderClient, store: Store) -> RowOutcome:
    """Process one product end-to-end.

    Writes a `generations` row up front (status=rendering) so failures are
    still recorded, then renders, uploads, and flips the row to rendered.
    """
    prompt = build_prompt(row)
    store.ensure_brand(row.brand)

    gen = Generation(
        brand=row.brand,
        product=row.product,
        prompt=prompt,
        status="rendering",
    )
    gen_id = store.insert_generation(gen)

    try:
        result = arcads.render(row.actor_id, prompt)
        store.update_generation(
            gen_id,
            arcads_job_id=result.job_id,
            cost_usd=result.cost_usd,
        )

        data = arcads.download(result.video_url)
        filename = f"{_slug(row.brand)}/{_slug(row.product)}-{result.job_id}.mp4"
        public_url = store.upload_video(data, filename)

        store.update_generation(
            gen_id,
            video_url=public_url,
            status="rendered",
        )
        return RowOutcome(
            row=row, ok=True, generation_id=gen_id, video_url=public_url
        )
    except Exception as exc:  # noqa: BLE001 - record any failure, never abort the run
        store.update_generation(gen_id, status="failed")
        return RowOutcome(row=row, ok=False, generation_id=gen_id, error=str(exc))


def run_all(
    rows: list[BrandRow],
    arcads: ArcadsRenderClient,
    store: Store,
    on_event: object = None,
) -> list[RowOutcome]:
    """Process every row, isolating failures.

    `on_event` may be a callable(stage: str, row: BrandRow, outcome | None) used
    for progress output; it is optional so the loop stays easy to unit test.
    """
    outcomes: list[RowOutcome] = []
    for row in rows:
        if callable(on_event):
            on_event("start", row, None)
        outcome = run_row(row, arcads, store)
        outcomes.append(outcome)
        if callable(on_event):
            on_event("done", row, outcome)
    return outcomes
