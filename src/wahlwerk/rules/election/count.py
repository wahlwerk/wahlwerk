"""Phase ``count``: adding up the tally to where something is decided."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import ClassVar, cast

from wahlwerk.engine import Step
from wahlwerk.errors import StepError
from wahlwerk.facts import Fact
from wahlwerk.model import INVALID, VOTES, Counts, Hierarchy, Tally, TallyRow
from wahlwerk.rules.election.facts import (
    HIERARCHIES,
    OPTIONS,
    TALLY,
    get_cast_fact,
    get_cast_per_unit_fact,
)
from wahlwerk.rules.shared import get_counts_fact

__all__ = ["SumCastVotes", "SumCastVotesPerUnit", "SumVotes"]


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


@dataclass(frozen=True, kw_only=True)
class SumCastVotes(Step):
    """Add up all votes cast in ``section``, the invalid ones included.

    Parameters
    ----------
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If the tally does not count the invalid votes of the section.
    """

    section: str
    phases: ClassVar[frozenset[str] | None] = frozenset({"count"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (TALLY,)

    def get_writes(self) -> tuple[Fact, ...]:
        return (get_cast_fact(self.section),)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        rows = _get_cast_rows(self, cast(Tally, facts["tally"]), self.section)
        return {self.get_writes()[0].name: sum(row.count for row in rows)}


@dataclass(frozen=True, kw_only=True)
class SumCastVotesPerUnit(Step):
    """Add up all votes cast in ``section`` in each unit of ``level``, the invalid ones included.

    Parameters
    ----------
    section : str
        The vote on the paper the step works on, e.g. ``zweitstimme``.
    level : str
        The level of the units the votes are summed to.
    hierarchy : str
        The hierarchy along which the level is reached.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If the vote has no such hierarchy, or the tally does not count the invalid votes of
        the section.
    """

    section: str
    level: str
    hierarchy: str = "electoral"
    phases: ClassVar[frozenset[str] | None] = frozenset({"count"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (TALLY, HIERARCHIES)

    def get_writes(self) -> tuple[Fact, ...]:
        return (get_cast_per_unit_fact(self.section, self.level),)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        rows = _get_cast_rows(self, cast(Tally, facts["tally"]), self.section)
        hierarchies = cast(dict[str, Hierarchy], facts["hierarchies"])
        if self.hierarchy not in hierarchies:
            raise StepError(f"{self.name}: the vote has no hierarchy {self.hierarchy!r}")
        tree = hierarchies[self.hierarchy]
        totals: Counter[str] = Counter()
        for row in rows:
            totals[tree.get_ancestor(row.unit, self.level)] += row.count
        return {self.get_writes()[0].name: dict(totals)}


def _get_cast_rows(step: Step, tally: Tally, section: str) -> list[TallyRow]:
    """The rows that count a vote cast in ``section``, valid or not."""
    rows = [row for row in tally.rows if row.section == section and row.kind in (VOTES, INVALID)]
    for kind in (VOTES, INVALID):
        if not any(row.kind == kind for row in rows):
            raise StepError(
                f"{step.name}: the tally has no count of kind {kind!r} for the "
                f"{section!r}, so the votes cast are not known"
            )
    return rows
