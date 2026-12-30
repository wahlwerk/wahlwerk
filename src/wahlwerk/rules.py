"""The general steps of an election: from the tally to the chamber.

No step here knows a country. A law in ``wahlwerk.systems`` picks steps, gives them the
numbers and names its own text uses (a section, a level, a share) and cites the
provision each one follows.

The phases these steps stand in:

``frame``
    What the law fixes before any vote is looked at, e.g. the size of the chamber.
``count``
    Adding up the tally to the level where something is decided.
``qualify``
    What the counts decide before any seat is divided: who won a unit, who passes a
    threshold.
``allocate``
    Dividing the seats, deducting, raising the chamber and dividing again.
``form``
    Putting the mandates together as the chamber.

A vote in a chamber has one phase:

``ballot``
    Counting the votes of a ballot and deciding by the majority the law asks for,
    ballot after ballot.

A change in a chamber between two elections has one phase:

``succession``
    A member leaves, the seat becomes vacant, and the next person of the list takes it,
    or the unit votes again.
``caucus``
    Members form a caucus, join one or leave it.
``term``
    The term of the chamber ends.
"""

from __future__ import annotations

from calendar import monthrange
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import date
from fractions import Fraction
from typing import ClassVar, cast

from wahlwerk import calc
from wahlwerk.engine import Loop, Rounds, Skipped, Step
from wahlwerk.errors import StepError, UnresolvedTieError
from wahlwerk.facts import Fact
from wahlwerk.io import Bundle
from wahlwerk.model import (
    ABSTAIN,
    VOTES,
    ByElection,
    CaucusChange,
    Chamber,
    Counts,
    Decision,
    Departure,
    Division,
    Hierarchy,
    Lot,
    Mandate,
    NextChamberMeets,
    Quorum,
    ReserveList,
    Succession,
    Tally,
    UnitResult,
)

__all__ = [
    "SIZE_CAUCUS",
    "BY_ELECTION",
    "BY_ELECTIONS_DUE",
    "BY_ELECTION_MATTER",
    "CAUCUS_MATTER",
    "CHAMBER",
    "CHANGE_OF_CAUCUS",
    "DAY_END",
    "DAY_FIRST_MET",
    "DECISION",
    "DECISION_END_OF_TERM",
    "DIVISION",
    "DIVISION_END_OF_TERM",
    "EVENT",
    "NEXT_CHAMBER_MEETS",
    "TERM_MATTER",
    "NUMBER_BALLOT",
    "QUORUM",
    "RESERVES",
    "SUCCESSION",
    "SUCCESSION_MATTER",
    "VOTES_BALLOT",
    "VOTES_BY_CAUCUS",
    "CheckQuorum",
    "CountBallot",
    "CountBallotByCaucus",
    "DecideByMajority",
    "DecideEndOfTerm",
    "RepeatBallots",
    "SIZE_CHAMBER",
    "ELECTION",
    "ELECTION_INPUTS",
    "ENTITLEMENT",
    "HIERARCHIES",
    "LOTS",
    "LOT_ENTITLEMENT",
    "SEATS_LIST",
    "SIZE_MINIMUM",
    "OPTIONS",
    "OVERHANG",
    "SEATS_TO_APPORTION",
    "TALLY",
    "MANDATES_UNIT",
    "ApplyThreshold",
    "ApportionSeats",
    "CallByElection",
    "DeductUnitSeats",
    "ElectOnePerUnit",
    "EndTerm",
    "FillByElection",
    "FillFromReserve",
    "FormChamber",
    "MoveToCaucus",
    "RaiseByOverhang",
    "RaiseChamberSize",
    "RaiseUntilBalanced",
    "SetCaucusSizeFromAllVotes",
    "SetChamberSize",
    "SetSeatsToApportion",
    "SumVotes",
    "VacateSeat",
    "get_counts_fact",
    "get_election_inputs",
]

Method = Callable[[Mapping[str, int], int], tuple[dict[str, int], tuple[str, ...]]]
"""An apportionment formula of :mod:`wahlwerk.calc`: votes and seats in, the seats per
name and the names left in a tie out."""

# ----------------------------------------------------------------------
# Facts
# ----------------------------------------------------------------------
TALLY = Fact("tally", Tally, "The counts of the vote at the lowest units.")
OPTIONS = Fact("options", dict, "For every option the party behind it, or None.")
HIERARCHIES = Fact("hierarchies", dict, "The ways the units group upwards, by name.")
LOTS = Fact("lots", tuple, "The lots that were drawn in the election, empty if there were none.")
ELECTION_INPUTS = (TALLY, OPTIONS, HIERARCHIES, LOTS)

ELECTION = "election"
"""The matter of every law a body is elected under."""

