# Agency UGC CLI

A tiny terminal CLI that turns a CSV of products into [Arcads](https://www.arcads.ai)
UGC videos stored in Supabase. One folder, one command.

```
brands.csv ──► write UGC script ──► Arcads render (actor_id) ──► Supabase Storage
                                                              └─► generations row
```

## Quick start

```bash
cd agency-ugc-cli
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"

# Try the whole pipeline offline (no keys needed):
agency run seed.csv --fake
agency status --fake
agency review --fake
```

## Real run

1. Copy `.env.example` to `.env` and fill in:
   - `ARCADS_API_KEY` — from https://app.arcads.ai/settings/api
   - `SUPABASE_URL`, `SUPABASE_KEY` — a write-capable (service-role) key
2. Create the tables: `agency init-db` prints the SQL; paste it into the
   Supabase SQL editor (or `agency init-db | psql "$DATABASE_URL"`).
3. Run it:

```bash
agency run                 # processes brands.csv (20 products)
agency status              # see every generation + total spend
agency review              # approve/reject each rendered video
```

When both Arcads and Supabase credentials are present the CLI uses the real
services automatically. With no creds (or `--fake`) it falls back to a local
SQLite db + files under `.agency/` so you can exercise everything end-to-end.

## CSV format

`brands.csv` with columns: `brand,product,angle,actor_id`. `seed.csv` is a
2-row sample for the acceptance check.

## Commands

| Command | What it does |
|---------|--------------|
| `agency run [CSV]` | For each row: write prompt → render via Arcads → upload to Supabase → insert a `generations` row. Rows are independent; one failure never stops the rest. |
| `agency status [--status S]` | Table of all generations and their status + total cost. |
| `agency review` | Step through `rendered` generations and approve/reject (human gate). |
| `agency prompt CSV --row N` | Print the UGC prompt for one row without rendering. |
| `agency init-db` | Print the SQL migration. |

## Development

```bash
pytest -q          # tests (prompt building + CSV loop + failure isolation)
ruff check .       # lint
mypy agency        # strict type check
```

## Scope

Generation + storage only. No account creation, verification bypass, proxies,
scraping, or scheduling/publishing. Generation is via the official Arcads API;
accounts are created and connected by humans elsewhere.
