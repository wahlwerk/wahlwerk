"""Reading and writing bundles: the files a popular vote is archived as.

This is the only module that touches files. Everything a bundle holds is checked here,
once, when it is read; an error names the file and the row. The format is described in
``docs/bundle.md``.
"""

from __future__ import annotations

import csv
import json
import logging
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from wahlwerk.errors import InputError
from wahlwerk.model import Division, Hierarchy, Tally, TallyRow

if sys.version_info >= (3, 11):
    import tomllib
else:  # Python 3.10 has no TOML reader of its own
    import tomli as tomllib

__all__ = ["SCHEMA", "Bundle", "read_bundle", "read_division", "write_bundle", "write_division"]

logger = logging.getLogger(__name__)

SCHEMA = 5
"""The version of the bundle format this module reads and writes."""

TALLY_COLUMNS = ("unit", "kind", "section", "channel", "option", "count")
OPTION_COLUMNS = ("option", "party")
UNIT_COLUMNS = ("unit", "level", "parent")
BALLOT_COLUMNS = ("ballot", "option", "count")
CHOICE_COLUMNS = ("ballot", "mandate", "option")

SOURCE_FIELDS = ("publisher", "title", "url", "licence", "retrieved", "sha256")
"""What the source of a bundle should say before the bundle is published. A missing
field is logged as a warning and does not stop the reading."""


@dataclass(frozen=True)
class Bundle:
    """One popular vote as archived.

    Parameters
    ----------
    body : str
        The key of the body that was voted on, e.g. ``de.st.landtag``.
    day : date
        The day of the vote.
    kinds, sections, channels : tuple of str
        The kinds of count, the sections and the channels the tally may use.
    tally : Tally
        The counts.
    options : Mapping of str to str or None
        For every option that got votes, the party behind it, ``None`` if there is
        none (an independent candidate, an answer).
    hierarchies : Mapping of str to Hierarchy
        The ways the units group upwards, by name. Each holds every counted unit.
    source : Mapping of str to object
        Where the data comes from: publisher, title, URL, licence, day retrieved,
        checksum of the published file.
    build : Mapping of str to object
        How the bundle was made: the maker and what it was made from.
    """

    body: str
    day: date
    kinds: tuple[str, ...]
    sections: tuple[str, ...]
    channels: tuple[str, ...]
    tally: Tally
    options: Mapping[str, str | None]
    hierarchies: Mapping[str, Hierarchy]
    source: Mapping[str, object] = field(default_factory=dict)
    build: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for row in self.tally.rows:
            for value, allowed, what in (
                (row.kind, self.kinds, "kind"),
                (row.section, self.sections, "section"),
                (row.channel, self.channels, "channel"),
            ):
                if value is not None and value not in allowed:
                    raise InputError(
                        f"the tally uses the {what} {value!r}, declared are {list(allowed)}"
                    )
            if row.option is not None and row.option not in self.options:
                raise InputError(f"the tally has votes for {row.option!r}, which no option lists")
        if not self.hierarchies:
            raise InputError("a bundle needs at least one hierarchy of its units")
        counted = self.tally.get_units()
        for hierarchy in self.hierarchies.values():
            missing = sorted(unit for unit in counted if unit not in hierarchy)
            if missing:
                raise InputError(
                    f"hierarchy {hierarchy.name!r} lacks {len(missing)} counted units, "
                    f"the first is {missing[0]!r}"
                )


# ----------------------------------------------------------------------
# Reading
# ----------------------------------------------------------------------
def read_bundle(directory: str | Path) -> Bundle:
    """Read and check the bundle in ``directory``.

    Raises
    ------
    InputError
        If a file is missing or malformed, a value is not declared, or the parts do
        not fit together. The message names the file and, where there is one, the row.
    """
    root = Path(directory)
    declared = _read_toml(root / "election.toml")
    if declared.get("schema") != SCHEMA:
        raise InputError(
            f"{root / 'election.toml'}: schema must be {SCHEMA}, got {declared.get('schema')!r}"
        )
    where = root / "election.toml"
    source = _table(declared, "source", where)
    for name in SOURCE_FIELDS:
        if name not in source:
            logger.warning("%s: the source does not state %r", where, name)
    try:
        return Bundle(
            body=_text(declared, "body", where),
            day=_day(declared, where),
            kinds=_texts(declared, "kinds", where),
            sections=_texts(declared, "sections", where),
            channels=_texts(declared, "channels", where),
            tally=_read_tally(root / "tally.csv"),
            options=_read_options(root / "options.csv"),
            hierarchies={
                name: _read_hierarchy(root / "units" / f"{name}.csv", name)
                for name in _texts(declared, "hierarchies", where)
            },
            source=source,
            build=_table(declared, "build", where),
        )
    except InputError as error:
        if str(error).startswith(str(root)):
            raise
        raise InputError(f"{root}: {error}") from error


