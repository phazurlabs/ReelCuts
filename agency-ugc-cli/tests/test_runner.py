"""Tests for the per-row pipeline and the CSV loop."""

from __future__ import annotations

from agency.models import BrandRow
from agency.runner import run_all, run_row
from tests.conftest import MemoryStore, StubArcads

ROWS = [
    BrandRow(brand="Acme", product="Widget", angle="saves time", actor_id="actor_1"),
    BrandRow(brand="Acme", product="Gadget", angle="looks cool", actor_id="actor_2"),
]


def test_run_row_persists_video_and_marks_rendered() -> None:
    store = MemoryStore()
    arcads = StubArcads()
    outcome = run_row(ROWS[0], arcads, store)

    assert outcome.ok
    gen = store.get_generation(outcome.generation_id)
    assert gen is not None
    assert gen.status == "rendered"
    assert gen.video_url == "memory://acme/widget-job-1.mp4"
    assert gen.arcads_job_id == "job-1"
    assert gen.cost_usd == 1.5
    assert "Acme" in store.brands
    assert len(store.uploads) == 1


def test_run_all_is_independent_one_failure_does_not_stop_rest() -> None:
    store = MemoryStore()
    arcads = StubArcads(fail_actors={"actor_1"})  # first row fails
    outcomes = run_all(ROWS, arcads, store)

    assert [o.ok for o in outcomes] == [False, True]
    # Both rows are recorded; the failed one is marked failed, not dropped.
    gens = {g.product: g for g in store.list_generations()}
    assert gens["Widget"].status == "failed"
    assert gens["Gadget"].status == "rendered"
    assert len(store.list_generations()) == 2


def test_run_all_emits_progress_events() -> None:
    store = MemoryStore()
    arcads = StubArcads()
    events: list[str] = []
    run_all(ROWS, arcads, store, on_event=lambda stage, row, outcome: events.append(stage))
    assert events.count("start") == 2
    assert events.count("done") == 2


def test_failed_row_still_creates_a_generation_with_prompt() -> None:
    store = MemoryStore()
    arcads = StubArcads(fail_actors={"actor_1"})
    outcome = run_row(ROWS[0], arcads, store)
    assert not outcome.ok
    gen = store.get_generation(outcome.generation_id)
    assert gen is not None
    assert gen.prompt  # prompt recorded even though render failed
    assert gen.status == "failed"
