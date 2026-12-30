"""The facts the steps of an election read and write."""

from __future__ import annotations

from collections.abc import Callable, Mapping

from wahlwerk.errors import UnresolvedTieError
from wahlwerk.facts import Fact
from wahlwerk.io import Bundle
from wahlwerk.model import Lot, Tally

__all__ = [
    "ELECTION",
    "ELECTION_INPUTS",
    "ENTITLEMENT",
    "HIERARCHIES",
    "LOTS",
    "LOT_ENTITLEMENT",
    "Method",
    "OPTIONS",
    "OVERHANG",
    "SEATS_LIST",
    "SEATS_TO_APPORTION",
    "SIZE_CHAMBER",
    "SIZE_MINIMUM",
    "TALLY",
    "count_seats",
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

ELECTION_INPUTS = (TALLY, OPTIONS, HIERARCHIES, LOTS)

SIZE_CHAMBER = Fact("size_chamber", int, "The seats the chamber has before overhang is added.")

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


def get_election_inputs(bundle: Bundle) -> dict[Fact, object]:
    """What a run of an electoral law starts with, taken from a bundle."""
    return {
        TALLY: bundle.tally,
        OPTIONS: dict(bundle.options),
        HIERARCHIES: dict(bundle.hierarchies),
        LOTS: bundle.lots,
    }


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
