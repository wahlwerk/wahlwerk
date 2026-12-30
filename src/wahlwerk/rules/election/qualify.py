"""Phase ``qualify``: who won a unit, and who passes a threshold."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import ClassVar, cast

from wahlwerk import calc
from wahlwerk.engine import Step
from wahlwerk.errors import StepError
from wahlwerk.facts import Fact
from wahlwerk.model import Counts, Lot, UnitResult
from wahlwerk.rules.election.facts import LOTS, OPTIONS, get_cast_fact, get_lot
from wahlwerk.rules.shared import MANDATES_UNIT, get_counts_fact

__all__ = ["ApplyThreshold", "ElectOnePerUnit"]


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
        if not passed:
            raise StepError(f"{self.name}: no party reaches {self.share} of the votes")
        rows = {
            unit: {party: count for party, count in row.items() if party in passed}
            for unit, row in counts.rows.items()
        }
        kept = Counts(self.section, self.level, "eligible party", rows)
        return {self.get_writes()[0].name: kept}
