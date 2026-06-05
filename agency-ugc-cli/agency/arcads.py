"""Arcads client: kick off an actor render, poll it, fetch the video.

Two implementations behind one tiny surface:

- `ArcadsClient` talks to the official Arcads API over HTTPS.
- `FakeArcadsClient` produces a tiny local MP4 so the whole pipeline can be
  exercised end-to-end without a key or network access.

Endpoint paths and field names live in the constants below. They follow the
documented Arcads external API (https://external-api.arcads.ai, actor/script
UGC pipeline). If Arcads changes a path or field name, fix it here — nothing
else in the codebase needs to know.
"""

from __future__ import annotations

import time
from typing import Protocol

import httpx

from agency.models import RenderResult

# --- Arcads API surface (single source of truth) ----------------------------
BASE_URL = "https://external-api.arcads.ai"
CREATE_PATH = "/v1/videos"  # POST: start a render from an actor + script
STATUS_PATH = "/v1/videos/{job_id}"  # GET: poll a render

# Response field names.
FIELD_JOB_ID = "id"
FIELD_STATUS = "status"
FIELD_VIDEO_URL = "videoUrl"
FIELD_COST = "costUsd"

# Status strings.
STATUS_DONE = {"generated", "completed", "done", "ready"}
STATUS_FAILED = {"failed", "error", "canceled"}


class ArcadsError(RuntimeError):
    """Any non-recoverable failure talking to Arcads."""


class ArcadsRenderClient(Protocol):
    """Minimal surface the runner depends on."""

    def render(self, actor_id: str, script: str) -> RenderResult: ...

    def download(self, video_url: str) -> bytes: ...


class ArcadsClient:
    """Real Arcads API client."""

    def __init__(
        self,
        api_key: str,
        cost_per_video: float = 1.0,
        *,
        base_url: str = BASE_URL,
        poll_interval: float = 5.0,
        timeout: float = 600.0,
    ) -> None:
        self._cost_per_video = cost_per_video
        self._poll_interval = poll_interval
        self._timeout = timeout
        # Arcads authenticates with the API key as the HTTP Basic username.
        self._http = httpx.Client(
            base_url=base_url,
            auth=(api_key, ""),
            timeout=30.0,
            headers={"Accept": "application/json"},
        )

    def render(self, actor_id: str, script: str) -> RenderResult:
        """Start a render, poll until it finishes, return the video URL + cost."""
        job_id = self._create(actor_id, script)
        return self._poll(job_id)

    def _create(self, actor_id: str, script: str) -> str:
        resp = self._http.post(
            CREATE_PATH,
            json={"actorId": actor_id, "script": script},
        )
        self._raise_for_status(resp, "create render")
        data = resp.json()
        job_id = data.get(FIELD_JOB_ID)
        if not job_id:
            raise ArcadsError(f"Arcads create response had no '{FIELD_JOB_ID}': {data}")
        return str(job_id)

    def _poll(self, job_id: str) -> RenderResult:
        deadline = time.monotonic() + self._timeout
        while True:
            resp = self._http.get(STATUS_PATH.format(job_id=job_id))
            self._raise_for_status(resp, f"poll render {job_id}")
            data = resp.json()
            status = str(data.get(FIELD_STATUS, "")).lower()

            if status in STATUS_DONE:
                url = data.get(FIELD_VIDEO_URL)
                if not url:
                    raise ArcadsError(f"Render {job_id} done but no video URL: {data}")
                cost = data.get(FIELD_COST)
                return RenderResult(
                    job_id=job_id,
                    video_url=str(url),
                    cost_usd=float(cost) if cost is not None else self._cost_per_video,
                )
            if status in STATUS_FAILED:
                raise ArcadsError(f"Render {job_id} failed (status={status}): {data}")

            if time.monotonic() > deadline:
                raise ArcadsError(f"Render {job_id} timed out after {self._timeout:.0f}s")
            time.sleep(self._poll_interval)

    def download(self, video_url: str) -> bytes:
        resp = httpx.get(video_url, timeout=self._timeout, follow_redirects=True)
        self._raise_for_status(resp, "download video")
        return resp.content

    @staticmethod
    def _raise_for_status(resp: httpx.Response, what: str) -> None:
        if resp.is_success:
            return
        body = resp.text[:500]
        raise ArcadsError(f"Arcads {what} failed: HTTP {resp.status_code} {body}")


class FakeArcadsClient:
    """Offline stand-in that fabricates a tiny MP4 so the pipeline can run."""

    def __init__(self, cost_per_video: float = 1.0) -> None:
        self._cost_per_video = cost_per_video
        self._counter = 0

    def render(self, actor_id: str, script: str) -> RenderResult:
        self._counter += 1
        job_id = f"fake-{actor_id}-{self._counter:03d}"
        # A "video_url" the fake download() understands: fake://<job_id>
        return RenderResult(
            job_id=job_id,
            video_url=f"fake://{job_id}",
            cost_usd=self._cost_per_video,
        )

    def download(self, video_url: str) -> bytes:
        # Smallest valid-ish MP4 header so the bytes look like a real file.
        return _FAKE_MP4


def build_arcads(
    *, fake: bool, api_key: str | None, cost_per_video: float
) -> ArcadsRenderClient:
    """Pick the real or fake Arcads client."""
    if fake or not api_key:
        return FakeArcadsClient(cost_per_video=cost_per_video)
    return ArcadsClient(api_key=api_key, cost_per_video=cost_per_video)


# A minimal MP4 ftyp box — enough bytes to upload/store as a real file.
_FAKE_MP4 = bytes.fromhex(
    "0000001c66747970697336"  # ftyp box header + 'isom'-ish
    "6f6d000000016973366d70343100000008667265"
) + b"\x00" * 64
