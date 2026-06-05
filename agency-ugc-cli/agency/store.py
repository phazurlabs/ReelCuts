"""Persistence: brands, generations, and rendered video files.

Two backends behind one Protocol:

- `SupabaseStore` uses supabase-py (Postgres table + Storage bucket).
- `LocalStore` uses a local SQLite db + a folder of files, so the pipeline
  runs end-to-end with no credentials.
"""

from __future__ import annotations

import contextlib
import json
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol, cast

from agency.models import Generation, Status


class Store(Protocol):
    """The persistence surface the CLI depends on."""

    def ensure_brand(self, name: str) -> None: ...

    def upload_video(self, data: bytes, filename: str) -> str: ...

    def insert_generation(self, gen: Generation) -> str: ...

    def update_generation(self, gen_id: str, **fields: Any) -> None: ...

    def list_generations(self, status: Status | None = None) -> list[Generation]: ...

    def get_generation(self, gen_id: str) -> Generation | None: ...


# --- Supabase backend -------------------------------------------------------
class SupabaseStore:
    """Real backend: Supabase Postgres + Storage."""

    def __init__(self, url: str, key: str, bucket: str) -> None:
        from supabase import create_client

        self._client = create_client(url, key)
        self._bucket = bucket
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        try:
            self._client.storage.get_bucket(self._bucket)
        except Exception:  # noqa: BLE001 - bucket missing or not listable
            with contextlib.suppress(Exception):  # already exists / race
                self._client.storage.create_bucket(self._bucket, options={"public": True})

    def ensure_brand(self, name: str) -> None:
        self._client.table("brands").upsert(
            {"name": name}, on_conflict="name"
        ).execute()

    def upload_video(self, data: bytes, filename: str) -> str:
        self._client.storage.from_(self._bucket).upload(
            path=filename,
            file=data,
            file_options={"content-type": "video/mp4", "upsert": "true"},
        )
        return self._client.storage.from_(self._bucket).get_public_url(filename)

    def insert_generation(self, gen: Generation) -> str:
        payload = _generation_to_row(gen)
        payload.pop("id", None)
        payload.pop("created_at", None)
        resp = self._client.table("generations").insert(payload).execute()
        data = cast(list[dict[str, Any]], resp.data)
        return str(data[0]["id"])

    def update_generation(self, gen_id: str, **fields: Any) -> None:
        self._client.table("generations").update(fields).eq("id", gen_id).execute()

    def list_generations(self, status: Status | None = None) -> list[Generation]:
        query = self._client.table("generations").select("*").order(
            "created_at", desc=True
        )
        if status is not None:
            query = query.eq("status", status)
        resp = query.execute()
        data = cast(list[dict[str, Any]], resp.data)
        return [_row_to_generation(row) for row in data]

    def get_generation(self, gen_id: str) -> Generation | None:
        resp = (
            self._client.table("generations").select("*").eq("id", gen_id).execute()
        )
        data = cast(list[dict[str, Any]], resp.data)
        if not data:
            return None
        return _row_to_generation(data[0])


# --- Local backend ----------------------------------------------------------
class LocalStore:
    """Offline backend: SQLite + a folder of video files."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._videos = root / "videos"
        self._videos.mkdir(parents=True, exist_ok=True)
        self._db_path = root / "agency.db"
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            create table if not exists brands (
                id text primary key,
                name text unique not null
            );
            create table if not exists generations (
                id text primary key,
                brand text not null,
                product text not null,
                prompt text not null,
                arcads_job_id text,
                video_url text,
                cost_usd real not null default 0,
                status text not null default 'pending',
                created_at text not null
            );
            """
        )
        self._conn.commit()

    def ensure_brand(self, name: str) -> None:
        self._conn.execute(
            "insert or ignore into brands (id, name) values (?, ?)",
            (str(uuid.uuid4()), name),
        )
        self._conn.commit()

    def upload_video(self, data: bytes, filename: str) -> str:
        dest = self._videos / filename
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return dest.resolve().as_uri()

    def insert_generation(self, gen: Generation) -> str:
        gen_id = gen.id or str(uuid.uuid4())
        created = (gen.created_at or datetime.now(UTC)).isoformat()
        self._conn.execute(
            """
            insert into generations
                (id, brand, product, prompt, arcads_job_id, video_url,
                 cost_usd, status, created_at)
            values (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                gen_id,
                gen.brand,
                gen.product,
                gen.prompt,
                gen.arcads_job_id,
                gen.video_url,
                gen.cost_usd,
                gen.status,
                created,
            ),
        )
        self._conn.commit()
        return gen_id

    def update_generation(self, gen_id: str, **fields: Any) -> None:
        if not fields:
            return
        cols = ", ".join(f"{key} = ?" for key in fields)
        values = list(fields.values()) + [gen_id]
        self._conn.execute(f"update generations set {cols} where id = ?", values)
        self._conn.commit()

    def list_generations(self, status: Status | None = None) -> list[Generation]:
        if status is not None:
            rows = self._conn.execute(
                "select * from generations where status = ? order by created_at desc",
                (status,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "select * from generations order by created_at desc"
            ).fetchall()
        return [_row_to_generation(dict(row)) for row in rows]

    def get_generation(self, gen_id: str) -> Generation | None:
        row = self._conn.execute(
            "select * from generations where id = ?", (gen_id,)
        ).fetchone()
        return _row_to_generation(dict(row)) if row else None


# --- helpers ----------------------------------------------------------------
def _generation_to_row(gen: Generation) -> dict[str, Any]:
    return {
        "brand": gen.brand,
        "product": gen.product,
        "prompt": gen.prompt,
        "arcads_job_id": gen.arcads_job_id,
        "video_url": gen.video_url,
        "cost_usd": gen.cost_usd,
        "status": gen.status,
    }


def _row_to_generation(row: dict[str, Any]) -> Generation:
    created = row.get("created_at")
    if isinstance(created, str):
        try:
            created_dt: datetime | None = datetime.fromisoformat(created)
        except ValueError:
            created_dt = None
    else:
        created_dt = created
    return Generation(
        id=str(row["id"]),
        brand=row["brand"],
        product=row["product"],
        prompt=row["prompt"],
        arcads_job_id=row.get("arcads_job_id"),
        video_url=row.get("video_url"),
        cost_usd=float(row.get("cost_usd") or 0),
        status=row.get("status", "pending"),
        created_at=created_dt,
    )


def build_store(
    *,
    fake: bool,
    supabase_url: str | None,
    supabase_key: str | None,
    bucket: str,
    local_dir: Path,
) -> Store:
    """Pick the real or local store."""
    if fake or not (supabase_url and supabase_key):
        return LocalStore(local_dir)
    return SupabaseStore(supabase_url, supabase_key, bucket)


# Kept importable for callers that want to serialize a Generation for logs.
def generation_to_json(gen: Generation) -> str:  # pragma: no cover - convenience
    return json.dumps(_generation_to_row(gen), default=str)