SIZE_CHAMBER = Fact("size_chamber", int, "The seats the chamber has before overhang is added.")
SIZE_MINIMUM = Fact("size_minimum", int, "The seats the law gives the chamber at least.")
MANDATES_UNIT = Fact("mandates_unit", tuple, "The winner of the seat of each unit.")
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
SIZE_CAUCUS = Fact("size_caucus", int, "The seats a party needs to form a caucus.")
CHAMBER = Fact("chamber", Chamber, "The mandates of the body after the election.")


DIVISION = Fact("division", Division, "The recorded votes of the chamber on one question.")
NUMBER_BALLOT = Fact("number_ballot", int, "The ballot that is being counted, from 1.")
VOTES_BALLOT = Fact("votes_ballot", dict, "The votes per option in the ballot counted.")
QUORUM = Fact("quorum", Quorum, "Whether enough members were there to decide.")
DECISION = Fact("decision", Decision, "What the last ballot decided.")
DIVISION_END_OF_TERM = Fact(
    "division_end_of_term",
    tuple,
    "The recorded vote on ending the term early, as a tuple of one division; empty if none "
    "was held.",
)
DECISION_END_OF_TERM = Fact(
    "decision_end_of_term", Decision, "Whether the chamber ended its term early."
)
EVENT = Fact("event", Departure, "What changes the chamber on a day: a member leaves.")
RESERVES = Fact("reserves", dict, "Per party, the persons of its list who can still follow.")
SUCCESSION = Fact("succession", Succession, "Who took the vacant seat, and who was passed over.")
SUCCESSION_MATTER = "succession"
CHANGE_OF_CAUCUS = Fact(
    "event", CaucusChange, "What changes the chamber on a day: members join or leave a caucus."
)
CAUCUS_MATTER = "caucus"
NEXT_CHAMBER_MEETS = Fact(
    "event", NextChamberMeets, "What ends the term: the chamber elected next meets."
)
TERM_MATTER = "term"
DAY_FIRST_MET = Fact("day_first_met", date, "The day the chamber first met, which began the term.")
BY_ELECTION = Fact(
    "event", ByElection, "What changes the chamber on a day: a unit elected its member again."
)
BY_ELECTIONS_DUE = Fact(
    "by_elections_due", frozenset, "The vacant mandates that a by-election has to fill."
)
BY_ELECTION_MATTER = "by-election"
DAY_END = Fact("day_end", date, "The first day the chamber is no longer in office.")
"""The matter of every law that says who follows a member who leaves."""
VOTES_BY_CAUCUS = Fact(
    "votes_by_caucus", dict, "Per caucus, the votes per option in the ballot counted."
)


def get_counts_fact(section: str, level: str, by: str) -> Fact:
    """The fact that holds the votes of ``section`` per unit of ``level`` and per ``by``."""
    return Fact(
        f"{section} per {level} and {by}",
        Counts,
        f"The votes of the {section}, summed per {level} and per {by}.",
    )


def get_election_inputs(bundle: Bundle) -> dict[Fact, object]:
    """What a run of an electoral law starts with, taken from a bundle."""
    return {
        TALLY: bundle.tally,
        OPTIONS: dict(bundle.options),
        HIERARCHIES: dict(bundle.hierarchies),
        LOTS: bundle.lots,
    }


