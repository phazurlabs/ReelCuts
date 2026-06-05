"""Shared in-memory test doubles for the store and Arcads clients."""

from __future__ import annotations

import uuid
from typing import Any

from agency.arcads import ArcadsError
from agency.models import Generation, RenderResult, Status


class MemoryStore:
    """Store implementation that keeps everything in dicts."""

    def __init__(self) -> None:
        self.brands: set[str] = set()
        self.generations: dict[str, Generation] = {}
        self.uploads: dict[str, bytes] = {}

    def ensure_brand(self, name: str) -> None:
        self.brands.add(name)

    def upload_video(self, data: bytes, filename: str) -> str:
        self.uploads[filename] = data
        return f"memory://{filename}"

    def insert_generation(self, gen: Generation) -> str:
        gen_id = gen.id or str(uuid.uuid4())
        stored = gen.model_copy(update={"id": gen_id})
        self.generations[gen_id] = stored
        return gen_id

    def update_generation(self, gen_id: str, **fields: Any) -> None:
        self.generations[gen_id] = self.generations[gen_id].model_copy(update=fields)

    def list_generations(self, status: Status | None = None) -> list[Generation]:
        items = list(self.generations.values())
        if status is not None:
            items = [g for g in items if g.status == status]
        return items

    def get_generation(self, gen_id: str) -> Generation | None:
        return self.generations.get(gen_id)


class StubArcads:
    """Arcads double; renders succeed unless the actor is in `fail_actors`."""

    def __init__(self, fail_actors: set[str] | None = None) -> None:
        self.fail_actors = fail_actors or set()
        self.calls = 0

    def render(self, actor_id: str, script: str) -> RenderResult:
        self.calls += 1
        if actor_id in self.fail_actors:
            raise ArcadsError(f"boom for {actor_id}")
        return RenderResult(
            job_id=f"job-{self.calls}", video_url=f"https://x/{actor_id}.mp4", cost_usd=1.5
        )

    def download(self, video_url: str) -> bytes:
        return b"\x00\x01\x02video-bytes"
