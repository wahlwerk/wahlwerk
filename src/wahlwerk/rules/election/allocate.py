"""Phase ``allocate``: dividing the seats, deducting, raising the chamber."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import ClassVar, cast

from wahlwerk import calc
from wahlwerk.engine import Loop, Rounds, Step
from wahlwerk.errors import SeatsOutsideError, StepError
from wahlwerk.facts import Fact
from wahlwerk.model import Counts, Lot, UnitResult
from wahlwerk.rules.election.facts import (
    ENTITLEMENT,
    LOT_ENTITLEMENT,
    LOTS,
    OVERHANG,
    SEATS_LIST,
    SEATS_TO_APPORTION,
    SIZE_CHAMBER,
    Method,
    count_seats,
    get_lot,
)
from wahlwerk.rules.shared import MANDATES_UNIT, SIZE_CAUCUS, get_counts_fact

__all__ = [
    "ApportionSeats",
    "DeductUnitSeats",
    "RaiseByOverhang",
    "RaiseChamberSize",
    "RaiseInProportion",
    "RaiseToSeatsOutside",
    "RaiseUntilBalanced",
    "SetCaucusSizeFromAllVotes",
    "SetSeatsToApportion",
]


def _count_outside(facts: Mapping[str, object], eligible: Fact) -> int:
    """The units won by independents and by parties that take no part in the division."""
    winners = cast(tuple[UnitResult, ...], facts["mandates_unit"])
    parties = cast(Counts, facts[eligible.name]).compute_column_totals()
    return sum(1 for winner in winners if winner.party not in parties)


@dataclass(frozen=True, kw_only=True)
class SetSeatsToApportion(Step):
    """Take the unit seats that stand outside the division off the chamber size.

    Outside stand the seats of independent winners and of parties that did not pass
    the threshold. They keep their seats; the rest of the chamber is divided.

    Parameters
    ----------
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units the votes are summed to, e.g. ``land``.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    SeatsOutsideError
        If more unit seats stand outside the division than the chamber has seats.
        :class:`RaiseToSeatsOutside` before this step makes room for them.
    """

    section: str
    level: str
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (
            SIZE_CHAMBER,
            MANDATES_UNIT,
            get_counts_fact(self.section, self.level, "eligible party"),
        )

    def get_writes(self) -> tuple[Fact, ...]:
        return (SEATS_TO_APPORTION,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        size = cast(int, facts["size_chamber"])
        outside = _count_outside(facts, self.get_reads()[2])
        if outside > size:
            raise SeatsOutsideError(
                f"{self.name}: {outside} unit seats stand outside the division, more than "
                f"the {size} seats of the chamber",
                outside=outside,
                size=size,
            )
        return {"seats_to_apportion": size - outside}


@dataclass(frozen=True, kw_only=True)
class RaiseToSeatsOutside(Step):
    """Give the chamber at least as many seats as were won outside the division.

    No law we know has this step. It is for a law that is run on the votes of another place,
    where independent winners and parties below the threshold can win more units than the law
    gives the chamber seats. They keep their seats, none are left to divide, and what the law
    does about overhang goes on from there.

    Parameters
    ----------
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units the votes are summed to, e.g. ``land``.
    provision : str or None
        The provision of the law this step follows.
    """

    section: str
    level: str
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (
            SIZE_CHAMBER,
            MANDATES_UNIT,
            get_counts_fact(self.section, self.level, "eligible party"),
        )

    def get_writes(self) -> tuple[Fact, ...]:
        return (SIZE_CHAMBER,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        size = cast(int, facts["size_chamber"])
        return {"size_chamber": max(size, _count_outside(facts, self.get_reads()[2]))}


@dataclass(frozen=True, kw_only=True)
class ApportionSeats(Step):
    """Divide the seats to apportion among the eligible parties by ``method``.

    Parameters
    ----------
    method : callable
        A formula of :mod:`wahlwerk.calc` that divides seats by votes.
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units the votes are summed to, e.g. ``land``.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    UnresolvedTieError
        If the method cannot give the last seats without a draw and no lot is on record.
    StepError
        If the lot on record gives more or fewer seats than were tied.
    """

    method: Method
    section: str
    level: str
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (
            get_counts_fact(self.section, self.level, "eligible party"),
            SEATS_TO_APPORTION,
            LOTS,
        )

    def get_writes(self) -> tuple[Fact, ...]:
        return (ENTITLEMENT, LOT_ENTITLEMENT)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        votes = cast(Counts, facts[self.get_reads()[0].name]).compute_column_totals()
        size = cast(int, facts["seats_to_apportion"])
        seats, tied = self.method(votes, size)
        if not tied:
            return {"entitlement": seats, "lot_entitlement": ()}
        lot = get_lot(self.name, cast(tuple[Lot, ...], facts["lots"]), self.section, size, tied)
        left = size - count_seats(seats)  # the seats nobody has for certain
        if len(lot.winners) != left:
            raise StepError(
                f"{self.name}: {left} of {size} seats are tied, but the lot on record gives "
                f"{len(lot.winners)} to {sorted(lot.winners)}"
            )
        drawn = {party: seats[party] + (party in lot.winners) for party in seats}
        return {"entitlement": drawn, "lot_entitlement": (lot,)}


@dataclass(frozen=True, kw_only=True)
class DeductUnitSeats(Step):
    """Take each party's unit seats off its entitlement.

    What is left the party fills from its list. What it won beyond its entitlement
    it keeps as overhang.

    Parameters
    ----------
    provision : str or None
        The provision of the law this step follows.
    """

    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (ENTITLEMENT, MANDATES_UNIT)

    def get_writes(self) -> tuple[Fact, ...]:
        return (SEATS_LIST, OVERHANG)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        entitled = cast(dict[str, int], facts["entitlement"])
        winners = cast(tuple[UnitResult, ...], facts["mandates_unit"])
        won = {party: sum(1 for w in winners if w.party == party) for party in entitled}
        return {
            "seats_list": {party: max(entitled[party] - won[party], 0) for party in entitled},
            "overhang": {
                party: won[party] - entitled[party]
                for party in entitled
                if won[party] > entitled[party]
            },
        }


@dataclass(frozen=True, kw_only=True)
class SetCaucusSizeFromAllVotes(Step):
    """Measure the seats a party needs for a caucus.

    It is the whole seats that a party with ``share`` of all valid votes would win for
    certain, were it added to the parties the seats are divided among.

    Parameters
    ----------
    share : Fraction
        The share of all valid votes the measuring party is given.
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units the votes are summed to, e.g. ``land``.
    provision : str or None
        The provision of the law this step follows.
    """

    share: Fraction
    section: str
    level: str
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (
            get_counts_fact(self.section, self.level, "party"),
            get_counts_fact(self.section, self.level, "eligible party"),
            SEATS_TO_APPORTION,
        )

    def get_writes(self) -> tuple[Fact, ...]:
        return (SIZE_CAUCUS,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        every = count_seats(cast(Counts, facts[self.get_reads()[0].name]).compute_column_totals())
        counted = count_seats(cast(Counts, facts[self.get_reads()[1].name]).compute_column_totals())
        part = self.share * every
        seats = cast(int, facts["seats_to_apportion"])
        return {"size_caucus": calc.compute_whole_seats(part, counted + part, seats)}


@dataclass(frozen=True, kw_only=True)
class RaiseChamberSize(Step):
    """Raise the chamber size by ``factor`` times the overhang of all parties.

    Parameters
    ----------
    factor : int
        How many seats the chamber gains per seat of overhang.
    provision : str or None
        The provision of the law this step follows.
    """

    factor: int
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (SIZE_CHAMBER, OVERHANG)

    def get_writes(self) -> tuple[Fact, ...]:
        return (SIZE_CHAMBER,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        overhang = count_seats(cast(dict[str, int], facts["overhang"]))
        return {"size_chamber": cast(int, facts["size_chamber"]) + self.factor * overhang}


@dataclass(frozen=True, kw_only=True)
class RaiseByOverhang(Loop):
    """While overhang is left, run the block again.

    In the first ``number_rounds_full`` rounds any overhang asks for another round. After
    that only a party whose overhang is more than half the caucus size does; what is
    left then is kept, and the chamber has that many seats more.

    Parameters
    ----------
    block : tuple of Step
        The steps of one round: raise the chamber, divide again, measure the caucus size.
    number_rounds_full : int
        How many rounds are run for any overhang, before the caucus size limits them.
    provision : str or None
        The provision of the law this step follows.
    """

    number_rounds_full: int
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_own_reads(self) -> tuple[Fact, ...]:
        return (OVERHANG, SIZE_CAUCUS)

    def repeat(self, start: Mapping[str, object], rounds: Rounds) -> None:
        state = start
        while True:
            overhang = cast(dict[str, int], state["overhang"])
            if not overhang:
                return
            # after the full rounds, only a party's overhang beyond half a caucus counts
            largest = max(overhang.values())
            is_past_full_rounds = rounds.number_kept >= self.number_rounds_full
            if is_past_full_rounds and 2 * largest <= cast(int, state["size_caucus"]):
                return
            state = rounds.run({})
            rounds.keep()


@dataclass(frozen=True, kw_only=True)
class RaiseUntilBalanced(Loop):
    """Divide the seats, and raise the chamber seat by seat while overhang is left.

    The block divides the seats of one chamber size. While a party holds overhang, the
    chamber gains one seat and the block runs again, until every entitlement covers
    the unit seats.

    The seats the chamber gains beyond its first size plus the first overhang are the
    levelling seats. With ``limit`` they may be at most ``limit`` times the first
    overhang; a size that would need more is not taken, and the overhang left is kept.
    With ``has_odd_size`` a raised chamber with an even number of seats gains one more.

    Parameters
    ----------
    block : tuple of Step
        The steps that divide the seats of one chamber size.
    limit : int or None
        The levelling seats allowed per seat of the first overhang, ``None`` for no limit.
    has_odd_size : bool
        Whether a raised chamber with an even number of seats gains one more.
    provision : str or None
        The provision of the law this step follows.
    """

    limit: int | None
    has_odd_size: bool
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_own_reads(self) -> tuple[Fact, ...]:
        return (SIZE_CHAMBER,)

    def get_own_writes(self) -> tuple[Fact, ...]:
        return (SIZE_CHAMBER,)

    @staticmethod
    def _seats(state: Mapping[str, object]) -> int:
        """The seats the chamber would have: its size and the overhang on top."""
        overhang = cast(dict[str, int], state["overhang"])
        return cast(int, state["size_chamber"]) + count_seats(overhang)

    def repeat(self, start: Mapping[str, object], rounds: Rounds) -> None:
        state = rounds.run({})
        rounds.keep()
        first = count_seats(cast(dict[str, int], state["overhang"]))
        if not first:
            return
        base = self._seats(state)
        while count_seats(cast(dict[str, int], state["overhang"])):
            size = cast(int, state["size_chamber"]) + 1
            trial = rounds.run({"size_chamber": size})
            if self.limit is not None and self._seats(trial) - base > self.limit * first:
                rounds.drop(
                    f"a chamber size of {size} would need more than "
                    f"{self.limit * first} levelling seats"
                )
                break
            rounds.keep()
            state = trial
        if self.has_odd_size and self._seats(state) % 2 == 0:
            rounds.run({"size_chamber": cast(int, state["size_chamber"]) + 1})
            rounds.keep()


@dataclass(frozen=True, kw_only=True)
class RaiseInProportion(Loop):
    """Where a party holds overhang, raise the chamber once to the size its seats ask for.

    For every party with overhang the size is worked out at which all its seats, overhang
    included, are what its votes are worth
    (:func:`wahlwerk.calc.compute_size_for_seats`). The largest of these sizes is divided
    among the parties, and the block runs once more. Seats that stand outside the
    division come on top.

    Parameters
    ----------
    block : tuple of Step
        The steps that divide the seats of the raised chamber.
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units the votes are summed to, e.g. ``land``.
    provision : str or None
        The provision of the law this step follows.
    """

    section: str
    level: str
    phases: ClassVar[frozenset[str] | None] = frozenset({"allocate"})

    def get_own_reads(self) -> tuple[Fact, ...]:
        return (
            get_counts_fact(self.section, self.level, "eligible party"),
            SIZE_CHAMBER,
            SEATS_TO_APPORTION,
            ENTITLEMENT,
            OVERHANG,
        )

    def get_own_writes(self) -> tuple[Fact, ...]:
        return (SIZE_CHAMBER,)

    def repeat(self, start: Mapping[str, object], rounds: Rounds) -> None:
        overhang = cast(dict[str, int], start["overhang"])
        if not overhang:
            return
        entitled = cast(dict[str, int], start["entitlement"])
        votes = cast(Counts, start[self.get_own_reads()[0].name]).compute_column_totals()
        total = count_seats(votes)
        # the size each party with overhang asks for; the largest one covers them all
        size = max(
            calc.compute_size_for_seats(entitled[party] + more, votes[party], total)
            for party, more in overhang.items()
        )
        outside = cast(int, start["size_chamber"]) - cast(int, start["seats_to_apportion"])
        rounds.run({"size_chamber": size + outside})
        rounds.keep()
