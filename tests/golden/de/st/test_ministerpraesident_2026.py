"""Golden test: the election of the Ministerpräsident of Sachsen-Anhalt on 8 December
2026, decided under Art. 65 of the Verfassung by the Landtag that the election of
6 September 2026 formed.

On record: three candidates. First ballot 41, 26 and 10 votes with 6 abstentions, one
short of the 42 that 83 members ask for; second ballot 44, 25 and 9 with 5 abstentions.
The counts are from the Landtag's Stenografischer Bericht 9/5, pp. 8-9 and 13.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from wahlwerk import calc
from wahlwerk.io import get_folder, read_bundle, read_division
from wahlwerk.model import Chamber, Decision, Division
from wahlwerk.rules import (
    CHAMBER,
    DIVISION,
    DIVISION_END_OF_TERM,
    ELECTION,
    get_election_inputs,
)
from wahlwerk.systems.de import LAWS
from wahlwerk.trace import Trace

ARCHIVE = Path(__file__).parents[5] / "wahlwerk-data"
BODY = "de.st.landtag"


@pytest.fixture(scope="module")
def election() -> Trace:
    folder = ARCHIVE / "elections" / get_folder(BODY) / "2026-09-06"
    assert folder.is_dir(), f"the archive is missing: {folder}"
    law = LAWS.get_in_force(BODY, date(2026, 9, 6), matter=ELECTION)
    return law.run(get_election_inputs(read_bundle(folder)))


@pytest.fixture(scope="module")
def division() -> Division:
    return read_division(ARCHIVE / "divisions" / get_folder(BODY) / "2026-12-08-ministerpraesident")


@pytest.fixture(scope="module")
def vote(election: Trace, division: Division) -> Trace:
    law = LAWS.get_in_force(BODY, division.day, matter=division.matter)
    assert law.id == "de.st.verf.2020.art65"
    return law.run(
        {CHAMBER: election.get_fact("chamber"), DIVISION: division, DIVISION_END_OF_TERM: ()},
        origins={"chamber": election},
    )


def test_the_first_ballot_is_one_vote_short_and_the_second_decides(vote: Trace) -> None:
    (_, first), (_, second) = vote.get_history("decision")
    assert first == Decision(
        is_reached=False, chosen=None, votes=41, votes_needed=42, base="members", number_ballot=1
    )
    assert second == Decision(
        is_reached=True,
        chosen="siegmund",
        votes=44,
        votes_needed=42,
        base="members",
        number_ballot=2,
    )


def test_every_member_voted_in_both_ballots(division: Division, vote: Trace) -> None:
    chamber = vote.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    assert chamber.size == 83
    assert [sum(ballot.values()) for ballot in division.ballots] == [83, 83]


def test_votes_from_outside_the_own_party_follow_from_the_chamber(
    division: Division, vote: Trace
) -> None:
    """The party of the winner has 39 seats in the chamber the election formed, so at
    least 2 votes in the first and 5 in the second ballot came from other members."""
    chamber = vote.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    seats_own = chamber.get_seats_by_party()[division.parties["siegmund"]]
    assert seats_own == 39
    outside = [calc.compute_votes_from_outside(b["siegmund"], seats_own) for b in division.ballots]
    assert outside == [2, 5]


def test_the_caucuses_by_party_have_the_published_strengths(vote: Trace) -> None:
    chamber = vote.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    seated = chamber.with_placeholder_holders().with_caucuses_by_party()
    assert seated.get_seats_by_caucus() == {
        "afd": 39, "cdu": 15, "linke": 8, "spd": 8, "gruene": 8, "bsw": 5,
    }  # fmt: skip
    assert sorted(m.holder or "" for m in seated.mandates)[:2] == ["afd01", "afd02"]


def test_the_decision_leads_back_to_the_election(election: Trace, vote: Trace) -> None:
    assert vote.get_origin("chamber") is election
    assert [e.round for e in vote.entries if e.writes] == [0, 0, 0, 1, 1, 1]
