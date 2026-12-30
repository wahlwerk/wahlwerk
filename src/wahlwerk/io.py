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
from wahlwerk.model import (
    CaucusChange,
    Departure,
    Division,
    Hierarchy,
    Lot,
    NextChamberMeets,
    Reserve,
    ReserveList,
    Tally,
    TallyRow,
)

if sys.version_info >= (3, 11):
    import tomllib
else:  # Python 3.10 has no TOML reader of its own
    import tomli as tomllib

__all__ = [
    "SCHEMA",
    "Bundle",
    "Term",
    "get_folder",
    "read_bundle",
    "read_division",
    "read_term",
    "write_bundle",
    "write_division",
    "write_term",
]

logger = logging.getLogger(__name__)

SCHEMA = 5
"""The version of the bundle format this module reads and writes."""


def get_folder(key: str) -> Path:
    """Where the archive and the law pages keep what belongs to a key.

    The first two parts, the country and the part of it, are folders. The rest stays one
    name, because a version belongs to its law.

    Parameters
    ----------
    key : str
        The key of a body or a law, e.g. ``de.st.landtag``.

    Raises
    ------
    InputError
        If the key has fewer than two parts, or an empty one.

    Examples
    --------
    >>> get_folder("de.st.landtag").as_posix()
    'de/st/landtag'
    >>> get_folder("de.st.lwg.2021").as_posix()
    'de/st/lwg.2021'
    """
    parts = key.split(".")
    if len(parts) < 2 or not all(parts):
        raise InputError(f"a key has at least two parts joined by dots, got {key!r}")
    return Path(*key.split(".", 2))


TALLY_COLUMNS = ("unit", "kind", "section", "channel", "option", "count")
OPTION_COLUMNS = ("option", "party")
UNIT_COLUMNS = ("unit", "level", "parent")
BALLOT_COLUMNS = ("ballot", "option", "count")
CHOICE_COLUMNS = ("ballot", "mandate", "option")
HOLDER_COLUMNS = ("mandate", "holder")
DEPARTURE_COLUMNS = ("day", "mandate", "reason", "day_followed")
CAUCUS_COLUMNS = ("day", "mandate", "caucus")
RESERVE_COLUMNS = ("party", "name", "left_party_on", "out_because")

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
    lots : tuple of Lot
        The draws that were held where the votes left a tie. Usually there are none.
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
    lots: tuple[Lot, ...] = ()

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
        self._check_lots()

    def _check_lots(self) -> None:
        """Refuse a lot that could never settle a tie of this vote, or two for one tie."""
        parties = {party for party in self.options.values() if party is not None}
        held: set[tuple[object, ...]] = set()
        for lot in self.lots:
            if lot.section not in self.sections:
                raise InputError(f"a lot was drawn in the undeclared section {lot.section!r}")
            if lot.unit is not None and not any(lot.unit in h for h in self.hierarchies.values()):
                raise InputError(f"a lot was drawn in {lot.unit!r}, which no hierarchy lists")
            known = parties if lot.unit is None else set(self.options)
            strangers = sorted(lot.tied - known)
            if strangers:
                what = "parties" if lot.unit is None else "options"
                raise InputError(f"a lot names {strangers}, which are no {what} of this vote")
            tie = (lot.section, lot.unit, lot.seats_to_apportion, lot.tied)
            if tie in held:
                raise InputError(f"two lots are on record for the tie of {sorted(lot.tied)}")
            held.add(tie)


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
            lots=_read_lots(declared, where),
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


def _day(declared: Mapping[str, object], where: Path, name: str = "date") -> date:
    value = declared.get(name)
    if not isinstance(value, date):
        raise InputError(f"{where}: {name!r} must be a date such as 2021-06-06, got {value!r}")
    return value


def _table(declared: Mapping[str, object], name: str, where: Path) -> dict[str, object]:
    value = declared.get(name, {})
    if not isinstance(value, dict):
        raise InputError(f"{where}: [{name}] must be a table, got {value!r}")
    return value


LOT_FIELDS = ("section", "unit", "seats_to_apportion", "tied", "winners", "source")


