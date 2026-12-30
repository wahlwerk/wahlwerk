"""TOML and CSV files: read cell by cell, with an error that names file and row."""

from __future__ import annotations

import csv
import json
import sys
from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from pathlib import Path

from wahlwerk.errors import InputError

if sys.version_info >= (3, 11):
    import tomllib
else:  # Python 3.10 has no TOML reader of its own
    import tomli as tomllib

__all__ = [
    "SCHEMA",
    "SOURCE_FIELDS",
    "format_toml",
    "get_day",
    "get_day_of_cell",
    "get_table",
    "get_text",
    "get_texts",
    "read_rows",
    "read_toml",
    "write_csv",
]

SCHEMA = 5
"""The version of the bundle format this module reads and writes."""

SOURCE_FIELDS = ("publisher", "title", "url", "licence", "retrieved", "sha256")
"""What the source of a bundle should say before the bundle is published. A missing
field is logged as a warning and does not stop the reading."""


def read_toml(path: Path) -> dict[str, object]:
    """The content of a TOML file; a missing or malformed one is refused."""
    if not path.is_file():
        raise InputError(f"{path}: the file is missing")
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise InputError(f"{path}: not valid TOML ({error})") from error


def get_text(declared: Mapping[str, object], name: str, where: Path) -> str:
    """A text the file has to declare, not empty."""
    value = declared.get(name)
    if not isinstance(value, str) or not value:
        raise InputError(f"{where}: {name!r} must be a text, got {value!r}")
    return value


def get_texts(declared: Mapping[str, object], name: str, where: Path) -> tuple[str, ...]:
    """A list of texts the file has to declare."""
    value = declared.get(name)
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise InputError(f"{where}: {name!r} must be a list of texts, got {value!r}")
    return tuple(value)


def get_day(declared: Mapping[str, object], where: Path, name: str = "date") -> date:
    """A day the file has to declare."""
    value = declared.get(name)
    if not isinstance(value, date):
        raise InputError(f"{where}: {name!r} must be a date such as 2021-06-06, got {value!r}")
    return value


def get_table(declared: Mapping[str, object], name: str, where: Path) -> dict[str, object]:
    """A table of the file, empty if it is not there."""
    value = declared.get(name, {})
    if not isinstance(value, dict):
        raise InputError(f"{where}: [{name}] must be a table, got {value!r}")
    return value


def read_rows(path: Path, columns: tuple[str, ...]) -> list[tuple[int, list[str]]]:
    """The data rows of a CSV file with exactly ``columns``, each with its line number."""
    if not path.is_file():
        raise InputError(f"{path}: the file is missing")
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.reader(file)
        header = next(reader, None)
        if header != list(columns):
            raise InputError(f"{path}: the columns must be {list(columns)}, got {header}")
        rows = [(reader.line_num, row) for row in reader]
    for number, row in rows:
        if len(row) != len(columns):
            raise InputError(f"{path}, row {number}: {len(columns)} cells expected, got {len(row)}")
    return rows


def format_toml(value: object) -> str:
    """One value in TOML notation."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, date)):
        return value.isoformat() if isinstance(value, date) else str(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ", ".join(format_toml(item) for item in value) + "]"
    raise InputError(f"a bundle cannot store {value!r} of type {type(value).__name__}")


def write_csv(path: Path, columns: tuple[str, ...], rows: Iterable[Sequence[object]]) -> None:
    """Write a header and rows as CSV, with one line ending on every system."""
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def get_day_of_cell(cell: str, path: Path, number: int) -> date | None:
    """A day in a CSV cell, written 2021-06-06; ``None`` for an empty cell."""
    if not cell:
        return None
    try:
        return date.fromisoformat(cell)
    except ValueError as error:
        raise InputError(
            f"{path}, row {number}: a day is written 2021-06-06, got {cell!r}"
        ) from error
