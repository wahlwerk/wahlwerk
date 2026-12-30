"""Golden test: the 8th Landtag of Sachsen-Anhalt, from the election of 6 June 2021
through eight changes of its members to two votes of 2026.

On record: who followed whom and when, from the notices of the Landeswahlleiterin
(Drs. 8/245 neu, 8/246, 8/2978, 8/3083, 8/5382, 8/6546, 8/6593); the vote on a change of
the Verfassung on 23 April 2026, 72 to 22 (Stenografischer Bericht 8/112, p. 24); and a
vote by name on 20 May 2026, 16 to 60 (8/113, pp. 178 to 180).
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import pytest

from wahlwerk.io import Term, read_bundle, read_division, read_term
from wahlwerk.model import Chamber, Decision, Succession
from wahlwerk.rules import CHAMBER, DIVISION, ELECTION, get_election_inputs
from wahlwerk.systems.de import LAWS
from wahlwerk.timeline import Timeline
from wahlwerk.trace import Trace

ARCHIVE = Path(__file__).parents[3] / "wahlwerk-data"
BODY, DAY = "de.st.landtag", date(2021, 6, 6)


@pytest.fixture(scope="module")
def term() -> Term:
    return read_term(ARCHIVE / "terms" / BODY / f"{DAY}")


@pytest.fixture(scope="module")
def timeline(term: Term) -> Timeline:
    law = LAWS.get_in_force(BODY, DAY, matter=ELECTION)
    bundle = read_bundle(ARCHIVE / "elections" / BODY / f"{DAY}")
    return LAWS.run_term(term, law.run(get_election_inputs(bundle)))


def run_vote(timeline: Timeline, folder: str) -> Trace:
    division = read_division(ARCHIVE / "divisions" / BODY / folder)
    law = LAWS.get_in_force(BODY, division.day, matter=division.matter)
    state = timeline.get_state(division.day)
    return law.run({CHAMBER: state.chamber, DIVISION: division}, origins={"chamber": state.trace})


def test_the_law_names_the_person_who_followed_each_time(timeline: Timeline) -> None:
    path = ARCHIVE / "terms" / BODY / f"{DAY}" / "official" / "successions.csv"
    with path.open(encoding="utf-8", newline="") as file:
        official = {row["mandate"]: row for row in csv.DictReader(file)}
    assert len(official) == len(timeline.states) - 1 == 8
    first = timeline.states[0].chamber
    for state in timeline.states[1:]:
        found = state.trace.get_fact("succession")
        assert isinstance(found, Succession)
        row = official[found.mandate]
        assert first.get_mandate(found.mandate).holder == row["left"]
        assert found.holder == row["followed"]


def test_two_who_declined_are_passed_over_once_and_then_off_the_list(timeline: Timeline) -> None:
    passed_over = []
    for state in timeline.states[1:]:
        found = state.trace.get_fact("succession")
        assert isinstance(found, Succession)
        if found.mandate.startswith("list.linke."):
            passed_over.append((found.holder, dict(found.passed_over)))
    assert passed_over == [
        ("Kristin Heiß", {"Carola Kunde": "declined", "Frank Hoffmann": "declined"}),
        ("Marco Heide", {}),
    ]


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
    # the vote leads back over all eight changes to the election
    steps, origin = 0, trace.get_origin("chamber")
    while origin is not None and origin is not timeline.states[0].trace:
        steps, origin = steps + 1, origin.get_origin("chamber")
    assert (steps, origin) == (8, timeline.states[0].trace)


def test_the_successor_of_february_votes_in_may(timeline: Timeline) -> None:
    division = read_division(ARCHIVE / "divisions" / BODY / "2026-05-20-aenderungsantrag-gruene")
    chamber = timeline.get_state(division.day).chamber
    assert isinstance(chamber, Chamber)
    votes = {chamber.get_mandate(m).holder: vote for m, vote in division.choices[0].items()}
    assert votes["Marco Heide"] == "yes"
    # who said yes sits for one of two parties, as elected
    parties = {chamber.get_mandate(m).party for m, v in division.choices[0].items() if v == "yes"}
    assert parties == {"linke", "gruene"}