def _read_toml(path: Path) -> dict[str, object]:
    if not path.is_file():
        raise InputError(f"{path}: the file is missing")
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise InputError(f"{path}: not valid TOML ({error})") from error


def _text(declared: Mapping[str, object], name: str, where: Path) -> str:
    value = declared.get(name)
    if not isinstance(value, str) or not value:
        raise InputError(f"{where}: {name!r} must be a text, got {value!r}")
    return value


def _texts(declared: Mapping[str, object], name: str, where: Path) -> tuple[str, ...]:
    value = declared.get(name)
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise InputError(f"{where}: {name!r} must be a list of texts, got {value!r}")
    return tuple(value)


def _day(declared: Mapping[str, object], where: Path) -> date:
    value = declared.get("date")
    if not isinstance(value, date):
        raise InputError(f"{where}: 'date' must be a date such as 2021-06-06, got {value!r}")
    return value


def _table(declared: Mapping[str, object], name: str, where: Path) -> dict[str, object]:
    value = declared.get(name, {})
    if not isinstance(value, dict):
        raise InputError(f"{where}: [{name}] must be a table, got {value!r}")
    return value


def _rows(path: Path, columns: tuple[str, ...]) -> list[tuple[int, list[str]]]:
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


def _read_tally(path: Path) -> Tally:
    rows: list[TallyRow] = []
    for number, (unit, kind, section, channel, option, count) in _rows(path, TALLY_COLUMNS):
        if not unit or not kind:
            raise InputError(f"{path}, row {number}: unit and kind must be given")
        if not count.isascii() or not count.isdigit():
            raise InputError(f"{path}, row {number}: count must be a whole number, got {count!r}")
        try:
            rows.append(
                TallyRow(unit, kind, section or None, channel or None, option or None, int(count))
            )
        except InputError as error:
            raise InputError(f"{path}, row {number}: {error}") from error
    try:
        return Tally(rows)
    except InputError as error:
        raise InputError(f"{path}: {error}") from error


def _read_options(path: Path) -> dict[str, str | None]:
    options: dict[str, str | None] = {}
    for number, (option, party) in _rows(path, OPTION_COLUMNS):
        if not option or option in options:
            raise InputError(f"{path}, row {number}: option {option!r} is empty or listed twice")
        options[option] = party or None
    return options


def _read_hierarchy(path: Path, name: str) -> Hierarchy:
    units: dict[str, tuple[str, str | None]] = {}
    for number, (unit, level, parent) in _rows(path, UNIT_COLUMNS):
        if not unit or not level or unit in units:
            raise InputError(
                f"{path}, row {number}: unit {unit!r} is listed twice or lacks its name or level"
            )
        units[unit] = (level, parent or None)
    try:
        return Hierarchy(name, units)
    except InputError as error:
        raise InputError(f"{path}: {error}") from error


# ----------------------------------------------------------------------
# Writing
# ----------------------------------------------------------------------
def write_bundle(bundle: Bundle, directory: str | Path) -> None:
    """Write ``bundle`` to ``directory`` in the layout :func:`read_bundle` reads."""
    root = Path(directory)
    (root / "units").mkdir(parents=True, exist_ok=True)
    lines = [
        f"schema = {SCHEMA}",
        f"body = {_toml(bundle.body)}",
        f"date = {bundle.day.isoformat()}",
        f"kinds = {_toml(list(bundle.kinds))}",
        f"sections = {_toml(list(bundle.sections))}",
        f"channels = {_toml(list(bundle.channels))}",
        f"hierarchies = {_toml(list(bundle.hierarchies))}",
    ]
    for name, table in (("source", bundle.source), ("build", bundle.build)):
        if table:
            lines += ["", f"[{name}]", *(f"{key} = {_toml(value)}" for key, value in table.items())]
    (root / "election.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    _write_csv(
        root / "tally.csv",
        TALLY_COLUMNS,
        (
            (row.unit, row.kind, row.section or "", row.channel or "", row.option or "", row.count)
            for row in bundle.tally.rows
        ),
    )
    _write_csv(
        root / "options.csv",
        OPTION_COLUMNS,
        ((option, party or "") for option, party in bundle.options.items()),
    )
    for name, hierarchy in bundle.hierarchies.items():
        _write_csv(
            root / "units" / f"{name}.csv",
            UNIT_COLUMNS,
            ((unit, level, parent or "") for unit, level, parent in hierarchy.get_items()),
        )


