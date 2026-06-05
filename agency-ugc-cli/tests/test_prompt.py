"""Tests for the UGC prompt writer."""

from __future__ import annotations

from agency.models import BrandRow
from agency.prompt import build_prompt

ROW = BrandRow(
    brand="Lumen Skincare",
    product="Vitamin C Serum",
    angle="visible glow in 7 days",
    actor_id="actor_001",
)


def test_prompt_mentions_brand_and_product() -> None:
    text = build_prompt(ROW)
    assert "Lumen Skincare" in text
    assert "Vitamin C Serum" in text


def test_prompt_uses_the_angle() -> None:
    text = build_prompt(ROW)
    assert "Visible glow in 7 days" in text  # angle capitalized into the hook


def test_prompt_is_deterministic() -> None:
    assert build_prompt(ROW) == build_prompt(ROW)


def test_prompt_has_a_call_to_action() -> None:
    text = build_prompt(ROW).lower()
    assert "link" in text


def test_prompt_handles_trailing_period_in_angle() -> None:
    row = ROW.model_copy(update={"angle": "works fast."})
    text = build_prompt(row)
    assert "Works fast —" in text  # period stripped, no double punctuation
