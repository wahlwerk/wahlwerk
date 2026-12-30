"""Golden test: the 8th Landtag of Sachsen-Anhalt, from the election of 6 June 2021
through eight changes of its members and five of its caucuses to two votes of 2026.

On record: who followed whom and when, from the notices of the Landeswahlleiterin
(Drs. 8/245 neu, 8/246, 8/2978, 8/3083, 8/5382, 8/6546, 8/6593); who left a Fraktion or
came back, and how many members each had at the beginning and at the end, from the report
on the term (Drs. 8/7461, pp. 4 to 13); the vote on a change of
the Verfassung on 23 April 2026, 72 to 22 (Stenografischer Bericht 8/112, p. 24); and a
vote by name on 20 May 2026, 16 to 60 (8/113, pp. 178 to 180).
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import pytest

from wahlwerk.errors import InputError
from wahlwerk.io import Term, get_folder, read_bundle, read_division, read_term
from wahlwerk.model import Chamber, Decision, Departure, Succession
from wahlwerk.rules import CHAMBER, DIVISION, ELECTION, get_election_inputs
from wahlwerk.systems.de import LAWS
from wahlwerk.timeline import State, Timeline
from wahlwerk.trace import Trace

ARCHIVE = Path(__file__).parents[5] / "wahlwerk-data"
BODY, DAY = "de.st.landtag", date(2021, 6, 6)


@pytest.fixture(scope="module")
def term() -> Term:
    return read_term(ARCHIVE / "terms" / get_folder(BODY) / f"{DAY}")


@pytest.fixture(scope="module")
def timeline(term: Term) -> Timeline:
    law = LAWS.get_in_force(BODY, DAY, matter=ELECTION)
    bundle = read_bundle(ARCHIVE / "elections" / get_folder(BODY) / f"{DAY}")
    return LAWS.run_term(term, law.run(get_election_inputs(bundle)))


def run_vote(timeline: Timeline, folder: str) -> Trace:
    division = read_division(ARCHIVE / "divisions" / get_folder(BODY) / folder)
    law = LAWS.get_in_force(BODY, division.day, matter=division.matter)
    state = timeline.get_state(division.day)
    return law.run({CHAMBER: state.chamber, DIVISION: division}, origins={"chamber": state.trace})


def get_departures(timeline: Timeline) -> list[State]:
    states = timeline.states[1:]
    return [s for s in states if isinstance(s.trace.get_fact("event"), Departure)]


def test_the_law_names_the_person_who_followed_each_time(timeline: Timeline) -> None:
    path = ARCHIVE / "terms" / get_folder(BODY) / f"{DAY}" / "official" / "successions.csv"
    with path.open(encoding="utf-8", newline="") as file:
        official = {row["mandate"]: row for row in csv.DictReader(file)}
    assert len(official) == len(get_departures(timeline)) == 8
    first = timeline.states[0].chamber
    for state in get_departures(timeline):
        found = state.trace.get_fact("succession")
        assert isinstance(found, Succession)
        row = official[found.mandate]
        assert first.get_mandate(found.mandate).holder == row["left"]
        assert found.holder == row["followed"]


def test_two_who_declined_are_passed_over_once_and_then_off_the_list(timeline: Timeline) -> None:
    passed_over = []
    for state in get_departures(timeline):
        found = state.trace.get_fact("succession")
        assert isinstance(found, Succession)
        if found.mandate.startswith("list.linke."):
            passed_over.append((found.holder, dict(found.passed_over)))
    assert passed_over == [
        ("Kristin Heiß", {"Carola Kunde": "declined", "Frank Hoffmann": "declined"}),
        ("Marco Heide", {}),
    ]


@pytest.mark.parametrize(
    ("day", "seats"),
    [
        (date(2021, 7, 6), {"cdu": 40, "afd": 23, "linke": 12, "spd": 9, "fdp": 7, "gruene": 6}),
        # the last day of the term
        (
            date(2026, 10, 5),
            {"cdu": 40, "afd": 22, "linke": 11, "spd": 9, "fdp": 7, "gruene": 6, None: 2},
        ),
    ],
)
def test_the_caucuses_have_the_published_sizes(
    timeline: Timeline, day: date, seats: dict[str | None, int]
) -> None:
    assert timeline.get_state(day).chamber.get_seats_by_caucus() == seats


def test_the_term_ends_when_the_9th_landtag_meets(timeline: Timeline) -> None:
    assert timeline.day_end == date(2026, 10, 6)
    with pytest.raises(InputError, match="ended on 2026-10-06"):
        timeline.get_state(date(2026, 10, 6))


def test_the_size_a_caucus_needs_is_the_published_one(timeline: Timeline) -> None:
    # "wobei die Mindestfraktionsstärke fünf Abgeordnete betrug" (Drs. 8/7461, p. 4)
    assert timeline.facts["size_caucus"] == 5


def test_who_leaves_a_caucus_keeps_the_seat_and_can_come_back(timeline: Timeline) -> None:
    def get_caucus(day: date) -> str | None:
        chamber = timeline.get_state(day).chamber
        (seat,) = [m.id for m in chamber.mandates if m.holder == "Daniel Roi"]
        return chamber.get_caucus_of(seat)

    days = (date(2024, 12, 18), date(2024, 12, 19), date(2025, 5, 27), date(2025, 5, 28))
    assert [get_caucus(day) for day in days] == ["afd", None, None, "afd"]


@pytest.mark.parametrize(
    ("day", "vacant"),
    [
        (date(2021, 7, 6), 0),
        (date(2021, 10, 1), 2),
        (date(2021, 10, 6), 1),
        (date(2021, 10, 8), 0),
        (date(2023, 7, 20), 2),
        (date(2026, 1, 22), 1),
        (date(2026, 2, 18), 0),
    ],
)
def test_the_seats_that_were_empty_on_a_day(timeline: Timeline, day: date, vacant: int) -> None:
    chamber = timeline.get_state(day).chamber
    assert (chamber.size, len(chamber.vacant)) == (97, vacant)


def test_the_verfassung_is_changed_by_two_thirds_of_the_members(timeline: Timeline) -> None:
    decision = run_vote(timeline, "2026-04-23-parlamentsreform").get_fact("decision")
    assert isinstance(decision, Decision)
    # the President named the same number: 65 of 97
    assert (decision.is_reached, decision.votes, decision.votes_needed) == (True, 72, 65)
    assert decision.base == "members"


def test_the_motion_fails_by_name(timeline: Timeline) -> None:
    trace = run_vote(timeline, "2026-05-20-aenderungsantrag-gruene")
    decision = trace.get_fact("decision")
    assert isinstance(decision, Decision)
    assert (decision.is_reached, decision.votes, decision.votes_needed) == (False, 16, 39)
    # the vote leads back over every event to the election: six Fraktionen form, eight
    # members leave, eight successors join, and five times somebody leaves or comes back
    steps, origin = 0, trace.get_origin("chamber")
    while origin is not None and origin is not timeline.states[0].trace:
        steps, origin = steps + 1, origin.get_origin("chamber")
    assert (steps, origin) == (6 + 8 + 8 + 5, timeline.states[0].trace)


def test_the_successor_of_february_votes_in_may(timeline: Timeline) -> None:
    division = read_division(
        ARCHIVE / "divisions" / get_folder(BODY) / "2026-05-20-aenderungsantrag-gruene"
    )
    chamber = timeline.get_state(division.day).chamber
    assert isinstance(chamber, Chamber)
    votes = {chamber.get_mandate(m).holder: vote for m, vote in division.choices[0].items()}
    assert votes["Marco Heide"] == "yes"
    # who said yes sits for one of two parties, as elected
    parties = {chamber.get_mandate(m).party for m, v in division.choices[0].items() if v == "yes"}
    assert parties == {"linke", "gruene"}
