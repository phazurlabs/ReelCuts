"""Tests for CSV loading + validation."""

from __future__ import annotations

from pathlib import Path

import pytest

from agency.csv_loader import CsvError, load_rows

HEADER = "brand,product,angle,actor_id\n"


def _write(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "in.csv"
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def test_loads_valid_rows(tmp_path: Path) -> None:
    path = _write(tmp_path, "Acme,Widget,saves time,actor_1\nAcme,Gadget,looks cool,actor_2\n")
    rows = load_rows(path)
    assert len(rows) == 2
    assert rows[0].brand == "Acme"
    assert rows[1].actor_id == "actor_2"


def test_skips_blank_trailing_line(tmp_path: Path) -> None:
    path = _write(tmp_path, "Acme,Widget,saves time,actor_1\n\n")
    assert len(load_rows(path)) == 1


def test_missing_column_raises(tmp_path: Path) -> None:
    path = tmp_path / "bad.csv"
    path.write_text("brand,product,angle\nAcme,Widget,saves time\n", encoding="utf-8")
    with pytest.raises(CsvError, match="actor_id"):
        load_rows(path)


def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(CsvError, match="not found"):
        load_rows(tmp_path / "nope.csv")


def test_no_data_rows_raises(tmp_path: Path) -> None:
    path = _write(tmp_path, "")
    with pytest.raises(CsvError, match="no data rows"):
        load_rows(path)
