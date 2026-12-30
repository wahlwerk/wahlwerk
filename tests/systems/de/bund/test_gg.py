"""Art. 63 and 67 GG on invented votes of a chamber of 100.

No election of a Bundeskanzler has gone past the second ballot, so the counts here are
made up; the rule they test is not.
"""

from __future__ import annotations

from datetime import date

import pytest

from wahlwerk import StepError
from wahlwerk.law import Law
from wahlwerk.model import Chamber, Decision, Division, Mandate
from wahlwerk.rules import CHAMBER, DIVISION
from wahlwerk.systems.de import GG_1949_ART_63, GG_1949_ART_67

CHAMBER_100 = Chamber(tuple(Mandate(f"seat.{n}", "a", None) for n in range(100)))
FAILED = {"yes": 50, "no": 45, "abstain": 5}


def decide(law: Law, *ballots: dict[str, int]) -> Decision:
    division = Division(
        "de.bund.bundestag", date(2030, 1, 10), law.matter, "An election",
        ("yes", "no", "abstain"), ("yes",), ballots, True,
    )  # fmt: skip
    decision = law.run({CHAMBER: CHAMBER_100, DIVISION: division}).get_fact("decision")
    assert isinstance(decision, Decision)
    return decision


def test_half_of_the_members_do_not_elect_a_bundeskanzler() -> None:
    decision = decide(GG_1949_ART_63, FAILED)
    assert (decision.is_reached, decision.votes, decision.votes_needed) == (False, 50, 51)


def test_art_63_sets_no_number_of_further_ballots() -> None:
    decision = decide(GG_1949_ART_63, FAILED, FAILED, FAILED, {"yes": 51, "no": 49})
    assert (decision.is_reached, decision.number_ballot, decision.base) == (True, 4, "members")


def test_an_abstention_counts_like_a_no() -> None:
    assert not decide(GG_1949_ART_67, {"yes": 50, "no": 1, "abstain": 49}).is_reached
    assert decide(GG_1949_ART_67, {"yes": 51, "no": 49}).chosen == "yes"


def test_a_vote_of_no_confidence_is_one_ballot() -> None:
    with pytest.raises(StepError, match="ballot 2 is on record"):
        decide(GG_1949_ART_67, FAILED, {"yes": 51, "no": 49})
