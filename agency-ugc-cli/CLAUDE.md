# CLAUDE.md — Agency UGC CLI

Guidance for working in this folder. This is a **standalone** Python CLI; it is
not part of the OpenCut/ReelCuts web app and shares no code with it.

## What it does

Reads a CSV of products and, for each row, writes a UGC ad script, renders it
with the **official Arcads API** using the row's `actor_id`, stores the video in
**Supabase Storage**, and records a `generations` row (prompt, cost, url,
status). A human gate (`agency review`) approves/rejects renders.

Generation + storage only. No account creation, verification, proxies,
scraping, or publishing.

## Stack

Python 3.11+, Typer (CLI), Pydantic (models/validation), httpx (Arcads HTTP),
supabase-py (Postgres + Storage), python-dotenv, rich (tables). Dev: pytest,
ruff, mypy (strict).

## Layout

```
agency/
  cli.py        # Typer app: run, review, status, init-db, prompt
  config.py     # Settings from env/.env
  models.py     # BrandRow, Generation, RenderResult, Status
  csv_loader.py # load + validate brands.csv
  prompt.py     # build_prompt(row) -> UGC script  (deterministic)
  arcads.py     # ArcadsClient (real) + FakeArcadsClient; endpoints isolated here
  store.py      # Store protocol: SupabaseStore (real) + LocalStore (offline)
  runner.py     # per-row pipeline + CSV loop (failures isolated)
migrations/0001_init.sql   # brands + generations tables
brands.csv     # 20 products   seed.csv  # 2-row acceptance seed
tests/         # prompt, csv loader, runner
```

## Commands

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"

agency run [CSV]          # default brands.csv; render + store every row
agency status [--status S]# table of all generations
agency review             # approve/reject each rendered generation
agency init-db            # print migrations/0001_init.sql to apply in Supabase
agency prompt CSV --row N # preview one prompt without rendering

# quality
pytest -q && ruff check . && mypy agency
```

## Real vs --fake

The CLI runs against real services when **both** Arcads and Supabase creds are
present in `.env`. Otherwise (or with `--fake`) it uses offline stand-ins: a
local SQLite db + video files under `.agency/`, and a fabricated MP4. This lets
the full pipeline run/verify with no network. `--fake` is the only way to verify
in CI or this sandbox; production needs a populated `.env`.

## Conventions

- Boring, readable, fully typed Python. mypy strict + ruff must pass.
- No `Array.forEach`-style; use comprehensions / `for`. No enums — use `Literal`.
- Rows are **independent**: a single row failing is recorded as `status=failed`
  and never aborts the rest of the run.
- **All Arcads endpoint paths and response field names live at the top of
  `agency/arcads.py`.** They follow the documented Arcads external API
  (`https://external-api.arcads.ai`, actor/script UGC pipeline). If Arcads
  changes a path/field, fix it there and nowhere else. Verify against the live
  Swagger at https://external-api.arcads.ai/docs before a real run.

## Status lifecycle

`pending → rendering → rendered → (approved | rejected)`, or `failed`.

## Compliance (do not cross)

Official Arcads API only for generation. No social-account signups, CAPTCHA,
phone/email verification, proxies, or scraping. Accounts are created/connected
by humans elsewhere; this tool only generates and stores content.
