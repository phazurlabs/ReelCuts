"""Load and validate the input CSV of products."""

from __future__ import annotations

import csv
from pathlib import Path

from pydantic import ValidationError

from agency.models import BrandRow

REQUIRED_COLUMNS = ("brand", "product", "angle", "actor_id")


class CsvError(ValueError):
    """Raised when the CSV is missing columns or has unusable rows."""


def load_rows(path: str | Path) -> list[BrandRow]:
    """Read the CSV at `path` into validated BrandRow objects.

    Raises CsvError if the file is missing, lacks required columns, or every
    row is unusable. Individual blank/invalid rows are skipped with no fuss so
    a stray trailing newline never breaks a run.
    """
    csv_path = Path(path)
    if not csv_path.exists():
        raise CsvError(f"CSV not found: {csv_path}")

    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames or []
        missing = [col for col in REQUIRED_COLUMNS if col not in header]
        if missing:
            raise CsvError(
                f"CSV is missing required column(s): {', '.join(missing)}. "
                f"Expected: {', '.join(REQUIRED_COLUMNS)}"
            )

        rows: list[BrandRow] = []
        for line_no, raw in enumerate(reader, start=2):
            cleaned = {key: (raw.get(key) or "").strip() for key in REQUIRED_COLUMNS}
            if not any(cleaned.values()):
                continue  # blank line
            try:
                rows.append(BrandRow(**cleaned))
            except ValidationError as exc:
                raise CsvError(f"Row {line_no} is invalid: {exc}") from exc

    if not rows:
        raise CsvError(f"CSV has no data rows: {csv_path}")
    return rows