def _read_lots(declared: Mapping[str, object], where: Path) -> tuple[Lot, ...]:
    """Every ``[[lots]]`` table of an election, checked field by field."""
    tables = declared.get("lots", [])
    if not isinstance(tables, list) or not all(isinstance(table, dict) for table in tables):
        raise InputError(f"{where}: lots are written as [[lots]] tables, got {tables!r}")
    lots = []
    for number, table in enumerate(tables, start=1):
        try:
            unknown = sorted(set(table) - set(LOT_FIELDS))
            if unknown:
                raise InputError(f"unknown fields {unknown}, known are {list(LOT_FIELDS)}")
            seats = table.get("seats_to_apportion")
            if seats is not None and type(seats) is not int:
                raise InputError(f"'seats_to_apportion' must be a whole number, got {seats!r}")
            for name in ("tied", "winners"):
                names = table.get(name)
                if isinstance(names, list) and len(set(map(str, names))) != len(names):
                    raise InputError(f"{name!r} names someone twice: {names}")
            lots.append(
                Lot(
                    section=_text(table, "section", where),
                    unit=_text(table, "unit", where) if "unit" in table else None,
                    seats_to_apportion=seats,
                    tied=frozenset(_texts(table, "tied", where)),
                    winners=frozenset(_texts(table, "winners", where)),
                    source=_text(table, "source", where) if "source" in table else None,
                )
            )
        except InputError as error:
            raise InputError(f"{where}, lot {number}: {error}") from error
        if "source" not in table:
            logger.warning("%s, lot %d: the record of the draw is not stated", where, number)
    return tuple(lots)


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
    for lot in bundle.lots:
        lines += ["", "[[lots]]"]
        for name in LOT_FIELDS:
            value = getattr(lot, name)
            if value is not None:  # a field that does not apply is left out
                shown = sorted(value) if isinstance(value, frozenset) else value
                lines.append(f"{name} = {_toml(shown)}")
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


# ----------------------------------------------------------------------
# Terms: who sat in a chamber between two elections
# ----------------------------------------------------------------------
@dataclass(frozen=True)
class Term:
    """What is on record about the members of a body between two elections.

    Who followed is not part of it: that is what the law says and a run works out.

    Parameters
    ----------
    body : str
        The key of the body, e.g. ``de.st.landtag``.
    day_election : date
        The day of the election that formed the chamber.
    day_first_met : date
        The day the chamber first met, which begins the term.
    holders : Mapping of str to str
        Who took which mandate after the election, by mandate id. May be incomplete.
    departures : tuple of Departure
        The members who left, in the order of the days.
    reserves : Mapping of str to ReserveList
        Per party, the persons who can follow, the next one first. A list that is used
        up is empty; a party whose list is not on record is missing.
    source : Mapping of str to object
        Where the data comes from.
    caucus_changes : tuple of CaucusChange
        Who joined or left a caucus, in the order of the days. The caucuses the chamber
        began with are changes of the day it first met. Empty if nothing is on record.
    day_next_met : date or None
        The day the chamber elected next first met. ``None`` if it has not met yet.
    """

    body: str
    day_election: date
    day_first_met: date
    holders: Mapping[str, str]
    departures: tuple[Departure, ...]
    reserves: Mapping[str, ReserveList]
    source: Mapping[str, object] = field(default_factory=dict)
    caucus_changes: tuple[CaucusChange, ...] = ()
    day_next_met: date | None = None

    def __post_init__(self) -> None:
        if self.day_first_met < self.day_election:
            raise InputError(
                f"the chamber first met on {self.day_first_met}, before it was elected on "
                f"{self.day_election}"
            )
        for what, days in (
            ("departures", [departure.day for departure in self.departures]),
            ("changes of caucus", [change.day for change in self.caucus_changes]),
        ):
            if days != sorted(days) or (days and days[0] < self.day_first_met):
                raise InputError(
                    f"the {what} are listed in the order of their days and none lies before "
                    f"the first meeting on {self.day_first_met}"
                )
            if self.day_next_met is not None and days and days[-1] >= self.day_next_met:
                raise InputError(
                    f"the {what} go on to {days[-1]}, but the next chamber met on "
                    f"{self.day_next_met}"
                )

    def get_events(self) -> tuple[Departure | CaucusChange | NextChamberMeets, ...]:
        """Everything that changed the chamber, in order, and what ended its term.

        On one day a departure comes first, because the successor may join a caucus on
        the same day.
        """
        events: list[Departure | CaucusChange | NextChamberMeets] = [
            *self.departures,
            *self.caucus_changes,
        ]
        if self.day_next_met is not None:
            events.append(NextChamberMeets(self.day_next_met))
        return tuple(sorted(events, key=lambda event: event.day))


