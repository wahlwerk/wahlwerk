"""Bundles: the files a popular vote is archived as."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from wahlwerk.errors import InputError
from wahlwerk.io.files import (
    SCHEMA,
    SOURCE_FIELDS,
    format_toml,
    get_day,
    get_table,
    get_text,
    get_texts,
    read_rows,
    read_toml,
    write_csv,
)
from wahlwerk.model import (
    Hierarchy,
    ListsPerUnit,
    Lot,
    Tally,
    TallyRow,
)

__all__ = [
    "Bundle",
    "LIST_FIELDS",
    "LOT_FIELDS",
    "OPTION_COLUMNS",
    "TALLY_COLUMNS",
    "UNIT_COLUMNS",
    "read_bundle",
    "write_bundle",
]

logger = logging.getLogger(__name__)

TALLY_COLUMNS = ("unit", "kind", "section", "channel", "option", "count")

OPTION_COLUMNS = ("option", "party")

UNIT_COLUMNS = ("unit", "level", "parent")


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
    lists : tuple of ListsPerUnit
        Per level at which parties could stand with a list per unit, who did. Empty where
        the vote knows no such lists, or the record does not say who had them.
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
    lists: tuple[ListsPerUnit, ...] = ()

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
        self._check_lists()

    def _check_lists(self) -> None:
        """Refuse lists at a level no hierarchy has, of an unknown party, or named twice."""
        parties = {party for party in self.options.values() if party is not None}
        levels = {
            level for hierarchy in self.hierarchies.values() for level in hierarchy.get_levels()
        }
        seen: set[str] = set()
        for lists in self.lists:
            if lists.level not in levels:
                raise InputError(f"lists per {lists.level!r}: no hierarchy has this level")
            if lists.level in seen:
                raise InputError(f"the lists per {lists.level!r} are on record twice")
            seen.add(lists.level)
            strangers = sorted(lists.parties - parties)
            if strangers:
                raise InputError(
                    f"the lists per {lists.level!r} name {strangers}, which are no parties of "
                    f"this vote"
                )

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


def read_bundle(directory: str | Path) -> Bundle:
    """Read and check the bundle in ``directory``.

    Raises
    ------
    InputError
        If a file is missing or malformed, a value is not declared, or the parts do
        not fit together. The message names the file and, where there is one, the row.
    """
    root = Path(directory)
    declared = read_toml(root / "election.toml")
    if declared.get("schema") != SCHEMA:
        raise InputError(
            f"{root / 'election.toml'}: schema must be {SCHEMA}, got {declared.get('schema')!r}"
        )
    where = root / "election.toml"
    source = get_table(declared, "source", where)
    for name in SOURCE_FIELDS:
        if name not in source:
            logger.warning("%s: the source does not state %r", where, name)
    try:
        return Bundle(
            body=get_text(declared, "body", where),
            day=get_day(declared, where),
            kinds=get_texts(declared, "kinds", where),
            sections=get_texts(declared, "sections", where),
            channels=get_texts(declared, "channels", where),
            tally=_read_tally(root / "tally.csv"),
            options=_read_options(root / "options.csv"),
            hierarchies={
                name: _read_hierarchy(root / "units" / f"{name}.csv", name)
                for name in get_texts(declared, "hierarchies", where)
            },
            source=source,
            build=get_table(declared, "build", where),
            lots=_read_lots(declared, where),
            lists=_read_lists(declared, where),
        )
    except InputError as error:
        if str(error).startswith(str(root)):
            raise
        raise InputError(f"{root}: {error}") from error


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
                    section=get_text(table, "section", where),
                    unit=get_text(table, "unit", where) if "unit" in table else None,
                    seats_to_apportion=seats,
                    tied=frozenset(get_texts(table, "tied", where)),
                    winners=frozenset(get_texts(table, "winners", where)),
                    source=get_text(table, "source", where) if "source" in table else None,
                )
            )
        except InputError as error:
            raise InputError(f"{where}, lot {number}: {error}") from error
        if "source" not in table:
            logger.warning("%s, lot %d: the record of the draw is not stated", where, number)
    return tuple(lots)


LIST_FIELDS = ("level", "parties", "source")


def _read_lists(declared: Mapping[str, object], where: Path) -> tuple[ListsPerUnit, ...]:
    """Every ``[[lists]]`` table of an election, checked field by field."""
    tables = declared.get("lists", [])
    if not isinstance(tables, list) or not all(isinstance(table, dict) for table in tables):
        raise InputError(f"{where}: lists are written as [[lists]] tables, got {tables!r}")
    lists = []
    for number, table in enumerate(tables, start=1):
        unknown = sorted(set(table) - set(LIST_FIELDS))
        if unknown:
            raise InputError(
                f"{where}, lists {number}: unknown fields {unknown}, known are {list(LIST_FIELDS)}"
            )
        lists.append(
            ListsPerUnit(
                level=get_text(table, "level", where),
                parties=frozenset(get_texts(table, "parties", where)),
                source=get_text(table, "source", where) if "source" in table else None,
            )
        )
        if "source" not in table:
            logger.warning("%s, lists %d: where this is published is not stated", where, number)
    return tuple(lists)


def _read_tally(path: Path) -> Tally:
    rows: list[TallyRow] = []
    for number, (unit, kind, section, channel, option, count) in read_rows(path, TALLY_COLUMNS):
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
    for number, (option, party) in read_rows(path, OPTION_COLUMNS):
        if not option or option in options:
            raise InputError(f"{path}, row {number}: option {option!r} is empty or listed twice")
        options[option] = party or None
    return options


def _read_hierarchy(path: Path, name: str) -> Hierarchy:
    units: dict[str, tuple[str, str | None]] = {}
    for number, (unit, level, parent) in read_rows(path, UNIT_COLUMNS):
        if not unit or not level or unit in units:
            raise InputError(
                f"{path}, row {number}: unit {unit!r} is listed twice or lacks its name or level"
            )
        units[unit] = (level, parent or None)
    try:
        return Hierarchy(name, units)
    except InputError as error:
        raise InputError(f"{path}: {error}") from error


def write_bundle(bundle: Bundle, directory: str | Path) -> None:
    """Write ``bundle`` to ``directory`` in the layout :func:`read_bundle` reads."""
    root = Path(directory)
    (root / "units").mkdir(parents=True, exist_ok=True)
    lines = [
        f"schema = {SCHEMA}",
        f"body = {format_toml(bundle.body)}",
        f"date = {bundle.day.isoformat()}",
        f"kinds = {format_toml(list(bundle.kinds))}",
        f"sections = {format_toml(list(bundle.sections))}",
        f"channels = {format_toml(list(bundle.channels))}",
        f"hierarchies = {format_toml(list(bundle.hierarchies))}",
    ]
    for name, table in (("source", bundle.source), ("build", bundle.build)):
        if table:
            lines += [
                "",
                f"[{name}]",
                *(f"{key} = {format_toml(value)}" for key, value in table.items()),
            ]
    records: list[tuple[str, tuple[str, ...], object]] = [
        *(("lists", LIST_FIELDS, lists) for lists in bundle.lists),
        *(("lots", LOT_FIELDS, lot) for lot in bundle.lots),
    ]
    for table_name, names, record in records:
        lines += ["", f"[[{table_name}]]"]
        for name in names:
            value = getattr(record, name)
            if value is not None:  # a field that does not apply is left out
                shown = sorted(value) if isinstance(value, frozenset) else value
                lines.append(f"{name} = {format_toml(shown)}")
    (root / "election.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    write_csv(
        root / "tally.csv",
        TALLY_COLUMNS,
        (
            (row.unit, row.kind, row.section or "", row.channel or "", row.option or "", row.count)
            for row in bundle.tally.rows
        ),
    )
    write_csv(
        root / "options.csv",
        OPTION_COLUMNS,
        ((option, party or "") for option, party in bundle.options.items()),
    )
    for name, hierarchy in bundle.hierarchies.items():
        write_csv(
            root / "units" / f"{name}.csv",
            UNIT_COLUMNS,
            ((unit, level, parent or "") for unit, level, parent in hierarchy.get_items()),
        )
