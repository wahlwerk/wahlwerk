"""Phase ``qualify``: who won a unit, and who passes a threshold."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Set
from dataclasses import dataclass
from fractions import Fraction
from typing import ClassVar, cast

from wahlwerk import calc
from wahlwerk.engine import Step
from wahlwerk.errors import StepError
from wahlwerk.facts import Fact
from wahlwerk.model import Counts, Hierarchy, Lot, UnitResult
from wahlwerk.rules.election.facts import (
    HIERARCHIES,
    LOTS,
    OPTIONS,
    get_cast_fact,
    get_cast_per_unit_fact,
    get_lot,
)
from wahlwerk.rules.shared import MANDATES_UNIT, get_counts_fact

__all__ = [
    "AdmitEveryParty",
    "ApplyThreshold",
    "ApplyThresholdPerPart",
    "ApplyThresholdPerUnit",
    "ElectNobodyPerUnit",
    "ElectOnePerUnit",
]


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
                lot = get_lot(self.name, lots, self.section, unit, leading)
            (option,) = lot.winners if lot else leading
            winners.append(UnitResult(unit, option, party_of[option], votes[option], lot))
        return {"mandates_unit": tuple(winners)}

    def get_stand_in(self) -> Step:
        return ElectNobodyPerUnit()


@dataclass(frozen=True, kw_only=True)
class ElectNobodyPerUnit(Step):
    """Give no seat to a unit, so that every seat comes from a list.

    Parameters
    ----------
    provision : str or None
        The provision of the law this step follows.
    """

    phases: ClassVar[frozenset[str] | None] = frozenset({"qualify"})

    def get_reads(self) -> tuple[Fact, ...]:
        return ()

    def get_writes(self) -> tuple[Fact, ...]:
        return (MANDATES_UNIT,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        return {"mandates_unit": ()}


@dataclass(frozen=True, kw_only=True)
class AdmitEveryParty(Step):
    """Let every party with a vote take part in the division: a law without a threshold.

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
        If no party has a vote.
    """

    section: str
    level: str
    phases: ClassVar[frozenset[str] | None] = frozenset({"qualify"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (get_counts_fact(self.section, self.level, "party"),)

    def get_writes(self) -> tuple[Fact, ...]:
        return (get_counts_fact(self.section, self.level, "eligible party"),)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        counts = cast(Counts, facts[self.get_reads()[0].name])
        passed = {party for party, votes in counts.compute_column_totals().items() if votes}
        return {self.get_writes()[0].name: _keep(self, counts, passed, Fraction(0))}


@dataclass(frozen=True, kw_only=True)
class ApplyThreshold(Step):
    """Keep the parties with at least ``share`` of the votes of ``section``.

    Where the law has it, a party with enough unit seats takes part as well.

    Parameters
    ----------
    share : Fraction
        The share of the votes a party needs, e.g. ``Fraction(5, 100)``.
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units the votes are summed to, e.g. ``land``.
    counts_invalid : bool
        Whether the share is taken of all votes cast, invalid ones included, and not of
        the valid votes only.
    number_unit_seats : int or None
        The unit seats that do in place of the share, ``None`` if the law has no such rule.
    exempt : tuple of str
        The parties the share is not asked of, e.g. those of a national minority. They take
        part with whatever votes they have.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If no party takes part.
    """

    share: Fraction
    section: str
    level: str
    counts_invalid: bool = False
    number_unit_seats: int | None = None
    exempt: tuple[str, ...] = ()
    phases: ClassVar[frozenset[str] | None] = frozenset({"qualify"})

    def get_reads(self) -> tuple[Fact, ...]:
        reads = [get_counts_fact(self.section, self.level, "party")]
        if self.counts_invalid:
            reads.append(get_cast_fact(self.section))
        if self.number_unit_seats is not None:
            reads.append(MANDATES_UNIT)
        return tuple(reads)

    def get_writes(self) -> tuple[Fact, ...]:
        return (get_counts_fact(self.section, self.level, "eligible party"),)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        counts = cast(Counts, facts[self.get_reads()[0].name])
        votes = counts.compute_column_totals()
        total = sum(votes.values())
        if self.counts_invalid:
            total = cast(int, facts[get_cast_fact(self.section).name])
        passed = set(calc.compute_passing_share(votes, self.share, total=total))
        if self.number_unit_seats is not None:
            winners = cast(tuple[UnitResult, ...], facts["mandates_unit"])
            won = Counter(winner.party for winner in winners)
            passed |= {party for party in votes if won[party] >= self.number_unit_seats}
        passed |= {party for party in self.exempt if party in votes}
        return {self.get_writes()[0].name: _keep(self, counts, passed, self.share)}

    def get_stand_in(self) -> Step:
        return AdmitEveryParty(section=self.section, level=self.level)


@dataclass(frozen=True, kw_only=True)
class ApplyThresholdPerPart(Step):
    """Keep the parties with at least ``share`` of the votes cast in one part of the area.

    One part is enough, and the party then takes part with its votes everywhere. A party with
    enough unit seats, wherever they lie, takes part as well.

    Parameters
    ----------
    share : Fraction
        The share of the votes a party needs, e.g. ``Fraction(5, 100)``.
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units the votes are summed to for the division of the seats.
    part : str
        The level of the parts the share is reached in.
    number_unit_seats : int
        The unit seats that do in place of the share.
    counts_invalid : bool
        Whether the share is taken of all votes cast in the part, invalid ones included, and
        not of the valid votes only.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If no party takes part.
    """

    share: Fraction
    section: str
    level: str
    part: str
    number_unit_seats: int
    counts_invalid: bool = True
    phases: ClassVar[frozenset[str] | None] = frozenset({"qualify"})

    def get_reads(self) -> tuple[Fact, ...]:
        reads = (
            get_counts_fact(self.section, self.level, "party"),
            get_counts_fact(self.section, self.part, "party"),
            MANDATES_UNIT,
        )
        if self.counts_invalid:
            return (*reads, get_cast_per_unit_fact(self.section, self.part))
        return reads

    def get_writes(self) -> tuple[Fact, ...]:
        return (get_counts_fact(self.section, self.level, "eligible party"),)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        counts, per_part = (cast(Counts, facts[fact.name]) for fact in self.get_reads()[:2])
        winners = cast(tuple[UnitResult, ...], facts["mandates_unit"])
        won = Counter(winner.party for winner in winners)
        passed = {
            party
            for party in counts.compute_column_totals()
            if won[party] >= self.number_unit_seats
        }
        for part, votes in per_part.rows.items():
            total = sum(votes.values())
            if self.counts_invalid:
                total = cast(dict[str, int], facts[self.get_reads()[3].name])[part]
            passed |= set(calc.compute_passing_share(votes, self.share, total=total))
        return {self.get_writes()[0].name: _keep(self, counts, passed, self.share)}

    def get_stand_in(self) -> Step:
        return AdmitEveryParty(section=self.section, level=self.level)


@dataclass(frozen=True, kw_only=True)
class ApplyThresholdPerUnit(Step):
    """Keep in each unit the parties with at least ``share`` of the votes of that unit.

    Every unit of ``level`` asks the share by itself: a party takes part where it reaches it
    and nowhere else. Where the law has it, a party with enough unit seats in the unit takes
    part there as well. For a law that divides the seats of each unit by itself.

    Parameters
    ----------
    share : Fraction
        The share of the valid votes of a unit a party needs there, e.g. ``Fraction(5, 100)``.
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units that ask the share, e.g. ``land``.
    number_unit_seats : int or None
        The unit seats won in the unit that do in place of the share, ``None`` if the law has
        no such rule.
    hierarchy : str
        The hierarchy that says in which unit a won seat lies.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If no party takes part in a unit.
    """

    share: Fraction
    section: str
    level: str
    number_unit_seats: int | None = None
    hierarchy: str = "electoral"
    phases: ClassVar[frozenset[str] | None] = frozenset({"qualify"})

    def get_reads(self) -> tuple[Fact, ...]:
        counts = get_counts_fact(self.section, self.level, "party")
        if self.number_unit_seats is None:
            return (counts,)
        return (counts, MANDATES_UNIT, HIERARCHIES)

    def get_writes(self) -> tuple[Fact, ...]:
        return (get_counts_fact(self.section, self.level, "eligible party"),)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        counts = cast(Counts, facts[self.get_reads()[0].name])
        won: Counter[tuple[str, str | None]] = Counter()
        if self.number_unit_seats is not None:
            tree = cast(dict[str, Hierarchy], facts["hierarchies"])[self.hierarchy]
            for winner in cast(tuple[UnitResult, ...], facts["mandates_unit"]):
                won[(tree.get_ancestor(winner.unit, self.level), winner.party)] += 1
        rows: dict[str, dict[str, int]] = {}
        for unit, votes in counts.rows.items():
            passed = set(calc.compute_passing_share(votes, self.share, total=sum(votes.values())))
            if self.number_unit_seats is not None:
                passed |= {p for p in votes if won[(unit, p)] >= self.number_unit_seats}
            if not passed:
                raise StepError(
                    f"{self.name}: no party reaches {self.share} of the votes in {unit!r}"
                )
            rows[unit] = {party: count for party, count in votes.items() if party in passed}
        return {
            self.get_writes()[0].name: Counts(counts.section, counts.level, "eligible party", rows)
        }

    def get_stand_in(self) -> Step:
        return AdmitEveryParty(section=self.section, level=self.level)


def _keep(step: Step, counts: Counts, passed: Set[str], share: Fraction) -> Counts:
    """The counts of the parties that take part, under the name the next steps read."""
    if not passed:
        raise StepError(f"{step.name}: no party reaches {share} of the votes")
    rows = {
        unit: {party: count for party, count in row.items() if party in passed}
        for unit, row in counts.rows.items()
    }
    return Counts(counts.section, counts.level, "eligible party", rows)
