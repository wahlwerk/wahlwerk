"""The general steps between two elections: who sits in the chamber and with whom.

The phases these steps stand in:

``succession``
    A member leaves, the seat becomes vacant, and the next person of the list takes it,
    or the unit votes again.
``caucus``
    Members form a caucus, join one or leave it.
``term``
    The term of the chamber ends.

Each of them starts from an event. The event is the fact ``event`` in every law, and its
type says which kind it is.
"""

from __future__ import annotations

from calendar import monthrange
from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import date
from typing import ClassVar, cast

from wahlwerk.engine import Skipped, Step
from wahlwerk.errors import StepError
from wahlwerk.facts import Fact
from wahlwerk.model import (
    ByElection,
    CaucusChange,
    Chamber,
    Counts,
    Departure,
    NextChamberMeets,
    ReserveList,
    Succession,
    UnitResult,
)
from wahlwerk.rules.shared import CHAMBER, MANDATES_UNIT, SIZE_CAUCUS, get_counts_fact

__all__ = [
    "BY_ELECTION",
    "BY_ELECTIONS_DUE",
    "BY_ELECTION_MATTER",
    "CAUCUS_MATTER",
    "CHANGE_OF_CAUCUS",
    "CallByElection",
    "DAY_END",
    "DAY_FIRST_MET",
    "EVENT",
    "EndTerm",
    "FillByElection",
    "FillFromReserve",
    "MoveToCaucus",
    "NEXT_CHAMBER_MEETS",
    "RESERVES",
    "SUCCESSION",
    "SUCCESSION_MATTER",
    "TERM_MATTER",
    "VacateSeat",
]

# The matters the laws for these events are found by.
SUCCESSION_MATTER = "succession"
BY_ELECTION_MATTER = "by-election"
CAUCUS_MATTER = "caucus"
TERM_MATTER = "term"

EVENT = Fact("event", Departure, "What changes the chamber on a day: a member leaves.")
BY_ELECTION = Fact(
    "event", ByElection, "What changes the chamber on a day: a unit elected its member again."
)
CHANGE_OF_CAUCUS = Fact(
    "event", CaucusChange, "What changes the chamber on a day: members join or leave a caucus."
)
NEXT_CHAMBER_MEETS = Fact(
    "event", NextChamberMeets, "What ends the term: the chamber elected next meets."
)

RESERVES = Fact("reserves", dict, "Per party, the persons of its list who can still follow.")
SUCCESSION = Fact("succession", Succession, "Who took the vacant seat, and who was passed over.")
BY_ELECTIONS_DUE = Fact(
    "by_elections_due", frozenset, "The vacant mandates that a by-election has to fill."
)
DAY_FIRST_MET = Fact("day_first_met", date, "The day the chamber first met, which began the term.")
DAY_END = Fact("day_end", date, "The first day the chamber is no longer in office.")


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
