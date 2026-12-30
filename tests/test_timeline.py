"""Members leave and others follow, and a vote is held by the chamber of its day.

The chambers are small or, for the vote of 8 December 2026, the real one. Every
departure and every person here is invented.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from wahlwerk import Law, StepError, Trace
from wahlwerk.errors import InputError
from wahlwerk.io import get_folder, read_bundle, read_division
from wahlwerk.model import Chamber, Decision, Departure, Mandate, Reserve, ReserveList, Succession
from wahlwerk.rules import (
    BY_ELECTIONS_DUE,
    CHAMBER,
    DAY_FIRST_MET,
    DIVISION,
    DIVISION_END_OF_TERM,
    ELECTION,
    EVENT,
    RESERVES,
    SUCCESSION_MATTER,
    get_election_inputs,
)
from wahlwerk.systems.de import LAWS, LWG_2021_SEC_40, LWG_2025_SEC_40
from wahlwerk.timeline import Timeline

ARCHIVE = Path(__file__).parents[2] / "wahlwerk-data"
BODY = "de.st.landtag"
NOMINATION, ELECTION_DAY, FIRST = date(2026, 2, 1), date(2026, 9, 6), date(2026, 10, 6)
BEGAN = {DAY_FIRST_MET: FIRST, BY_ELECTIONS_DUE: frozenset[str]()}


def council() -> Chamber:
    seats = (
        Mandate("u1", "a", "u1", "ann"),
        Mandate("list.a.001", "a", None, "abe"),
        Mandate("u2", None, "u2", "ida"),
    )
    return Chamber(seats).with_caucuses_by_party()


def reserves(*persons: Reserve) -> dict[str, ReserveList]:
    return {"a": ReserveList(NOMINATION, ELECTION_DAY, persons)}


def leave(
    mandate: str, lists: dict[str, ReserveList], *, law: Law = LWG_2025_SEC_40,
    reason: str = "resignation",
) -> Trace:  # fmt: skip
    event = Departure(date(2026, 11, 2), mandate, reason)
    return law.run({CHAMBER: council(), EVENT: event, RESERVES: lists, **BEGAN})


def get_succession(trace: Trace) -> Succession:
    succession = trace.get_fact("succession")
    assert isinstance(succession, Succession)
    return succession


def get_chamber(trace: Trace) -> Chamber:
    chamber = trace.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    return chamber


# ----------------------------------------------------------------------
# One event
# ----------------------------------------------------------------------
@pytest.mark.parametrize("mandate", ["u1", "list.a.001"])
def test_the_next_person_of_the_list_takes_any_seat_of_the_party(mandate: str) -> None:
    trace = leave(mandate, reserves(Reserve("bea"), Reserve("ben")))
    assert get_chamber(trace).get_mandate(mandate).holder == "bea"
    assert trace.get_fact("reserves") == reserves(Reserve("ben"))
    assert [e.step for e in trace.entries] == [
        "VacateSeat",
        "FillFromReserve",
        "CallByElection",
    ]
    between = trace.get_state(0)["chamber"]
    assert isinstance(between, Chamber) and between.vacant == {mandate}  # the state in between


def test_who_cannot_follow_is_passed_over_with_the_reason() -> None:
    persons = (Reserve("bea", out_because="declined"), Reserve("abe"), Reserve("cem"))
    succession = get_succession(leave("u1", reserves(*persons)))
    assert succession.holder == "cem"
    assert succession.passed_over == {"bea": "declined", "abe": "already sits in the chamber"}


def test_the_two_versions_differ_in_when_leaving_the_party_counts() -> None:
    # left the party between the nomination and the election
    lists = reserves(Reserve("bea", left_party_on=date(2026, 5, 1)), Reserve("ben"))
    assert get_succession(leave("u1", lists, law=LWG_2021_SEC_40)).holder == "bea"
    assert get_succession(leave("u1", lists, law=LWG_2025_SEC_40)).holder == "ben"


def test_the_version_is_found_by_the_day() -> None:
    before, since = date(2025, 2, 20), date(2025, 2, 21)
    assert LAWS.get_in_force(BODY, before, matter=SUCCESSION_MATTER) is LWG_2021_SEC_40
    assert LAWS.get_in_force(BODY, since, matter=SUCCESSION_MATTER) is LWG_2025_SEC_40


def test_a_used_up_list_leaves_the_seat_vacant() -> None:
    chamber = get_chamber(leave("u1", reserves()))
    assert (chamber.size, chamber.number_seated, chamber.vacant) == (3, 2, frozenset({"u1"}))
    assert chamber.get_seats_by_caucus() == {"a": 1, None: 1}
    # a vacant seat gets no placeholder and joins no caucus
    again = chamber.with_placeholder_holders().with_caucuses_by_party()
    assert again.get_mandate("u1").holder is None and again.get_caucus_of("u1") is None


def test_a_seat_of_no_party_is_not_filled_from_a_list() -> None:
    trace = leave("u2", reserves(Reserve("bea")))
    assert trace.entries[1].skipped_because == "the seat belongs to no party, so no list fills it"
    assert get_chamber(trace).vacant == trace.get_fact("by_elections_due") == {"u2"}


def test_a_missing_list_is_not_taken_for_a_used_up_one() -> None:
    with pytest.raises(StepError, match="no list of 'a' is on record"):
        leave("u1", {})


def test_a_reason_the_rule_does_not_cover_is_refused() -> None:
    with pytest.raises(StepError, match="left because of 'party-ban'"):
        leave("u1", reserves(Reserve("bea")), reason="party-ban")


def test_a_mandate_nobody_has_cannot_be_left() -> None:
    with pytest.raises(InputError, match="no mandate 'u9'"):
        leave("u9", reserves())
    with pytest.raises(InputError, match="vacant already"):
        council().with_vacancy("u1").with_vacancy("u1")
    with pytest.raises(InputError, match="is not vacant"):
        council().with_successor("u1", "bea")
    with pytest.raises(InputError, match="a vacant mandate is one of the chamber"):
        Chamber(council().mandates, vacant=frozenset({"u1"}))


# ----------------------------------------------------------------------
# The timeline, on the Landtag elected on 6 September 2026
# ----------------------------------------------------------------------
@pytest.fixture(scope="module")
def election() -> Trace:
    folder = ARCHIVE / "elections" / get_folder(BODY) / "2026-09-06"
    assert folder.is_dir(), f"the archive is missing: {folder}"
    law = LAWS.get_in_force(BODY, ELECTION_DAY, matter=ELECTION)
    return law.run(get_election_inputs(read_bundle(folder)))


def run_departure(
    timeline: Timeline, day: date, mandate: str, lists: dict[str, ReserveList]
) -> Trace:
    law = LAWS.get_in_force(timeline.body, day, matter=SUCCESSION_MATTER)
    state = timeline.get_state(day)
    return law.run(
        {
            CHAMBER: state.chamber,
            EVENT: Departure(day, mandate, "resignation"),
            RESERVES: lists,
            **BEGAN,
        },
        origins={"chamber": state.trace},
    )


def run_vote(timeline: Timeline) -> Trace:
    division = read_division(
        ARCHIVE / "divisions" / get_folder(BODY) / "2026-12-08-ministerpraesident"
    )
    law = LAWS.get_in_force(BODY, division.day, matter=division.matter)
    state = timeline.get_state(division.day)
    return law.run(
        {CHAMBER: state.chamber, DIVISION: division, DIVISION_END_OF_TERM: ()},
        origins={"chamber": state.trace},
    )


def lists_of(party: str, *names: str) -> dict[str, ReserveList]:
    persons = tuple(Reserve(name) for name in names)
    return {party: ReserveList(NOMINATION, ELECTION_DAY, persons)}


def test_the_vote_is_held_by_the_chamber_of_its_day(election: Trace) -> None:
    timeline = Timeline(BODY, FIRST, election)
    timeline.add(run_departure(timeline, date(2026, 11, 2), "list.spd.001", lists_of("spd", "x")))
    vote = run_vote(timeline)
    chamber = get_chamber(vote)
    assert chamber.get_mandate("list.spd.001").holder == "x"
    decision = vote.get_fact("decision")
    assert isinstance(decision, Decision) and decision.chosen == "siegmund"
    # from the vote to the event to the election
    departure = vote.get_origin("chamber")
    assert departure is timeline.states[1].trace
    assert departure is not None and departure.get_origin("chamber") is election
    # the day before, the first member still held the seat
    assert timeline.get_state(date(2026, 11, 1)).chamber.get_mandate("list.spd.001").holder is None


def test_a_vacant_seat_cannot_vote_but_stays_in_the_base(election: Trace) -> None:
    timeline = Timeline(BODY, FIRST, election)
    timeline.add(run_departure(timeline, date(2026, 11, 2), "list.spd.001", lists_of("spd")))
    assert timeline.get_state(date(2026, 12, 8)).chamber.size == 83
    with pytest.raises(StepError, match="records 83 votes, the chamber has 82 members"):
        run_vote(timeline)


def test_a_timeline_only_goes_forward_and_from_its_last_state(election: Trace) -> None:
    timeline = Timeline(BODY, FIRST, election)
    first = lists_of("spd", "x", "y")
    early = run_departure(timeline, date(2026, 10, 20), "list.spd.002", first)
    timeline.add(run_departure(timeline, date(2026, 11, 2), "list.spd.001", first))
    with pytest.raises(InputError, match="lies before the last state"):
        timeline.add(early)
    # the successor of the first event is off the list, so the old list is refused
    with pytest.raises(InputError, match=r"other \['reserves'\] than the runs before left"):
        timeline.add(run_departure(timeline, date(2026, 11, 9), "list.spd.002", first))
    left = timeline.states[-1].trace.get_fact("reserves")
    assert isinstance(left, dict)
    state = timeline.add(run_departure(timeline, date(2026, 11, 9), "list.spd.002", left))
    assert state.chamber.get_mandate("list.spd.002").holder == "y"
    late = Departure(date(2026, 11, 20), "list.spd.003", "death")
    loose = LWG_2025_SEC_40.run(
        {CHAMBER: state.chamber, EVENT: late, RESERVES: lists_of("spd"), **BEGAN}
    )
    with pytest.raises(InputError, match="does not start from the chamber of 2026-11-09"):
        timeline.add(loose)
    with pytest.raises(InputError, match="begins on 2026-10-06"):
        timeline.get_state(date(2026, 10, 5))
    with pytest.raises(InputError, match="starts from an event"):
        timeline.add(election)
