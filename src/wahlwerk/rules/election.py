"""The general steps of an election: from the tally to the chamber.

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
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import ClassVar, cast

from wahlwerk import calc
from wahlwerk.engine import Loop, Rounds, Step
from wahlwerk.errors import StepError, UnresolvedTieError
from wahlwerk.facts import Fact
from wahlwerk.io import Bundle
from wahlwerk.model import VOTES, Chamber, Counts, Hierarchy, Lot, Mandate, Tally, UnitResult
from wahlwerk.rules.shared import CHAMBER, MANDATES_UNIT, SIZE_CAUCUS, get_counts_fact

__all__ = [
    "ApplyThreshold",
    "ApportionSeats",
    "DeductUnitSeats",
    "ELECTION",
    "ELECTION_INPUTS",
    "ENTITLEMENT",
    "ElectOnePerUnit",
    "FormChamber",
    "HIERARCHIES",
    "LOTS",
    "LOT_ENTITLEMENT",
    "OPTIONS",
    "OVERHANG",
    "RaiseByOverhang",
    "RaiseChamberSize",
    "RaiseUntilBalanced",
    "SEATS_LIST",
    "SEATS_TO_APPORTION",
    "SIZE_CHAMBER",
    "SIZE_MINIMUM",
    "SetCaucusSizeFromAllVotes",
    "SetChamberSize",
    "SetSeatsToApportion",
    "SumVotes",
    "TALLY",
    "get_election_inputs",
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
