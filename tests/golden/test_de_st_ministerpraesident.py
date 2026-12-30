"""Golden test: the election of the Ministerpräsident of Sachsen-Anhalt on 16 September
2021, decided under Art. 65 of the Verfassung by the Landtag that the election of
6 June 2021 formed.

Published by the Landtag: 48 votes for and 49 against in the first ballot, which missed
the majority of the 97 members; 53 for, 43 against and one abstention in the second.
The run starts from the chamber of the election run, so the decision leads back to the
tally.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from wahlwerk.io import get_folder, read_bundle, read_division
from wahlwerk.model import Chamber, Decision
from wahlwerk.rules import (
    CHAMBER,
    DIVISION,
    DIVISION_END_OF_TERM,
    ELECTION,
    get_election_inputs,
)
from wahlwerk.systems.de import LAWS
from wahlwerk.trace import Trace

ARCHIVE = Path(__file__).parents[3] / "wahlwerk-data"
BODY = "de.st.landtag"


@pytest.fixture(scope="module")
def election() -> Trace:
    folder = ARCHIVE / "elections" / get_folder(BODY) / "2021-06-06"
    assert folder.is_dir(), f"the archive is missing: {folder}"
    law = LAWS.get_in_force(BODY, date(2021, 6, 6), matter=ELECTION)
    return law.run(get_election_inputs(read_bundle(folder)))


@pytest.fixture(scope="module")
def vote(election: Trace) -> Trace:
    division = read_division(
        ARCHIVE / "divisions" / get_folder(BODY) / "2021-09-16-ministerpraesident"
    )
    law = LAWS.get_in_force(BODY, division.day, matter=division.matter)
    assert law.id == "de.st.verf.2020.art65"
    return law.run(
        {CHAMBER: election.get_fact("chamber"), DIVISION: division, DIVISION_END_OF_TERM: ()},
        origins={"chamber": election},
    )


def test_the_first_ballot_misses_the_majority_of_the_members_by_one(vote: Trace) -> None:
    (_, first), (_, second) = vote.get_history("decision")
    assert first == Decision(
        is_reached=False, chosen=None, votes=48, votes_needed=49, base="members", number_ballot=1
    )
    assert second == Decision(
        is_reached=True, chosen="yes", votes=53, votes_needed=49, base="members", number_ballot=2
    )


def test_the_majority_is_taken_of_the_chamber_the_election_formed(
    election: Trace, vote: Trace
) -> None:
    chamber = vote.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    assert chamber.size == 97
    assert vote.get_origin("chamber") is election
    assert election.get_fact("tally") is not None  # the decision leads back to the counts


def test_every_ballot_is_in_the_trace_with_its_provision(vote: Trace) -> None:
    assert [(e.step, e.round) for e in vote.entries] == [
        ("RepeatBallots", 0), ("CountBallot", 0), ("DecideByMajority", 0),
        ("RepeatBallots", 1), ("CountBallot", 1), ("DecideByMajority", 1),
        ("DecideEndOfTerm", None), ("RepeatBallots", 0),
    ]  # fmt: skip
    assert all(e.provision and e.provision.startswith("Art. 65") for e in vote.entries)
    assert {e.phase for e in vote.entries} == {"ballot"}
    # the second ballot decided, so the rest of Art. 65 (2) did not apply, and says so
    assert [e.skipped_because for e in vote.entries[-2:]] == [
        "ballot 2 decided",
        "no round was due",
    ]