def _get_lot(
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


def _total(seats: Mapping[str, int]) -> int:
    return sum(seats.values())


# ----------------------------------------------------------------------
# frame
# ----------------------------------------------------------------------
@dataclass(frozen=True, kw_only=True)
class SetChamberSize(Step):
    """Set the size of the chamber as the law names it, which is also its minimum.

    Parameters
    ----------
    seats : int
        The number of seats the law names.
    provision : str or None
        The provision of the law this step follows.
    """

    seats: int
    phases: ClassVar[frozenset[str] | None] = frozenset({"frame"})

    def get_reads(self) -> tuple[Fact, ...]:
        return ()

    def get_writes(self) -> tuple[Fact, ...]:
        return (SIZE_CHAMBER, SIZE_MINIMUM)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        return {"size_chamber": self.seats, "size_minimum": self.seats}


# ----------------------------------------------------------------------
# count
# ----------------------------------------------------------------------
@dataclass(frozen=True, kw_only=True)
class SumVotes(Step):
    """Add up the votes of ``section`` to the units of ``level``, per option or party.

    Summed per party, the votes of a party's options are added, and votes for an
    option without a party are left out.

    Parameters
    ----------
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units the votes are summed to, e.g. ``land``.
    by : str
        ``option`` for each option on its own, ``party`` for the options of a party together.
    hierarchy : str
        The hierarchy along which the level is reached.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If the vote has no such hierarchy or the tally has no votes of the section.
    """

    section: str
    level: str
    by: str  # "option" or "party"
    hierarchy: str = "electoral"
    phases: ClassVar[frozenset[str] | None] = frozenset({"count"})

    def __post_init__(self) -> None:
        if self.by not in ("option", "party"):
            raise StepError(f"votes are summed by 'option' or 'party', not by {self.by!r}")

    def get_reads(self) -> tuple[Fact, ...]:
        return (TALLY, OPTIONS, HIERARCHIES)

    def get_writes(self) -> tuple[Fact, ...]:
        return (get_counts_fact(self.section, self.level, self.by),)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        tally = cast(Tally, facts["tally"])
        party_of = cast(dict[str, str | None], facts["options"])
        hierarchies = cast(dict[str, Hierarchy], facts["hierarchies"])
        if self.hierarchy not in hierarchies:
            raise StepError(f"{self.name}: the vote has no hierarchy {self.hierarchy!r}")
        tree = hierarchies[self.hierarchy]
        above: dict[str, str] = {}  # the unit of the level each counted unit lies in
        rows: dict[str, dict[str, int]] = {}
        for row in tally.rows:
            if row.kind != VOTES or row.section != self.section:
                continue
            assert row.option is not None  # a row of votes always names its option
            column = row.option if self.by == "option" else party_of[row.option]
            if column is None:
                continue  # no party behind this option
            if row.unit not in above:
                above[row.unit] = tree.get_ancestor(row.unit, self.level)
            unit = rows.setdefault(above[row.unit], {})
            unit[column] = unit[column] + row.count if column in unit else row.count
        if not rows:
            raise StepError(f"{self.name}: the tally has no votes of the {self.section!r}")
        counts = Counts(self.section, self.level, self.by, rows)
        return {self.get_writes()[0].name: counts}


# ----------------------------------------------------------------------
# qualify
# ----------------------------------------------------------------------
@dataclass(frozen=True, kw_only=True)
class ElectOnePerUnit(Step):
    """Give the seat of each unit of ``level`` to the option with the most votes there.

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
    UnresolvedTieError
        If options lead a unit with the same number of votes and no lot is on record.
    """

    section: str
    level: str
    phases: ClassVar[frozenset[str] | None] = frozenset({"qualify"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (get_counts_fact(self.section, self.level, "option"), OPTIONS, LOTS)

    def get_writes(self) -> tuple[Fact, ...]:
        return (MANDATES_UNIT,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        counts = cast(Counts, facts[self.get_reads()[0].name])
        party_of = cast(dict[str, str | None], facts["options"])
        lots = cast(tuple[Lot, ...], facts["lots"])
        winners = []
        for unit in sorted(counts.rows):
            votes = counts.rows[unit]
            leading = calc.compute_leaders(votes)
            lot = None
            if len(leading) > 1:
                lot = _get_lot(self.name, lots, self.section, unit, leading)
            (option,) = lot.winners if lot else leading
            winners.append(UnitResult(unit, option, party_of[option], votes[option], lot))
        return {"mandates_unit": tuple(winners)}


@dataclass(frozen=True, kw_only=True)
class ApplyThreshold(Step):
    """Keep the parties with at least ``share`` of the valid votes of ``section``.

    Parameters
    ----------
    share : Fraction
        The share of the valid votes a party needs, e.g. ``Fraction(5, 100)``.
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units the votes are summed to, e.g. ``land``.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If no party reaches the share.
    """

    share: Fraction
    section: str
    level: str
    phases: ClassVar[frozenset[str] | None] = frozenset({"qualify"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (get_counts_fact(self.section, self.level, "party"),)

    def get_writes(self) -> tuple[Fact, ...]:
        return (get_counts_fact(self.section, self.level, "eligible party"),)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        counts = cast(Counts, facts[self.get_reads()[0].name])
        passed = set(calc.compute_passing_share(counts.compute_column_totals(), self.share))
        if not passed:
            raise StepError(f"{self.name}: no party reaches {self.share} of the votes")
        rows = {
            unit: {party: count for party, count in row.items() if party in passed}
            for unit, row in counts.rows.items()
        }
        kept = Counts(self.section, self.level, "eligible party", rows)
        return {self.get_writes()[0].name: kept}


# ----------------------------------------------------------------------
# allocate
# ----------------------------------------------------------------------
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
    StepError
        If more unit seats stand outside the division than the chamber has seats.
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
        winners = cast(tuple[UnitResult, ...], facts["mandates_unit"])
        eligible = cast(Counts, facts[self.get_reads()[2].name]).compute_column_totals()
        outside = sum(1 for winner in winners if winner.party not in eligible)
        if outside > size:
            raise StepError(
                f"{self.name}: {outside} unit seats stand outside the division, more than "
                f"the {size} seats of the chamber"
            )
        return {"seats_to_apportion": size - outside}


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
        lot = _get_lot(self.name, cast(tuple[Lot, ...], facts["lots"]), self.section, size, tied)
        left = size - _total(seats)  # the seats nobody has for certain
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
        every = _total(cast(Counts, facts[self.get_reads()[0].name]).compute_column_totals())
        counted = _total(cast(Counts, facts[self.get_reads()[1].name]).compute_column_totals())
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
        overhang = _total(cast(dict[str, int], facts["overhang"]))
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
        return cast(int, state["size_chamber"]) + _total(overhang)

    def repeat(self, start: Mapping[str, object], rounds: Rounds) -> None:
        state = rounds.run({})
        rounds.keep()
        first = _total(cast(dict[str, int], state["overhang"]))
        if not first:
            return
        base = self._seats(state)
        while _total(cast(dict[str, int], state["overhang"])):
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


# ----------------------------------------------------------------------
# form
# ----------------------------------------------------------------------
@dataclass(frozen=True, kw_only=True)
class FormChamber(Step):
    """Put the chamber together: the seat of every unit, and each party's list seats.

    Parameters
    ----------
    provision : str or None
        The provision of the law this step follows.
    """

    phases: ClassVar[frozenset[str] | None] = frozenset({"form"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (MANDATES_UNIT, SEATS_LIST, SIZE_MINIMUM)

    def get_writes(self) -> tuple[Fact, ...]:
        return (CHAMBER,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        winners = cast(tuple[UnitResult, ...], facts["mandates_unit"])
        seats_list = cast(dict[str, int], facts["seats_list"])
        mandates = [Mandate(w.unit, w.party, w.unit) for w in winners]
        for party, seats in seats_list.items():
            mandates += [Mandate(f"list.{party}.{n:03d}", party, None) for n in range(1, seats + 1)]
        return {"chamber": Chamber(tuple(mandates), cast(int, facts["size_minimum"]))}


# ----------------------------------------------------------------------
# ballot: from the chamber to a decision
# ----------------------------------------------------------------------
BASES = ("members", "votes_cast", "votes_without_abstentions")
"""What a majority can be taken of."""


def _count_ballot(name: str, division: Division, number: int, chamber: Chamber) -> dict[str, int]:
    """The votes of ballot ``number``, refused if the chamber cannot have cast them."""
    votes = dict(division.ballots[number - 1])
    if division.choices:
        seats = {mandate.id for mandate in chamber.mandates} - chamber.vacant
        strangers = sorted(set(division.choices[number - 1]) - seats)
        if strangers:
            raise StepError(
                f"{name}: ballot {number} records the choice of {strangers[:3]}, "
                "which are not mandates of the chamber or are vacant"
            )
    if _total(votes) > chamber.number_seated:
        raise StepError(
            f"{name}: ballot {number} records {_total(votes)} votes, "
            f"the chamber has {chamber.number_seated} members"
        )
    return votes


def _compute_base(name: str, of: str, division: Division, votes: dict[str, int], size: int) -> int:
    """The number a majority is taken of, one of :data:`BASES`."""
    if of == "members":
        return size
    if of == "votes_cast":
        return _total(votes)
    # an abstention under another name would be counted as a vote cast
    if ABSTAIN not in division.options:
        raise StepError(
            f"{name}: abstentions are not votes cast, and the record does not say how many "
            f"there were; its options {list(division.options)} must list {ABSTAIN!r}"
        )
    return sum(count for option, count in votes.items() if option != ABSTAIN)


def _decide(
    division: Division,
    votes: dict[str, int],
    needed: int,
    *,
    base: str,
    number: int,
    is_quorum_met: bool | None = None,
) -> Decision:
    """The decision of a ballot: the leading candidate wins with at least ``needed`` votes.

    Without a quorum nobody wins.
    """
    # only a candidate can win; votes against and abstentions are counted, not chosen
    standing = {name: votes[name] if name in votes else 0 for name in division.candidates}
    leading = calc.compute_leaders(standing)
    most = standing[leading[0]]
    is_reached = most >= needed and len(leading) == 1 and is_quorum_met is not False
    return Decision(
        is_reached=is_reached,
        chosen=leading[0] if is_reached else None,
        votes=most,
        votes_needed=needed,
        base=base,
        number_ballot=number,
        is_quorum_met=is_quorum_met,
    )


@dataclass(frozen=True, kw_only=True)
class CountBallot(Step):
    """Take the votes of the ballot in turn from the record of the division.

    Parameters
    ----------
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If more votes are on record than the chamber has members, or a named vote
        holds the choice of a mandate the chamber does not have.
    """

    phases: ClassVar[frozenset[str] | None] = frozenset({"ballot"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (DIVISION, NUMBER_BALLOT, CHAMBER)

    def get_writes(self) -> tuple[Fact, ...]:
        return (VOTES_BALLOT,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        division = cast(Division, facts["division"])
        number = cast(int, facts["number_ballot"])
        chamber = cast(Chamber, facts["chamber"])
        return {"votes_ballot": _count_ballot(self.name, division, number, chamber)}


@dataclass(frozen=True, kw_only=True)
class CountBallotByCaucus(Step):
    """Add up a named ballot per caucus: how the members of each caucus voted.

    A vote on record as counts only cannot be split this way; the step then records
    that it was skipped. Mandates in no caucus are counted under ``none``.

    Parameters
    ----------
    provision : str or None
        The provision of the law this step follows.
    """

    phases: ClassVar[frozenset[str] | None] = frozenset({"ballot"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (DIVISION, NUMBER_BALLOT, CHAMBER)

    def get_writes(self) -> tuple[Fact, ...]:
        return (VOTES_BY_CAUCUS,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object] | Skipped:
        division = cast(Division, facts["division"])
        chamber = cast(Chamber, facts["chamber"])
        if not division.choices:
            return Skipped("the vote is on record as counts only")
        split: dict[str, dict[str, int]] = {}
        for mandate, option in division.choices[cast(int, facts["number_ballot"]) - 1].items():
            votes = split.setdefault(chamber.get_caucus_of(mandate) or "none", {})
            votes[option] = votes[option] + 1 if option in votes else 1
        return {"votes_by_caucus": split}


@dataclass(frozen=True, kw_only=True)
class CheckQuorum(Step):
    """Check that more than ``share`` of the members were there for the ballot.

    Members counted as present settle it. Where nobody counted them, the votes cast
    can prove that enough were there. If they do not, a law that presumes a quorum
    until its lack is established lets the ballot stand.

    Parameters
    ----------
    share : Fraction
        The share of the members that has to be exceeded, e.g. ``Fraction(1, 2)``.
    is_presumed : bool
        Whether the law presumes a quorum until its lack is established.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If more members are recorded as present than the chamber has, or if nothing on
        record shows a quorum and the law does not presume one.
    """

    share: Fraction
    is_presumed: bool
    phases: ClassVar[frozenset[str] | None] = frozenset({"ballot"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (DIVISION, NUMBER_BALLOT, VOTES_BALLOT, CHAMBER)

    def get_writes(self) -> tuple[Fact, ...]:
        return (QUORUM,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        division = cast(Division, facts["division"])
        number = cast(int, facts["number_ballot"])
        chamber = cast(Chamber, facts["chamber"])
        votes = _total(cast(dict[str, int], facts["votes_ballot"]))
        needed = calc.compute_majority_needed(chamber.size, self.share)
        if division.present:
            present = division.present[number - 1]
            if present > chamber.number_seated:
                raise StepError(
                    f"{self.name}: ballot {number} records {present} members present, "
                    f"the chamber has {chamber.number_seated}"
                )
            return {"quorum": Quorum(present >= needed, needed, present, "count")}
        if votes >= needed:
            return {"quorum": Quorum(True, needed, None, "votes")}
        if not self.is_presumed:
            raise StepError(
                f"{self.name}: ballot {number} has {votes} votes, {needed} members have to be "
                "present, and the record does not say how many were"
            )
        return {"quorum": Quorum(True, needed, None, "presumption")}


@dataclass(frozen=True, kw_only=True)
class DecideByMajority(Step):
    """Decide the ballot: the leading candidate wins with more than ``share`` of the base.

    With ``is_share_enough`` exactly the share is enough, as for two thirds.

    Parameters
    ----------
    of : str
        What the majority is taken of: ``members`` for the seats of the chamber, vacant
        ones included,
        ``votes_cast`` for everything cast in the ballot, abstentions included,
        ``votes_without_abstentions`` where the law counts an abstention as no vote.
    share : Fraction
        The share that has to be exceeded, e.g. ``Fraction(1, 2)``.
    is_share_enough : bool
        Whether exactly the share is enough: yes for a majority of two thirds, no for
        a majority of one half.
    needs_quorum : bool
        Whether nothing is decided without a quorum. :class:`CheckQuorum` then stands
        before this step.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If abstentions are to be left out and the record does not list them.
    """

    of: str
    share: Fraction
    is_share_enough: bool = False
    needs_quorum: bool = False
    phases: ClassVar[frozenset[str] | None] = frozenset({"ballot"})

    def __post_init__(self) -> None:
        if self.of not in BASES:
            raise StepError(f"a majority is taken of one of {list(BASES)}, not of {self.of!r}")

    def get_reads(self) -> tuple[Fact, ...]:
        reads = (DIVISION, NUMBER_BALLOT, VOTES_BALLOT, CHAMBER)
        return (*reads, QUORUM) if self.needs_quorum else reads

    def get_writes(self) -> tuple[Fact, ...]:
        return (DECISION,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        division = cast(Division, facts["division"])
        votes = cast(dict[str, int], facts["votes_ballot"])
        size = cast(Chamber, facts["chamber"]).size
        base = _compute_base(self.name, self.of, division, votes, size)
        if self.is_share_enough:
            needed = calc.compute_share_needed(base, self.share)
        else:
            needed = calc.compute_majority_needed(base, self.share)
        decision = _decide(
            division,
            votes,
            needed,
            base=self.of,
            number=cast(int, facts["number_ballot"]),
            is_quorum_met=cast(Quorum, facts["quorum"]).is_met if self.needs_quorum else None,
        )
        return {"decision": decision}


@dataclass(frozen=True, kw_only=True)
class DecideEndOfTerm(Step):
    """After ballots without a result, let the chamber decide on ending its term early.

    The vote is a question of its own, with its own record. If the term is ended, no
    further ballot is held; if it is not, the next ballot follows.

    Parameters
    ----------
    after : int
        How many ballots without a result come before this vote.
    share : Fraction
        The share of the members that has to be exceeded, e.g. ``Fraction(1, 2)``.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If the record does not follow this order: a further ballot without this vote or
        after the term was ended, or this vote before it is due. Also if the record is
        not one ballot of the same body on one proposal.
    """

    after: int
    share: Fraction
    phases: ClassVar[frozenset[str] | None] = frozenset({"ballot"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (DIVISION, DECISION, DIVISION_END_OF_TERM, CHAMBER)

    def get_writes(self) -> tuple[Fact, ...]:
        return (DECISION_END_OF_TERM,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object] | Skipped:
        election = cast(Division, facts["division"])
        last = cast(Decision, facts["decision"])
        held = cast(tuple[Division, ...], facts["division_end_of_term"])
        on_record = len(election.ballots)
        is_due = on_record >= self.after and not last.is_reached
        if not held:
            if on_record > self.after:
                raise StepError(
                    f"{self.name}: ballot {self.after + 1} is on record without the vote on "
                    "ending the term that comes before it"
                )
            if last.is_reached:
                return Skipped(f"ballot {last.number_ballot} decided")
            return Skipped("no vote on ending the term is on record")
        if not is_due:
            raise StepError(
                f"{self.name}: a vote on ending the term is on record, but it is held only "
                f"after {self.after} ballots without a result"
            )
        question = held[0]
        if len(held) > 1 or len(question.ballots) != 1 or len(question.candidates) != 1:
            raise StepError(
                f"{self.name}: the vote on ending the term is one ballot on one proposal"
            )
        if question.body != election.body:
            raise StepError(
                f"{self.name}: the vote on ending the term is of {question.body!r}, "
                f"the ballots are of {election.body!r}"
            )
        chamber = cast(Chamber, facts["chamber"])
        votes = _count_ballot(self.name, question, 1, chamber)
        needed = calc.compute_majority_needed(chamber.size, self.share)
        decision = _decide(question, votes, needed, base="members", number=1)
        if decision.is_reached and on_record > self.after:
            raise StepError(
                f"{self.name}: the term was ended with {decision.votes} votes, but ballot "
                f"{self.after + 1} is on record"
            )
        return {"decision_end_of_term": decision}


@dataclass(frozen=True, kw_only=True)
class RepeatBallots(Loop):
    """Run the block for each ballot on record, until one decides.

    Parameters
    ----------
    block : tuple of Step
        The steps of one ballot: count it, decide it.
    number_ballots : int
        How many ballots this rule covers.
    number_first : int
        The first ballot this rule covers. A law that decides later ballots by another
        majority has a rule of its own for them.
    is_last_rule : bool
        Whether no other rule of the law covers further ballots.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If a ballot is on record that no rule covers, or ballots are on record after
        one has decided.
    """

    number_ballots: int
    number_first: int = 1
    is_last_rule: bool = True
    phases: ClassVar[frozenset[str] | None] = frozenset({"ballot"})

    def get_own_reads(self) -> tuple[Fact, ...]:
        return (DIVISION,)

    def get_own_writes(self) -> tuple[Fact, ...]:
        return (NUMBER_BALLOT,)

    def repeat(self, start: Mapping[str, object], rounds: Rounds) -> None:
        on_record = len(cast(Division, start["division"]).ballots)
        last = self.number_first + self.number_ballots - 1
        for number in range(self.number_first, min(on_record, last) + 1):
            state = rounds.run({"number_ballot": number})
            rounds.keep()
            if cast(Decision, state["decision"]).is_reached and number < on_record:
                raise StepError(
                    f"{self.name}: ballot {number} decided, but {on_record} ballots are on record"
                )
        if self.is_last_rule and on_record > last:
            raise StepError(
                f"{self.name}: ballot {last + 1} is on record, and this rule covers "
                f"{self.number_ballots} ballots, up to ballot {last}"
            )


# ----------------------------------------------------------------------
# succession: a member leaves, a successor follows
# ----------------------------------------------------------------------
@dataclass(frozen=True, kw_only=True)
class VacateSeat(Step):
    """Take the member who leaves out of the chamber; the seat becomes vacant.

    Parameters
    ----------
    reasons : tuple of str
        The reasons for leaving that this rule covers.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If the member leaves for a reason the rule does not cover.
    InputError
        If the chamber has no such mandate or it is vacant already.
    """

    reasons: tuple[str, ...]
    phases: ClassVar[frozenset[str] | None] = frozenset({"succession"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (CHAMBER, EVENT)

    def get_writes(self) -> tuple[Fact, ...]:
        return (CHAMBER,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        departure = cast(Departure, facts["event"])
        if departure.reason not in self.reasons:
            raise StepError(
                f"{self.name}: mandate {departure.mandate!r} is left because of "
                f"{departure.reason!r}; this rule covers {list(self.reasons)}"
            )
        return {"chamber": cast(Chamber, facts["chamber"]).with_vacancy(departure.mandate)}


@dataclass(frozen=True, kw_only=True)
class FillFromReserve(Step):
    """Give the vacant seat to the next person on the list of its party.

    Passed over is who can no longer follow, who already sits in the chamber, and who
    has left the party since the day the law names. Whoever is passed over is off the
    list for good, and so is the successor. If nobody is left, the seat stays vacant.

    A seat of no party has no list. The step is then skipped and the seat stays vacant.

    Parameters
    ----------
    left_party_since : str
        From which day on leaving the party counts: after the ``election`` or after the
        ``nomination`` of the candidates.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If no list of the party is on record. A list that is used up is recorded as an
        empty one. Also if somebody left the party and the day that counts from is not
        on record.
    """

    left_party_since: str
    phases: ClassVar[frozenset[str] | None] = frozenset({"succession"})

    def __post_init__(self) -> None:
        if self.left_party_since not in ("election", "nomination"):
            raise StepError(
                "leaving the party counts since the 'election' or the 'nomination', "
                f"not since {self.left_party_since!r}"
            )

    def get_reads(self) -> tuple[Fact, ...]:
        return (CHAMBER, EVENT, RESERVES)

    def get_writes(self) -> tuple[Fact, ...]:
        return (CHAMBER, RESERVES, SUCCESSION)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object] | Skipped:
        chamber = cast(Chamber, facts["chamber"])
        lists = cast(dict[str, ReserveList], facts["reserves"])
        mandate = chamber.get_mandate(cast(Departure, facts["event"]).mandate)
        if mandate.party is None:
            return Skipped("the seat belongs to no party, so no list fills it")
        if mandate.party not in lists:
            raise StepError(
                f"{self.name}: no list of {mandate.party!r} is on record; "
                f"on record are {sorted(lists)}"
            )
        reserve_list = lists[mandate.party]
        since: date | None = reserve_list.day_election
        if self.left_party_since == "nomination":
            since = reserve_list.day_nomination
        seated = {m.holder for m in chamber.mandates if m.holder}
        passed_over: dict[str, str] = {}
        successor: str | None = None
        for reserve in reserve_list.reserves:
            if reserve.out_because is not None:
                passed_over[reserve.name] = reserve.out_because
            elif reserve.name in seated:
                passed_over[reserve.name] = "already sits in the chamber"
            elif reserve.left_party_on is not None and since is None:
                raise StepError(
                    f"{self.name}: {reserve.name!r} left the party on {reserve.left_party_on}; "
                    f"whether that counts depends on the day of the nomination of "
                    f"{mandate.party!r}, which is not on record"
                )
            elif reserve.left_party_on is not None and since and reserve.left_party_on > since:
                passed_over[reserve.name] = f"left the party on {reserve.left_party_on}"
            else:
                successor = reserve.name
                break
        # the successor and everyone before him or her are off the list
        used = len(passed_over) + (successor is not None)
        left = replace(reserve_list, reserves=reserve_list.reserves[used:])
        if successor is not None:
            chamber = chamber.with_successor(mandate.id, successor)
        return {
            "chamber": chamber,
            "reserves": {**lists, mandate.party: left},
            "succession": Succession(mandate.id, successor, passed_over),
        }


def _add_months(day: date, months: int) -> date:
    """The same day of the month ``months`` later, or the last one of a shorter month."""
    years, month = divmod(day.month - 1 + months, 12)
    year, month = day.year + years, month + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


@dataclass(frozen=True, kw_only=True)
class CallByElection(Step):
    """Have the unit of a vacant seat vote again if no list stands behind the seat.

    That is the seat of a member who won a unit and stood for no party. A seat of a party
    is filled from its list or stays vacant, and the step is skipped. It is also skipped
    late in the term, when the law leaves the seat vacant.

    Parameters
    ----------
    months : int
        For how many months of the term, counted from the first meeting, a seat is filled
        in this way.
    provision : str or None
        The provision of the law this step follows.
    """

    months: int
    phases: ClassVar[frozenset[str] | None] = frozenset({"succession"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (CHAMBER, EVENT, DAY_FIRST_MET, BY_ELECTIONS_DUE)

    def get_writes(self) -> tuple[Fact, ...]:
        return (BY_ELECTIONS_DUE,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object] | Skipped:
        departure = cast(Departure, facts["event"])
        mandate = cast(Chamber, facts["chamber"]).get_mandate(departure.mandate)
        if mandate.party is not None:
            return Skipped("the seat belongs to a party, so its list decides")
        # the event has the first day without the member; the day before was the last one
        limit = _add_months(cast(date, facts["day_first_met"]), self.months)
        if departure.day > limit:
            return Skipped(
                f"the member left after the first {self.months} months of the term, "
                "so the seat stays vacant"
            )
        due = cast(frozenset[str], facts["by_elections_due"])
        return {"by_elections_due": due | {mandate.id}}


@dataclass(frozen=True, kw_only=True)
class FillByElection(Step):
    """Give a vacant seat to the winner of the by-election in its unit.

    No other seat changes: the seats of the parties are not divided again.

    Parameters
    ----------
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If no by-election is due for the seat, or the vote was held in another unit or in
        several.
    """

    phases: ClassVar[frozenset[str] | None] = frozenset({"succession"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (CHAMBER, BY_ELECTION, BY_ELECTIONS_DUE, MANDATES_UNIT)

    def get_writes(self) -> tuple[Fact, ...]:
        return (CHAMBER, BY_ELECTIONS_DUE)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        chamber = cast(Chamber, facts["chamber"])
        event = cast(ByElection, facts["event"])
        due = cast(frozenset[str], facts["by_elections_due"])
        if event.mandate not in due:
            raise StepError(
                f"{self.name}: no by-election is due for {event.mandate!r}, only for {sorted(due)}"
            )
        winners = cast(tuple[UnitResult, ...], facts["mandates_unit"])
        unit = chamber.get_mandate(event.mandate).won_in
        if [winner.unit for winner in winners] != [unit]:
            raise StepError(
                f"{self.name}: the seat {event.mandate!r} is filled by a vote in {unit!r}, "
                f"the votes are from {[winner.unit for winner in winners]}"
            )
        return {
            "chamber": chamber.with_elected(event.mandate, winners[0].party, event.holder),
            "by_elections_due": due - {event.mandate},
        }


# ----------------------------------------------------------------------
# caucus: who acts together
# ----------------------------------------------------------------------
@dataclass(frozen=True, kw_only=True)
class MoveToCaucus(Step):
    """Carry out what members declare: they form a caucus, join one, or leave theirs.

    A caucus is one of a party, and its key is the key of the party. The party must have
    passed the threshold of the election, whoever joins must have been elected for it,
    and a caucus that is formed needs the size of ``size_caucus``. Leaving is free. A
    caucus that has become smaller than that size stays one.

    Parameters
    ----------
    section, level : str
        Where the election applied its threshold: the vote on the paper and the level.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If the caucus is not allowed. Also if a member was elected for another party or
        for none: he or she may belong to the party now, but that is not on record.
    """

    section: str
    level: str
    phases: ClassVar[frozenset[str] | None] = frozenset({"caucus"})

    def get_reads(self) -> tuple[Fact, ...]:
        eligible = get_counts_fact(self.section, self.level, "eligible party")
        return (CHAMBER, CHANGE_OF_CAUCUS, eligible, SIZE_CAUCUS)

    def get_writes(self) -> tuple[Fact, ...]:
        return (CHAMBER,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        chamber = cast(Chamber, facts["chamber"])
        change = cast(CaucusChange, facts["event"])
        moved = chamber.with_caucus(change.caucus, change.mandates)
        if change.caucus is None:
            return {"chamber": moved}

        eligible = cast(Counts, facts[self.get_reads()[2].name]).compute_column_totals()
        if change.caucus not in eligible:
            raise StepError(
                f"{self.name}: no caucus of {change.caucus!r}, which did not pass the "
                f"threshold; those that did are {sorted(eligible)}"
            )
        others = sorted(m for m in change.mandates if chamber.get_mandate(m).party != change.caucus)
        if others:
            raise StepError(
                f"{self.name}: {others[:3]} were not elected for {change.caucus!r}, and "
                "whether they belong to that party now is not on record"
            )
        # the size is asked for when the caucus is formed, not when somebody joins later
        is_new = change.caucus not in {caucus.id for caucus in chamber.caucuses}
        size = cast(int, facts["size_caucus"])
        if is_new and len(change.mandates) < size:
            raise StepError(
                f"{self.name}: a caucus needs {size} members, "
                f"{change.caucus!r} would have {len(change.mandates)}"
            )
        return {"chamber": moved}


# ----------------------------------------------------------------------
# term: how long the chamber is in office
# ----------------------------------------------------------------------
@dataclass(frozen=True, kw_only=True)
class EndTerm(Step):
    """End the term on the day the chamber elected next meets.

    That day belongs to the new chamber.

    Parameters
    ----------
    provision : str or None
        The provision of the law this step follows.
    """

    phases: ClassVar[frozenset[str] | None] = frozenset({"term"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (NEXT_CHAMBER_MEETS,)

    def get_writes(self) -> tuple[Fact, ...]:
        return (DAY_END,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        return {"day_end": cast(NextChamberMeets, facts["event"]).day}
