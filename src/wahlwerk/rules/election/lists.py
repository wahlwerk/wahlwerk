"""Phase ``allocate``, where a party may stand with a list per unit instead of one list.

A party gets its seats for the whole first. Those with a list per unit then divide theirs
among their lists, and unit seats are deducted from the list of the unit they lie in, so a
party can hold overhang in one place and have list seats in another.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import ClassVar, cast

from wahlwerk.engine import Step
from wahlwerk.errors import StepError, UnresolvedTieError
from wahlwerk.facts import Fact
from wahlwerk.model import Counts, Hierarchy, ListsPerUnit, UnitResult
from wahlwerk.rules.election.facts import (
    ENTITLEMENT,
    ENTITLEMENT_PER_LIST,
    HELD_PER_LIST,
    HIERARCHIES,
    LISTS,
    OVERHANG,
    SEATS_LIST,
    SEATS_PER_LIST,
    Method,
)
from wahlwerk.rules.shared import MANDATES_UNIT, get_counts_fact

__all__ = ["ApportionToLists", "DeductUnitSeatsPerList", "SeatsPerList"]

SeatsPerList = dict[str, dict[str | None, int]]
"""Party, then the unit of its list, then seats. The unit of a list for the whole is None."""


@dataclass(frozen=True, kw_only=True)
class ApportionToLists(Step):
    """Divide the seats of each party among its lists.

    A party with one list for the whole gives it all its seats. A party with a list per
    unit divides them by the votes it has in each unit.

    With ``keeps_held`` no list gets less than it holds already. A list that would is taken
    out with its votes and the seats it holds, and the rest is divided again among the
    others, until every list has at least what it held.

    Parameters
    ----------
    method : callable
        A formula of :mod:`wahlwerk.calc` that divides seats by votes.
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units that have lists. The votes are summed to it.
    keeps_held : bool
        Whether the lists hold seats from an earlier division that they cannot lose.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If the record does not say which parties have a list per unit of this level, or a
        party has fewer seats than its lists hold.
    UnresolvedTieError
        If two lists of a party have the same claim to its last seat. A lot between lists
        cannot be recorded yet.
    """

    method: Method
    section: str
    level: str
    keeps_held: bool
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_reads(self) -> tuple[Fact, ...]:
        reads = (get_counts_fact(self.section, self.level, "eligible party"), ENTITLEMENT, LISTS)
        return (*reads, HELD_PER_LIST) if self.keeps_held else reads

    def get_writes(self) -> tuple[Fact, ...]:
        return (ENTITLEMENT_PER_LIST,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        counts = cast(Counts, facts[self.get_reads()[0].name])
        entitled = cast(dict[str, int], facts["entitlement"])
        records = cast(tuple[ListsPerUnit, ...], facts["lists"])
        held = cast(SeatsPerList, facts["held_per_list"]) if self.keeps_held else {}
        found = [record for record in records if record.level == self.level]
        if len(found) != 1:
            raise StepError(
                f"{self.name}: the record does not say which parties stood with a list per "
                f"{self.level!r}; write it under [[lists]] in election.toml, with no parties "
                f"if all had one list"
            )
        totals = counts.compute_column_totals()
        seats: SeatsPerList = {}
        for party, number in entitled.items():
            votes: dict[str | None, int]
            if party in found[0].parties:
                votes = {unit: row[party] for unit, row in counts.rows.items() if party in row}
            else:
                votes = {None: totals[party]}
            holds = held[party] if self.keeps_held else {}
            seats[party] = self._divide(party, votes, number, holds)
        return {"entitlement_per_list": seats}

    def _divide(
        self,
        party: str,
        votes: Mapping[str | None, int],
        number: int,
        held: Mapping[str | None, int],
    ) -> dict[str | None, int]:
        """The seats of one party per list, none below what the list holds."""
        fixed = {unit: seats for unit, seats in held.items() if unit not in votes}
        while True:
            left = number - sum(fixed.values())
            open_lists = {str(unit): unit for unit in votes if unit not in fixed}
            if left < 0 or (left and not open_lists):
                raise StepError(
                    f"{self.name}: {party!r} has {number} seats, and its lists hold "
                    f"{sum(held.values())}"
                )
            if not open_lists:
                return fixed
            shared, tied = self.method({name: votes[u] for name, u in open_lists.items()}, left)
            if tied:
                raise UnresolvedTieError(
                    f"{self.name}: the lists of {party!r} in {sorted(tied)} have the same claim "
                    f"to its last seats; a lot between lists cannot be recorded yet"
                )
            short = [u for name, u in open_lists.items() if u in held and shared[name] < held[u]]
            if not short:
                given = {unit: shared[name] for name, unit in open_lists.items()}
                return {unit: {**fixed, **given}[unit] for unit in (*votes, *fixed)}
            fixed |= {unit: held[unit] for unit in short}


@dataclass(frozen=True, kw_only=True)
class DeductUnitSeatsPerList(Step):
    """Take the unit seats of a party off the list of the unit they lie in.

    What is left is filled from that list. Unit seats beyond what the list is owed the
    party keeps as overhang, also where another of its lists still has seats to fill.

    Parameters
    ----------
    level : str
        The level of the units that have lists.
    hierarchy : str
        The hierarchy that says in which of them a won unit lies.
    provision : str or None
        The provision of the law this step follows.
    """

    level: str
    hierarchy: str = "electoral"
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (ENTITLEMENT_PER_LIST, MANDATES_UNIT, HIERARCHIES)

    def get_writes(self) -> tuple[Fact, ...]:
        return (SEATS_PER_LIST, HELD_PER_LIST, SEATS_LIST, OVERHANG)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        owed = cast(SeatsPerList, facts["entitlement_per_list"])
        winners = cast(tuple[UnitResult, ...], facts["mandates_unit"])
        tree = cast(dict[str, Hierarchy], facts["hierarchies"])[self.hierarchy]
        won: SeatsPerList = {party: dict.fromkeys(lists, 0) for party, lists in owed.items()}
        for winner in winners:
            if winner.party in won:
                lists = won[winner.party]
                place = None if None in lists else tree.get_ancestor(winner.unit, self.level)
                # a unit won where the party has no list at all is overhang from the start
                lists[place] = lists[place] + 1 if place in lists else 1
        filled: SeatsPerList = {}
        held: SeatsPerList = {}
        for party, lists in won.items():
            # a place without a list is owed nothing
            due = {place: owed[party][place] if place in owed[party] else 0 for place in lists}
            filled[party] = {place: max(due[place] - lists[place], 0) for place in lists}
            held[party] = {place: max(due[place], lists[place]) for place in lists}
        overhang = {party: sum(held[party].values()) - sum(owed[party].values()) for party in owed}
        return {
            "seats_per_list": filled,
            "held_per_list": held,
            "seats_list": {party: sum(lists.values()) for party, lists in filled.items()},
            "overhang": {party: seats for party, seats in overhang.items() if seats},
        }
