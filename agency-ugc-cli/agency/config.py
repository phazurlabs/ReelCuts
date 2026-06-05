"""Runtime configuration, loaded from the environment / .env file."""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()  # populate os.environ from a local .env if present


class Settings(BaseModel):
    """All knobs the CLI needs, resolved from the environment."""

    arcads_api_key: str | None = None
    arcads_cost_per_video: float = 1.0
    supabase_url: str | None = None
    supabase_key: str | None = None
    supabase_bucket: str = "ugc-videos"

    # Where the local (--fake) backend keeps its SQLite db and video files.
    local_dir: Path = Path(".agency")

    @property
    def has_arcads(self) -> bool:
        return bool(self.arcads_api_key)

    @property
    def has_supabase(self) -> bool:
        return bool(self.supabase_url and self.supabase_key)


def _get_float(env: dict[str, str], key: str, default: float) -> float:
    raw = env.get(key)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def load_settings(env: dict[str, str] | None = None) -> Settings:
    """Build Settings from environment variables."""
    import os

    env = dict(os.environ) if env is None else env
    return Settings(
        arcads_api_key=env.get("ARCADS_API_KEY") or None,
        arcads_cost_per_video=_get_float(env, "ARCADS_COST_PER_VIDEO", 1.0),
        supabase_url=env.get("SUPABASE_URL") or None,
        supabase_key=env.get("SUPABASE_KEY") or None,
        supabase_bucket=env.get("SUPABASE_BUCKET") or "ugc-videos",
    )