def read_term(directory: str | Path) -> Term:
    """Read and check the record of a term in ``directory``.

    The folder holds ``term.toml`` (body, election, first_met, next_met if the next
    chamber has met, lists, the nominations and the source) and four tables:
    ``holders.csv`` with the columns ``mandate,holder``, ``departures.csv`` with
    ``day,mandate,reason,day_followed``, ``reserves.csv`` with
    ``party,name,left_party_on,out_because`` and ``caucuses.csv`` with
    ``day,mandate,caucus``.

    Raises
    ------
    InputError
        If a file is missing or malformed. The message names the file and the row.
    """
    root = Path(directory)
    where = root / "term.toml"
    declared = _read_toml(where)
    if declared.get("schema") != SCHEMA:
        raise InputError(f"{where}: schema must be {SCHEMA}, got {declared.get('schema')!r}")
    source = _table(declared, "source", where)
    for name in SOURCE_FIELDS:
        if name not in source:
            logger.warning("%s: the source does not state %r", where, name)

    holders: dict[str, str] = {}
    path = root / "holders.csv"
    for number, (mandate, holder) in _rows(path, HOLDER_COLUMNS):
        if not mandate or not holder or mandate in holders:
            raise InputError(f"{path}, row {number}: {mandate!r} is empty or listed twice")
        holders[mandate] = holder

    departures: list[Departure] = []
    path = root / "departures.csv"
    for number, (day, mandate, reason, followed) in _rows(path, DEPARTURE_COLUMNS):
        left_on = _cell_day(day, path, number)
        if left_on is None or not mandate or not reason:
            raise InputError(f"{path}, row {number}: day, mandate and reason must be given")
        try:
            departures.append(
                Departure(left_on, mandate, reason, _cell_day(followed, path, number))
            )
        except InputError as error:
            raise InputError(f"{path}, row {number}: {error}") from error

    # the lists on record are declared, so that a used-up list is not taken for a missing one
    persons: dict[str, list[Reserve]] = {party: [] for party in _texts(declared, "lists", where)}
    path = root / "reserves.csv"
    for number, (party, name, left, out_because) in _rows(path, RESERVE_COLUMNS):
        if party not in persons or not name:
            raise InputError(
                f"{path}, row {number}: the name is empty or {party!r} is not among the lists "
                f"{list(persons)} of {where.name}"
            )
        if name in {reserve.name for reserve in persons[party]}:
            raise InputError(f"{path}, row {number}: {name!r} is listed twice for {party!r}")
        persons[party].append(Reserve(name, _cell_day(left, path, number), out_because or None))

    # the rows of one day and one caucus are one change
    joined: dict[tuple[date, str | None], set[str]] = {}
    path = root / "caucuses.csv"
    for number, (day, mandate, caucus) in _rows(path, CAUCUS_COLUMNS):
        changed_on = _cell_day(day, path, number)
        if changed_on is None or not mandate:
            raise InputError(f"{path}, row {number}: day and mandate must be given")
        members = joined.setdefault((changed_on, caucus or None), set())
        if mandate in members:
            raise InputError(f"{path}, row {number}: {mandate!r} is listed twice")
        members.add(mandate)

    day_election = _day(declared, where, "election")
    nominations = _table(declared, "nominations", where)
    unknown = sorted(set(nominations) - set(persons))
    if unknown:
        raise InputError(f"{where}: nominations of {unknown}, whose lists are not on record")
    try:
        return Term(
            body=_text(declared, "body", where),
            day_election=day_election,
            day_first_met=_day(declared, where, "first_met"),
            day_next_met=_day(declared, where, "next_met") if "next_met" in declared else None,
            holders=holders,
            departures=tuple(departures),
            reserves={
                party: ReserveList(
                    _day(nominations, where, party) if party in nominations else None,
                    day_election,
                    tuple(reserves),
                )
                for party, reserves in persons.items()
            },
            source=source,
            caucus_changes=tuple(
                CaucusChange(changed_on, caucus, frozenset(members))
                for (changed_on, caucus), members in joined.items()
            ),
        )
    except InputError as error:
        if str(error).startswith(str(root)):
            raise
        raise InputError(f"{root}: {error}") from error


def _cell_day(cell: str, path: Path, number: int) -> date | None:
    """A day in a CSV cell, written 2021-06-06; ``None`` for an empty cell."""
    if not cell:
        return None
    try:
        return date.fromisoformat(cell)
    except ValueError as error:
        raise InputError(
            f"{path}, row {number}: a day is written 2021-06-06, got {cell!r}"
        ) from error


def write_term(term: Term, directory: str | Path) -> None:
    """Write ``term`` to ``directory`` in the layout :func:`read_term` reads."""
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    nominations = {
        party: reserve_list.day_nomination
        for party, reserve_list in term.reserves.items()
        if reserve_list.day_nomination is not None
    }
    lines = [
        f"schema = {SCHEMA}",
        f"body = {_toml(term.body)}",
        f"election = {term.day_election.isoformat()}",
        f"first_met = {term.day_first_met.isoformat()}",
        *([f"next_met = {term.day_next_met.isoformat()}"] if term.day_next_met else []),
        f"lists = {_toml(list(term.reserves))}",
    ]
    for name, table in (("nominations", nominations), ("source", term.source)):
        if table:
            lines += ["", f"[{name}]", *(f"{key} = {_toml(value)}" for key, value in table.items())]
    (root / "term.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    _write_csv(root / "holders.csv", HOLDER_COLUMNS, term.holders.items())
    _write_csv(
        root / "departures.csv",
        DEPARTURE_COLUMNS,
        ((d.day, d.mandate, d.reason, d.day_followed or "") for d in term.departures),
    )
    _write_csv(
        root / "reserves.csv",
        RESERVE_COLUMNS,
        (
            (party, person.name, person.left_party_on or "", person.out_because or "")
            for party, reserve_list in term.reserves.items()
            for person in reserve_list.reserves
        ),
    )
    _write_csv(
        root / "caucuses.csv",
        CAUCUS_COLUMNS,
        (
            (change.day, mandate, change.caucus or "")
            for change in term.caucus_changes
            for mandate in sorted(change.mandates)
        ),
    )
