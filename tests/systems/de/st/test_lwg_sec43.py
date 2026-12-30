"""A seat with no list behind it is filled by a vote in its unit.

The rule is Sec. 43 LWG of Sachsen-Anhalt. No by-election is on record, so the council,
its members and every vote here are invented.
"""

from __future__ import annotations

from datetime import date

import pytest

from wahlwerk import StepError, Trace, UnresolvedTieError
from wahlwerk.errors import InputError
from wahlwerk.io import Term
from wahlwerk.model import ByElection, Chamber, Departure, Hierarchy, Lot, Mandate, Tally, TallyRow
from wahlwerk.rules import (
    BY_ELECTION,
    BY_ELECTION_MATTER,
    HIERARCHIES,
    LOTS,
    OPTIONS,
    TALLY,
)
from wahlwerk.rules.membership import _add_months
from wahlwerk.systems.de import LAWS
from wahlwerk.timeline import Timeline

BODY, MET = "de.st.landtag", date(2024, 7, 1)
LEFT, VOTED = date(2025, 3, 3), date(2025, 6, 2)
TREE = Hierarchy(
    "electoral",
    {
        "land": ("land", None),
        "u1": ("wahlkreis", "land"),
        "u2": ("wahlkreis", "land"),
        "p1": ("polling-district", "u1"),
        "p2": ("polling-district", "u2"),
        "p3": ("polling-district", "u2"),
    },
)


def leave(day: date = LEFT, mandate: str = "u2") -> Timeline:
    """A council of three; one member leaves. ``u2`` was won by a member of no party."""
    seats = (
        Mandate("u1", "a", "u1", "ann"),
        Mandate("u2", None, "u2", "ida"),
        Mandate("list.a.001", "a", None, "abe"),
    )
    term = Term(BODY, date(2024, 6, 2), MET, {}, (Departure(day, mandate, "death"),), {})
    return LAWS.run_term(term, Trace({"chamber": Chamber(seats), "tally": "of the election"}))


def vote(
    timeline: Timeline, votes: dict[str, dict[str, int]], *, lots: tuple[Lot, ...] = ()
) -> Trace:
    """The by-election for ``u2`` with these votes per polling district and option."""
    rows = [
        TallyRow(unit, "votes", "erststimme", None, option, count)
        for unit, row in votes.items()
        for option, count in row.items()
    ]
    law = LAWS.get_in_force(BODY, VOTED, matter=BY_ELECTION_MATTER)
    brought = {
        BY_ELECTION: ByElection(VOTED, "u2", "eva"),
        TALLY: Tally(rows),
        OPTIONS: {"party-b": "b", "someone": None},
        HIERARCHIES: {"electoral": TREE},
        LOTS: lots,
    }
    known = timeline.facts
    taken = {fact: known[fact.name] for fact in law.inputs if fact not in brought}
    return law.run({**brought, **taken}, origins={"chamber": timeline.states[-1].trace})


def test_the_unit_votes_again_and_the_winner_takes_the_seat() -> None:
    timeline = leave()
    assert timeline.facts["by_elections_due"] == {"u2"}
    timeline.add(vote(timeline, {"p2": {"party-b": 5, "someone": 9}, "p3": {"party-b": 7}}))
    # vacant until the day the winner holds it
    assert timeline.get_state(date(2025, 6, 1)).chamber.vacant == {"u2"}
    chamber = timeline.get_state(VOTED).chamber
    assert chamber.get_mandate("u2") == Mandate("u2", "b", "u2", "eva")
    # no other seat changed, nothing is due any more, and the election stays on record
    assert chamber.get_seats_by_party() == {"a": 2, "b": 1}
    assert timeline.facts["by_elections_due"] == frozenset()
    assert timeline.facts["tally"] == "of the election"
    # the seat leads back to the by-election, the departure and the election
    departure = timeline.states[-1].trace.get_origin("chamber")
    assert departure is timeline.states[1].trace


@pytest.mark.parametrize(
    ("day", "is_due"),
    [
        (date(2027, 10, 31), True),
        # 40 months from 1 July 2024 end with 31 October 2027, the last day with the seat
        (date(2027, 11, 1), True),
        (date(2027, 11, 2), False),
    ],
)
def test_the_seat_stays_vacant_in_the_last_third_of_the_term(day: date, is_due: bool) -> None:
    timeline = leave(day)
    assert timeline.states[-1].chamber.vacant == {"u2"}
    assert timeline.facts["by_elections_due"] == ({"u2"} if is_due else frozenset())
    reason = timeline.states[-1].trace.entries[-1].skipped_because
    assert reason is None if is_due else "after the first 40 months" in str(reason)


def test_months_are_counted_to_the_end_of_a_shorter_month() -> None:
    assert _add_months(date(2021, 10, 31), 40) == date(2025, 2, 28)
    assert _add_months(date(2021, 8, 31), 40) == date(2024, 12, 31)


def test_a_tie_is_decided_by_a_recorded_lot() -> None:
    timeline, tied = leave(), {"p2": {"party-b": 5, "someone": 5}}
    with pytest.raises(UnresolvedTieError, match="are tied"):
        vote(timeline, tied)
    lot = Lot(
        section="erststimme",
        unit="u2",
        tied=frozenset({"party-b", "someone"}),
        winners=frozenset({"someone"}),
    )
    seat = timeline.add(vote(timeline, tied, lots=(lot,))).chamber.get_mandate("u2")
    assert (seat.party, seat.holder) == (None, "eva")


def test_a_vote_that_is_not_due_or_from_another_unit_is_refused() -> None:
    timeline = leave()
    with pytest.raises(StepError, match=r"filled by a vote in 'u2', the votes are from \['u1'\]"):
        vote(timeline, {"p1": {"party-b": 5}})
    with pytest.raises(StepError, match="no by-election is due for 'u2'"):
        vote(leave(date(2028, 1, 3)), {"p2": {"party-b": 5}})
    with pytest.raises(InputError, match="'u1' is not vacant"):
        timeline.states[-1].chamber.with_elected("u1", "b", None)
