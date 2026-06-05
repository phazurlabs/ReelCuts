"""Typed domain models shared across the CLI."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

# A generation moves through these states. Const tuple instead of an Enum,
# per the repo's TypeScript-flavoured "no enums" convention.
Status = Literal["pending", "rendering", "rendered", "failed", "approved", "rejected"]

STATUSES: tuple[Status, ...] = (
    "pending",
    "rendering",
    "rendered",
    "failed",
    "approved",
    "rejected",
)


class BrandRow(BaseModel):
    """One row of the input CSV."""

    brand: str
    product: str
    angle: str
    actor_id: str


class Generation(BaseModel):
    """A row in the `generations` table."""

    id: str | None = None
    brand: str
    product: str
    prompt: str
    arcads_job_id: str | None = None
    video_url: str | None = None
    cost_usd: float = 0.0
    status: Status = "pending"
    created_at: datetime | None = None


class RenderResult(BaseModel):
    """What the Arcads client returns once a render is complete."""

    job_id: str
    video_url: str
    cost_usd: float = Field(default=0.0)
