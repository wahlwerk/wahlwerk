"""The facts the steps of an election read and write."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping

from wahlwerk.errors import MissingFactError, UnresolvedTieError
from wahlwerk.facts import Fact
from wahlwerk.io import Bundle
from wahlwerk.model import Lot, Tally

__all__ = [
    "ELECTION",
    "ELECTION_INPUTS",
    "ENTITLEMENT_PER_LIST",
    "ENTITLEMENT",
    "HELD_PER_LIST",
    "HIERARCHIES",
    "LISTS",
    "LOTS",
    "LOT_ENTITLEMENT",
    "Method",
    "OPTIONS",
    "OVERHANG",
    "SEATS_LEAST",
    "SEATS_LIST",
    "SEATS_PER_LIST",
    "SEATS_TO_APPORTION",
    "SIZE_CHAMBER",
    "SIZE_MINIMUM",
    "SIZE_PER_UNIT",
    "WINNERS_WITHOUT_SEAT",
    "TALLY",
    "count_seats",
    "get_cast_fact",
    "get_cast_per_unit_fact",
    "get_election_inputs",
    "get_lot",
]

Method = Callable[[Mapping[str, int], int], tuple[dict[str, int], tuple[str, ...]]]
"""An apportionment formula of :mod:`wahlwerk.calc`: votes and seats in, the seats per
name and the names left in a tie out."""

ELECTION = "election"
"""The matter of every law a body is elected under."""

TALLY = Fact("tally", Tally, "The counts of the vote at the lowest units.")

OPTIONS = Fact("options", dict, "For every option the party behind it, or None.")

HIERARCHIES = Fact("hierarchies", dict, "The ways the units group upwards, by name.")

LOTS = Fact("lots", tuple, "The lots that were drawn in the election, empty if there were none.")

LISTS = Fact("lists", tuple, "Per level, the parties that stood with a list per unit.")

ELECTION_INPUTS = (TALLY, OPTIONS, HIERARCHIES, LOTS)
"""What every electoral law starts with. A law under which a party may stand with a list
per unit names :data:`LISTS` beside them."""

SIZE_CHAMBER = Fact("size_chamber", int, "The seats the chamber has before overhang is added.")

SIZE_PER_UNIT = Fact(
    "size_per_unit", dict, "The seats the law gives each unit, before overhang is added."
)
SIZE_MINIMUM = Fact("size_minimum", int, "The seats the law gives the chamber at least.")

SEATS_TO_APPORTION = Fact("seats_to_apportion", int, "The seats divided among the parties.")

ENTITLEMENT = Fact("entitlement", dict, "The seats each party is owed by its votes.")

LOT_ENTITLEMENT = Fact(
    "lot_entitlement",
    tuple,
    "The lot that gave the last seats of the division, as a tuple of one; empty if the "
    "votes decided them.",
)

SEATS_LIST = Fact("seats_list", dict, "The seats each party fills from its list.")

OVERHANG = Fact("overhang", dict, "The unit seats each party won beyond its entitlement.")

ENTITLEMENT_PER_LIST = Fact(
    "entitlement_per_list",
    dict,
    "For every party the seats each of its lists is owed, by the unit of the list. The unit "
    "of a list for the whole is None.",
)

HELD_PER_LIST = Fact(
    "held_per_list",
    dict,
    "For every party the seats each of its lists has for certain: what it is owed, or the "
    "unit seats if these are more.",
)

SEATS_LEAST = Fact(
    "seats_least",
    dict,
    "The seats each party has a claim to before the chamber is raised: what its lists are "
    "owed by an earlier division, or the unit seats where these are more.",
)

WINNERS_WITHOUT_SEAT = Fact(
    "winners_without_seat",
    tuple,
    "The winners of a unit who get no seat, because the seats of their party do not cover them.",
)
SEATS_PER_LIST = Fact(
    "seats_per_list", dict, "For every party the seats that are filled from each of its lists."
)


def get_cast_fact(section: str) -> Fact:
    """The fact that holds all votes cast in ``section``, valid or not."""
    return Fact(f"{section} cast", int, f"The votes cast in the {section}, invalid ones included.")


def get_cast_per_unit_fact(section: str, level: str) -> Fact:
    """The fact that holds all votes cast in ``section`` in each unit of ``level``."""
    return Fact(
        f"{section} cast per {level}",
        dict,
        f"The votes cast in the {section} per {level}, invalid ones included.",
    )


def get_election_inputs(
    bundle: Bundle, inputs: Iterable[Fact] = ELECTION_INPUTS
) -> dict[Fact, object]:
    """What a run of an electoral law starts with, taken from a bundle.

    Parameters
    ----------
    bundle : Bundle
        The vote as archived.
    inputs : Iterable of Fact
        The facts the law starts with, :attr:`wahlwerk.law.Law.inputs`. By default those
        every electoral law has.

    Raises
    ------
    MissingFactError
        If the law asks for a fact that a bundle does not hold.
    """
    held: dict[Fact, object] = {
        TALLY: bundle.tally,
        OPTIONS: dict(bundle.options),
        HIERARCHIES: dict(bundle.hierarchies),
        LOTS: bundle.lots,
        LISTS: bundle.lists,
    }
    asked = tuple(inputs)
    missing = [fact.name for fact in asked if fact not in held]
    if missing:
        raise MissingFactError(f"a bundle does not hold {missing}")
    return {fact: held[fact] for fact in asked}


def get_lot(
    name: str, lots: tuple[Lot, ...], section: str, place: str | int, tied: tuple[str, ...]
) -> Lot:
    """The lot held for this tie; a tie without one stops the run."""
    for lot in lots:
        if lot.is_for(section, place, tied):
            return lot
    where = f"unit = {place!r}" if isinstance(place, str) else f"seats_to_apportion = {place}"
    raise UnresolvedTieError(
        f"{name}: {sorted(tied)} are tied; the law decides this by lot, and no lot is on "
        f"record. If one was drawn, record it under [[lots]] in election.toml with "
        f"section = {section!r}, {where} and tied = {sorted(tied)}"
    )


def count_seats(seats: Mapping[str, int]) -> int:
    """The seats of all together."""
    return sum(seats.values())
