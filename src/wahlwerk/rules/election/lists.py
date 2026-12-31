"""Phase ``allocate``, where a party may stand with a list per unit instead of one list.

A party gets its seats for the whole first. Those with a list per unit then divide theirs
among their lists, and unit seats are deducted from the list of the unit they lie in, so a
party can hold overhang in one place and have list seats in another.
"""

from __future__ import annotations

from abc import abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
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
    SEATS_LEAST,
    SEATS_LIST,
    SEATS_PER_LIST,
    WINNERS_WITHOUT_SEAT,
    Method,
)
from wahlwerk.rules.shared import MANDATES_UNIT, get_counts_fact

__all__ = [
    "ApportionToLists",
    "CoverUnitSeatsPerList",
    "DeductUnitSeatsPerList",
    "RaiseListsByVotesLeft",
    "RaiseListsFromUnitSeats",
    "SeatsPerList",
    "SetLeastSeatsPerList",
]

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
    allows_short : bool
        Whether a party may have fewer seats than its lists hold. Every list then keeps what
        it holds, and the seats the party is short of are taken off what the lists are owed,
        so that they stay as overhang when the unit seats are deducted. They are taken from
        the lists that hold more than the earlier division gave them: one seat at a time
        from the list with the fewest votes for each seat it holds, counted as the votes
        over the seats less a half.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If the record does not say which parties have a list per unit of this level, or a
        party has fewer seats than its lists hold. With ``allows_short`` that is refused
        only where the lists that hold more than the earlier division gave them do not hold
        as many seats as the party is short of.
    UnresolvedTieError
        If two lists of a party have the same claim to its last seat, or to be the one that
        falls short. A lot between lists cannot be recorded yet.
    """

    method: Method
    section: str
    level: str
    keeps_held: bool
    allows_short: bool = False
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_reads(self) -> tuple[Fact, ...]:
        reads: tuple[Fact, ...] = (
            get_counts_fact(self.section, self.level, "eligible party"),
            ENTITLEMENT,
            LISTS,
        )
        if self.keeps_held:
            reads = (*reads, HELD_PER_LIST)
        # the division before this one says which lists hold more than they were given
        return (*reads, ENTITLEMENT_PER_LIST) if self.allows_short else reads

    def get_writes(self) -> tuple[Fact, ...]:
        return (ENTITLEMENT_PER_LIST,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        counts = cast(Counts, facts[self.get_reads()[0].name])
        entitled = cast(dict[str, int], facts["entitlement"])
        records = cast(tuple[ListsPerUnit, ...], facts["lists"])
        held = cast(SeatsPerList, facts["held_per_list"]) if self.keeps_held else {}
        before = cast(SeatsPerList, facts["entitlement_per_list"]) if self.allows_short else {}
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
            if self.allows_short and number < sum(holds.values()) and set(holds) <= set(votes):
                given = before[party] if party in before else {}
                seats[party] = self._leave_short(party, votes, number, holds, given)
            else:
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

    def _leave_short(
        self,
        party: str,
        votes: Mapping[str | None, int],
        number: int,
        held: Mapping[str | None, int],
        before: Mapping[str | None, int],
    ) -> dict[str | None, int]:
        """The seats of a party that has fewer than its lists hold: what each list is owed."""
        seats = {unit: held[unit] if unit in held else 0 for unit in votes}
        short = sum(held.values()) - number
        # the votes for each seat a list would give up, for the lists that hold more than
        # the division before gave them
        claims = sorted(
            (Fraction(2 * votes[unit], 2 * (held[unit] - place) - 1), str(unit), unit)
            for unit in held
            if held[unit] > (before[unit] if unit in before else 0)
            for place in range(min(short, held[unit]))
        )
        if len(claims) < short:
            raise StepError(
                f"{self.name}: {party!r} has {number} seats, and its lists hold "
                f"{sum(held.values())}"
            )
        if len(claims) > short and claims[short - 1][0] == claims[short][0]:
            raise UnresolvedTieError(
                f"{self.name}: the lists of {party!r} in {claims[short - 1][1]!r} and "
                f"{claims[short][1]!r} have the same claim to fall short; a lot between lists "
                f"cannot be recorded yet"
            )
        for _, _, unit in claims[:short]:
            seats[unit] -= 1
        return seats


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


@dataclass(frozen=True, kw_only=True)
class CoverUnitSeatsPerList(Step):
    """Seat the unit winners of a party only as far as the seats of its list cover them.

    The winners of a party in the units of one list are put in the order of their share of
    the votes of their unit, the largest first. As many of them are seated as the list is
    owed seats. The others get no seat, and their units send nobody. What a list is owed
    beyond its seated winners is filled from the list, so no party holds overhang.

    An independent winner is seated. The winner of a party that takes no part in the
    division is not: no seats cover it.

    Parameters
    ----------
    section : str
        The vote the units are won with, e.g. ``erststimme``.
    level_unit : str
        The level of the units that are won, e.g. ``wahlkreis``.
    level : str
        The level of the units that have lists.
    hierarchy : str
        The hierarchy that says in which of them a won unit lies.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    UnresolvedTieError
        If the last seat of a list lies between winners with the same share of the votes.
        A lot between them cannot be recorded yet.
    """

    section: str
    level_unit: str
    level: str
    hierarchy: str = "electoral"
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (
            ENTITLEMENT_PER_LIST,
            MANDATES_UNIT,
            HIERARCHIES,
            get_counts_fact(self.section, self.level_unit, "option"),
        )

    def get_writes(self) -> tuple[Fact, ...]:
        return (
            MANDATES_UNIT,
            WINNERS_WITHOUT_SEAT,
            SEATS_PER_LIST,
            HELD_PER_LIST,
            SEATS_LIST,
            OVERHANG,
        )

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        owed = cast(SeatsPerList, facts["entitlement_per_list"])
        winners = cast(tuple[UnitResult, ...], facts["mandates_unit"])
        tree = cast(dict[str, Hierarchy], facts["hierarchies"])[self.hierarchy]
        counts = cast(Counts, facts[self.get_reads()[3].name])
        # the winners of each list, with their share of the votes of their unit
        by_list: dict[tuple[str, str | None], list[tuple[Fraction, UnitResult]]] = {}
        seated: set[str] = set()
        for winner in winners:
            if winner.party is None:
                seated.add(winner.unit)
            elif winner.party in owed:
                lists = owed[winner.party]
                place = None if None in lists else tree.get_ancestor(winner.unit, self.level)
                share = Fraction(winner.votes, sum(counts.rows[winner.unit].values()))
                by_list.setdefault((winner.party, place), []).append((share, winner))
        for (party, place), ranked in by_list.items():
            ranked.sort(key=lambda entry: entry[0], reverse=True)
            cover = owed[party][place] if place in owed[party] else 0
            if 0 < cover < len(ranked) and ranked[cover - 1][0] == ranked[cover][0]:
                tied = sorted(w.unit for share, w in ranked if share == ranked[cover][0])
                raise UnresolvedTieError(
                    f"{self.name}: the winners of {party!r} in {tied} have the same share of "
                    f"the votes, and the list has no seat for all of them; a lot between "
                    "winners cannot be recorded yet"
                )
            seated |= {winner.unit for _, winner in ranked[:cover]}
        filled: SeatsPerList = {}
        for party, lists in owed.items():
            taken = {place: 0 for place in lists}
            for (owner, place), ranked in by_list.items():
                if owner == party and place in taken:
                    taken[place] = sum(1 for _, winner in ranked if winner.unit in seated)
            filled[party] = {place: lists[place] - taken[place] for place in lists}
        return {
            "mandates_unit": tuple(w for w in winners if w.unit in seated),
            "winners_without_seat": tuple(w for w in winners if w.unit not in seated),
            "seats_per_list": filled,
            "held_per_list": {party: dict(lists) for party, lists in owed.items()},
            "seats_list": {party: sum(lists.values()) for party, lists in filled.items()},
            "overhang": {},
        }


@dataclass(frozen=True, kw_only=True)
class SetLeastSeatsPerList(Step):
    """Set the seats each list has for certain before the chamber is raised, and each party.

    A first division has given every list its seats. A list keeps the unit seats its party
    won in its unit, and the party has a claim to the larger of the two numbers of each of
    its lists. With ``takes_mean`` a list is sure of more than its unit seats: of the mean
    of them and what it was owed, rounded up, where that is more. The party then has a
    claim to the sum of what its lists are sure of.

    Parameters
    ----------
    level : str
        The level of the units that have lists.
    takes_mean : bool
        Whether a list is sure of the rounded-up mean of its unit seats and the seats it was
        owed, and not of its unit seats only.
    hierarchy : str
        The hierarchy that says in which of them a won unit lies.
    provision : str or None
        The provision of the law this step follows.
    """

    level: str
    takes_mean: bool = False
    hierarchy: str = "electoral"
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (ENTITLEMENT_PER_LIST, MANDATES_UNIT, HIERARCHIES)

    def get_writes(self) -> tuple[Fact, ...]:
        return (HELD_PER_LIST, SEATS_LEAST)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        owed = cast(SeatsPerList, facts["entitlement_per_list"])
        winners = cast(tuple[UnitResult, ...], facts["mandates_unit"])
        tree = cast(dict[str, Hierarchy], facts["hierarchies"])[self.hierarchy]
        won: SeatsPerList = {party: dict.fromkeys(lists, 0) for party, lists in owed.items()}
        for winner in winners:
            if winner.party in won:
                place = tree.get_ancestor(winner.unit, self.level)
                # a unit won where the party has no list stands outside the division
                if place in won[winner.party]:
                    won[winner.party][place] += 1
        held: SeatsPerList = {}
        least: dict[str, int] = {}
        for party, lists in owed.items():
            if self.takes_mean:
                # the mean of two whole numbers, rounded up
                held[party] = {
                    place: max(won[party][place], (won[party][place] + seats + 1) // 2)
                    for place, seats in lists.items()
                }
                least[party] = sum(held[party].values())
            else:
                held[party] = dict(won[party])
                least[party] = sum(max(won[party][place], lists[place]) for place in lists)
        return {"held_per_list": held, "seats_least": least}


@dataclass(frozen=True, kw_only=True)
class _RaiseLists(Step):
    """What the ways of raising the lists of a party have in common.

    A party that got no more seats than its lists hold keeps them as they are. A party with
    one list for the whole gives it all its seats.
    """

    section: str
    level: str
    hierarchy: str = "electoral"
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_reads(self) -> tuple[Fact, ...]:
        votes = get_counts_fact(self.section, self.level, "eligible party")
        return (votes, ENTITLEMENT, HELD_PER_LIST, MANDATES_UNIT, HIERARCHIES)

    def get_writes(self) -> tuple[Fact, ...]:
        return (ENTITLEMENT_PER_LIST,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        counts = cast(Counts, facts[self.get_reads()[0].name])
        entitled = cast(dict[str, int], facts["entitlement"])
        held = cast(SeatsPerList, facts["held_per_list"])
        winners = cast(tuple[UnitResult, ...], facts["mandates_unit"])
        tree = cast(dict[str, Hierarchy], facts["hierarchies"])[self.hierarchy]
        seats: SeatsPerList = {}
        for party, number in entitled.items():
            holds = held[party]
            more = number - sum(holds.values())
            if more < 0:
                raise StepError(
                    f"{self.name}: {party!r} has {number} seats, and its lists hold "
                    f"{sum(holds.values())}"
                )
            if more == 0:
                seats[party] = dict(holds)
            elif None in holds:
                seats[party] = {None: number}
            else:
                votes = {unit: row[party] for unit, row in counts.rows.items() if party in row}
                won = dict.fromkeys(votes, 0)
                for winner in winners:
                    if winner.party == party:
                        place = tree.get_ancestor(winner.unit, self.level)
                        if place not in won:
                            raise StepError(
                                f"{self.name}: {party!r} won {winner.unit!r}, where it has no list"
                            )
                        won[place] += 1
                own = {str(unit): seat for unit, seat in holds.items()}
                seats[party] = dict(self._raise(party, votes, number, own, won).items())
        return {"entitlement_per_list": seats}

    @abstractmethod
    def _raise(
        self,
        party: str,
        votes: Mapping[str, int],
        number: int,
        held: Mapping[str, int],
        won: Mapping[str, int],
    ) -> dict[str, int]:
        """The seats of a party that got more than its lists hold, per list."""

    def _give_by_fraction(
        self, party: str, seats: dict[str, int], fractions: Mapping[str, Fraction], left: int
    ) -> dict[str, int]:
        """One seat more for each of the ``left`` lists with the largest fractions."""
        if left < 0 or left > len(fractions):
            raise StepError(f"{self.name}: {left} seats of {party!r} cannot be given by fractions")
        order = sorted(fractions, key=lambda unit: fractions[unit], reverse=True)
        if 0 < left < len(order) and fractions[order[left - 1]] == fractions[order[left]]:
            tied = sorted(unit for unit in order if fractions[unit] == fractions[order[left]])
            raise UnresolvedTieError(
                f"{self.name}: the lists of {party!r} in {tied} have the same claim to its last "
                f"seats; a lot between lists cannot be recorded yet"
            )
        return seats | {unit: seats[unit] + 1 for unit in order[:left]}


@dataclass(frozen=True, kw_only=True)
class RaiseListsFromUnitSeats(_RaiseLists):
    """Divide the seats of a raised chamber among the lists, none below its unit seats.

    The quota of a list is its share of the seats of the party, or the unit seats won there
    if these are more. Each list gets the whole part, and the seats left go to the largest
    fractions. Only a party that got more seats than its lists hold is divided again.

    Parameters
    ----------
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units that have lists. The votes are summed to it.
    hierarchy : str
        The hierarchy that says in which of them a won unit lies.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If a party has fewer seats than its lists hold, or the unit seats leave no seats to
        give by fractions.
    UnresolvedTieError
        If two lists of a party have the same claim to its last seat.
    """

    def _raise(
        self,
        party: str,
        votes: Mapping[str, int],
        number: int,
        held: Mapping[str, int],
        won: Mapping[str, int],
    ) -> dict[str, int]:
        value = Fraction(number, sum(votes.values()))
        quotas = {unit: max(count * value, Fraction(won[unit])) for unit, count in votes.items()}
        seats = {unit: int(quota) for unit, quota in quotas.items()}
        fractions = {unit: quota - seats[unit] for unit, quota in quotas.items()}
        return self._give_by_fraction(party, seats, fractions, number - sum(seats.values()))


@dataclass(frozen=True, kw_only=True)
class RaiseListsByVotesLeft(_RaiseLists):
    """Give the seats a party gains to its lists, in the order of the votes they have left.

    Every list keeps what it holds. From the votes of a list those are taken off that its unit
    seats are worth, at the average of the party. The seats of the party that are not unit
    seats are divided by the votes left. A list whose whole number, with its unit seats, is
    more than it holds is raised to it. The seats left then go to the largest fractions, and
    a list that already holds the seat its fraction stands for is passed over.

    Parameters
    ----------
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units that have lists. The votes are summed to it.
    hierarchy : str
        The hierarchy that says in which of them a won unit lies.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If a party has fewer seats than its lists hold, or more seats are asked for by whole
        numbers than there are to give.
    UnresolvedTieError
        If two lists of a party have the same claim to its last seat.
    """

    def _raise(
        self,
        party: str,
        votes: Mapping[str, int],
        number: int,
        held: Mapping[str, int],
        won: Mapping[str, int],
    ) -> dict[str, int]:
        average = Fraction(sum(votes.values()), number)
        zero = Fraction(0)
        left = {unit: max(count - average * won[unit], zero) for unit, count in votes.items()}
        value = Fraction(number - sum(won.values())) / sum(left.values())
        quotas = {unit: won[unit] + rest * value for unit, rest in left.items()}
        seats = {unit: max(int(quota), held[unit]) for unit, quota in quotas.items()}
        fractions = {
            unit: quota - int(quota) for unit, quota in quotas.items() if quota > seats[unit]
        }
        return self._give_by_fraction(party, seats, fractions, number - sum(seats.values()))