def _toml(value: object) -> str:
    """One value in TOML notation."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, date)):
        return value.isoformat() if isinstance(value, date) else str(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ", ".join(_toml(item) for item in value) + "]"
    raise InputError(f"a bundle cannot store {value!r} of type {type(value).__name__}")


def _write_csv(path: Path, columns: tuple[str, ...], rows: Iterable[Sequence[object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


# ----------------------------------------------------------------------
# Divisions: the votes of a chamber
# ----------------------------------------------------------------------
def read_division(directory: str | Path) -> Division:
    """Read and check the recorded vote of a chamber in ``directory``.

    The folder holds ``division.toml`` (body, date, matter, subject, options, candidates,
    whether the vote was secret, the source) and ``ballots.csv`` with the columns
    ``ballot,option,count``. A named vote has ``choices.csv`` instead, with the columns
    ``ballot,mandate,option``; the counts are then added up from it.

    Raises
    ------
    InputError
        If a file is missing or malformed, or the ballots are not numbered 1, 2, 3
        without a gap. The message names the file and the row.
    """
    root = Path(directory)
    where = root / "division.toml"
    declared = _read_toml(where)
    if declared.get("schema") != SCHEMA:
        raise InputError(f"{where}: schema must be {SCHEMA}, got {declared.get('schema')!r}")
    for name in SOURCE_FIELDS:
        if name not in _table(declared, "source", where):
            logger.warning("%s: the source does not state %r", where, name)
    is_secret = declared.get("secret")
    if not isinstance(is_secret, bool):
        raise InputError(f"{where}: 'secret' must be true or false, got {is_secret!r}")
    present = declared.get("present", [])
    if not isinstance(present, list) or not all(type(count) is int for count in present):
        raise InputError(f"{where}: 'present' must be a list of whole numbers, got {present!r}")
    ballots: dict[int, dict[str, int]] = {}
    choices: dict[int, dict[str, str]] = {}
    path = root / "choices.csv"
    if path.is_file():
        if (root / "ballots.csv").exists():
            raise InputError(f"{root}: a division has choices.csv or ballots.csv, not both")
        # a named vote: one row per mandate and ballot, the counts follow from them
        for number, (ballot, mandate, option) in _rows(path, CHOICE_COLUMNS):
            if not (ballot.isascii() and ballot.isdigit()) or not mandate or not option:
                raise InputError(f"{path}, row {number}: ballot, mandate and option must be given")
            chosen = choices.setdefault(int(ballot), {})
            if mandate in chosen:
                raise InputError(f"{path}, row {number}: mandate {mandate!r} votes twice")
            chosen[mandate] = option
            votes = ballots.setdefault(int(ballot), {})
            votes[option] = votes[option] + 1 if option in votes else 1
    else:
        path = root / "ballots.csv"
        for number, (ballot, option, count) in _rows(path, BALLOT_COLUMNS):
            if not (ballot.isascii() and ballot.isdigit() and count.isascii() and count.isdigit()):
                raise InputError(f"{path}, row {number}: ballot and count must be whole numbers")
            votes = ballots.setdefault(int(ballot), {})
            if not option or option in votes:
                raise InputError(
                    f"{path}, row {number}: option {option!r} is empty or listed twice"
                )
            votes[option] = int(count)
    if sorted(ballots) != list(range(1, len(ballots) + 1)):
        raise InputError(f"{path}: the ballots must be numbered 1, 2, 3, got {sorted(ballots)}")
    try:
        return Division(
            body=_text(declared, "body", where),
            day=_day(declared, where),
            matter=_text(declared, "matter", where),
            subject=_text(declared, "subject", where),
            options=_texts(declared, "options", where),
            candidates=_texts(declared, "candidates", where),
            ballots=tuple(ballots[number] for number in sorted(ballots)),
            is_secret=is_secret,
            parties={str(k): str(v) for k, v in _table(declared, "parties", where).items()},
            choices=tuple(choices[number] for number in sorted(choices)),
            present=tuple(present),
        )
    except InputError as error:
        raise InputError(f"{root}: {error}") from error


def write_division(
    division: Division, directory: str | Path, *, source: Mapping[str, object] | None = None
) -> None:
    """Write ``division`` to ``directory`` in the layout :func:`read_division` reads."""
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    lines = [
        f"schema = {SCHEMA}",
        f"body = {_toml(division.body)}",
        f"date = {division.day.isoformat()}",
        f"matter = {_toml(division.matter)}",
        f"subject = {_toml(division.subject)}",
        f"options = {_toml(list(division.options))}",
        f"candidates = {_toml(list(division.candidates))}",
        f"secret = {_toml(division.is_secret)}",
    ]
    if division.present:
        lines.append(f"present = {_toml(list(division.present))}")
    for name, table in (("parties", division.parties), ("source", source or {})):
        if table:
            lines += ["", f"[{name}]", *(f"{key} = {_toml(value)}" for key, value in table.items())]
    (root / "division.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if division.choices:
        _write_csv(
            root / "choices.csv",
            CHOICE_COLUMNS,
            (
                (number, mandate, option)
                for number, chosen in enumerate(division.choices, start=1)
                for mandate, option in chosen.items()
            ),
        )
        return
    _write_csv(
        root / "ballots.csv",
        BALLOT_COLUMNS,
        (
            (number, option, count)
            for number, ballot in enumerate(division.ballots, start=1)
            for option, count in ballot.items()
        ),
    )
