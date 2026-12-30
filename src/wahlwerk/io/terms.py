"""Who sat in a chamber between two elections, as files."""

from __future__ import annotations

import logging
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from wahlwerk.errors import InputError
from wahlwerk.model import (
    CaucusChange,
    Departure,
    NextChamberMeets,
    Reserve,
    ReserveList,
)

if sys.version_info >= (3, 11):
    pass
else:  # Python 3.10 has no TOML reader of its own
    pass
from wahlwerk.io.files import (
    SCHEMA,
    SOURCE_FIELDS,
    format_toml,
    get_day,
    get_day_of_cell,
    get_table,
    get_text,
    get_texts,
    read_rows,
    read_toml,
    write_csv,
)

__all__ = [
    "CAUCUS_COLUMNS",
    "DEPARTURE_COLUMNS",
    "HOLDER_COLUMNS",
    "RESERVE_COLUMNS",
    "Term",
    "read_term",
    "write_term",
]

logger = logging.getLogger(__name__)

HOLDER_COLUMNS = ("mandate", "holder")

DEPARTURE_COLUMNS = ("day", "mandate", "reason", "day_followed")

CAUCUS_COLUMNS = ("day", "mandate", "caucus")

RESERVE_COLUMNS = ("party", "name", "left_party_on", "out_because")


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
    declared = read_toml(where)
    if declared.get("schema") != SCHEMA:
        raise InputError(f"{where}: schema must be {SCHEMA}, got {declared.get('schema')!r}")
    source = get_table(declared, "source", where)
    for name in SOURCE_FIELDS:
        if name not in source:
            logger.warning("%s: the source does not state %r", where, name)

    holders: dict[str, str] = {}
    path = root / "holders.csv"
    for number, (mandate, holder) in read_rows(path, HOLDER_COLUMNS):
        if not mandate or not holder or mandate in holders:
            raise InputError(f"{path}, row {number}: {mandate!r} is empty or listed twice")
        holders[mandate] = holder

    departures: list[Departure] = []
    path = root / "departures.csv"
    for number, (day, mandate, reason, followed) in read_rows(path, DEPARTURE_COLUMNS):
        left_on = get_day_of_cell(day, path, number)
        if left_on is None or not mandate or not reason:
            raise InputError(f"{path}, row {number}: day, mandate and reason must be given")
        try:
            departures.append(
                Departure(left_on, mandate, reason, get_day_of_cell(followed, path, number))
            )
        except InputError as error:
            raise InputError(f"{path}, row {number}: {error}") from error

    # the lists on record are declared, so that a used-up list is not taken for a missing one
    persons: dict[str, list[Reserve]] = {party: [] for party in get_texts(declared, "lists", where)}
    path = root / "reserves.csv"
    for number, (party, name, left, out_because) in read_rows(path, RESERVE_COLUMNS):
        if party not in persons or not name:
            raise InputError(
                f"{path}, row {number}: the name is empty or {party!r} is not among the lists "
                f"{list(persons)} of {where.name}"
            )
        if name in {reserve.name for reserve in persons[party]}:
            raise InputError(f"{path}, row {number}: {name!r} is listed twice for {party!r}")
        persons[party].append(
            Reserve(name, get_day_of_cell(left, path, number), out_because or None)
        )

    # the rows of one day and one caucus are one change
    joined: dict[tuple[date, str | None], set[str]] = {}
    path = root / "caucuses.csv"
    for number, (day, mandate, caucus) in read_rows(path, CAUCUS_COLUMNS):
        changed_on = get_day_of_cell(day, path, number)
        if changed_on is None or not mandate:
            raise InputError(f"{path}, row {number}: day and mandate must be given")
        members = joined.setdefault((changed_on, caucus or None), set())
        if mandate in members:
            raise InputError(f"{path}, row {number}: {mandate!r} is listed twice")
        members.add(mandate)

    day_election = get_day(declared, where, "election")
    nominations = get_table(declared, "nominations", where)
    unknown = sorted(set(nominations) - set(persons))
    if unknown:
        raise InputError(f"{where}: nominations of {unknown}, whose lists are not on record")
    try:
        return Term(
            body=get_text(declared, "body", where),
            day_election=day_election,
            day_first_met=get_day(declared, where, "first_met"),
            day_next_met=get_day(declared, where, "next_met") if "next_met" in declared else None,
            holders=holders,
            departures=tuple(departures),
            reserves={
                party: ReserveList(
                    get_day(nominations, where, party) if party in nominations else None,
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
        f"body = {format_toml(term.body)}",
        f"election = {term.day_election.isoformat()}",
        f"first_met = {term.day_first_met.isoformat()}",
        *([f"next_met = {term.day_next_met.isoformat()}"] if term.day_next_met else []),
        f"lists = {format_toml(list(term.reserves))}",
    ]
    for name, table in (("nominations", nominations), ("source", term.source)):
        if table:
            lines += [
                "",
                f"[{name}]",
                *(f"{key} = {format_toml(value)}" for key, value in table.items()),
            ]
    (root / "term.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    write_csv(root / "holders.csv", HOLDER_COLUMNS, term.holders.items())
    write_csv(
        root / "departures.csv",
        DEPARTURE_COLUMNS,
        ((d.day, d.mandate, d.reason, d.day_followed or "") for d in term.departures),
    )
    write_csv(
        root / "reserves.csv",
        RESERVE_COLUMNS,
        (
            (party, person.name, person.left_party_on or "", person.out_because or "")
            for party, reserve_list in term.reserves.items()
            for person in reserve_list.reserves
        ),
    )
    write_csv(
        root / "caucuses.csv",
        CAUCUS_COLUMNS,
        (
            (change.day, mandate, change.caucus or "")
            for change in term.caucus_changes
            for mandate in sorted(change.mandates)
        ),
    )
