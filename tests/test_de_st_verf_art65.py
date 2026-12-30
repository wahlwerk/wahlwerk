"""Art. 65 (2) Verf. LSA beyond the second ballot, on invented votes of a chamber of 83.

No such vote is on record, so the counts here are made up; the rule they test is not.
"""

from __future__ import annotations

from datetime import date

import pytest

from wahlwerk import StepError, Trace
from wahlwerk.model import Chamber, Decision, Division, Mandate
from wahlwerk.rules import CHAMBER, DIVISION, DIVISION_END_OF_TERM
from wahlwerk.systems.de import VERF_2020_ART_65

BODY = "de.st.landtag"
CHAMBER_83 = Chamber(tuple(Mandate(f"seat.{n}", "a", None) for n in range(83)))
FAILED = {"x": 41, "y": 36, "abstain": 6}


def election(
    *ballots: dict[str, int], options: tuple[str, ...] = ("x", "y", "abstain")
) -> Division:
    return Division(
        BODY, date(2030, 1, 10), "election-of-head-of-government", "An election",
        options, ("x", "y"), ballots, True,
    )  # fmt: skip


def end_of_term(yes: int, no: int, *, body: str = BODY) -> tuple[Division, ...]:
    return (
        Division(
            body, date(2030, 1, 20), "end-of-term", "Ending the term early",
            ("yes", "no", "abstain"), ("yes",), ({"yes": yes, "no": no},), False,
        ),
    )  # fmt: skip


def run(division: Division, held: tuple[Division, ...] = ()) -> Trace:
    return VERF_2020_ART_65.run(
        {CHAMBER: CHAMBER_83, DIVISION: division, DIVISION_END_OF_TERM: held}
    )


def test_the_third_ballot_is_decided_by_the_votes_cast_without_abstentions() -> None:
    # 35 of 65 votes cast is a majority, 35 of 83 members or of 83 papers is not
    trace = run(election(FAILED, FAILED, {"x": 35, "y": 30, "abstain": 18}), end_of_term(20, 60))
    assert trace.get_fact("decision") == Decision(
        is_reached=True, chosen="x", votes=35, votes_needed=33,
        base="votes_without_abstentions", number_ballot=3, is_quorum_met=True,
    )  # fmt: skip
    assert trace.entries[-1].provision == "Art. 65 (2) S. 5; Art. 51 (1) S. 2, (1a)"


def test_most_votes_alone_do_not_decide_the_third_ballot() -> None:
    options = ("x", "y", "no", "abstain")
    third = {"x": 38, "y": 10, "no": 30, "abstain": 5}
    trace = run(election(FAILED, FAILED, third, options=options), end_of_term(20, 60))
    decision = trace.get_fact("decision")
    assert isinstance(decision, Decision)
    assert (decision.is_reached, decision.votes, decision.votes_needed) == (False, 38, 40)


def test_the_term_ends_by_the_majority_of_the_members() -> None:
    ended = run(election(FAILED, FAILED), end_of_term(42, 41)).get_fact("decision_end_of_term")
    assert isinstance(ended, Decision) and ended.is_reached
    kept = run(election(FAILED, FAILED), end_of_term(41, 0)).get_fact("decision_end_of_term")
    assert isinstance(kept, Decision) and not kept.is_reached and kept.votes_needed == 42


def test_a_vote_that_is_still_open_says_so() -> None:
    trace = run(election(FAILED, FAILED))
    assert trace.entries[-2].skipped_because == "no vote on ending the term is on record"
    assert "decision_end_of_term" not in trace.get_fact_names()


def test_a_third_ballot_needs_the_vote_on_ending_the_term() -> None:
    with pytest.raises(StepError, match="ballot 3 is on record without the vote on ending"):
        run(election(FAILED, FAILED, {"x": 40, "y": 30}))


def test_no_ballot_follows_when_the_term_was_ended() -> None:
    with pytest.raises(StepError, match="the term was ended with 50 votes, but ballot 3"):
        run(election(FAILED, FAILED, {"x": 40, "y": 30}), end_of_term(50, 33))


@pytest.mark.parametrize("ballots", [(FAILED,), (FAILED, {"x": 42, "y": 41})])
def test_the_term_is_not_voted_on_before_two_ballots_failed(
    ballots: tuple[dict[str, int], ...],
) -> None:
    with pytest.raises(StepError, match="held only after 2 ballots without a result"):
        run(election(*ballots), end_of_term(20, 60))


def test_the_vote_on_the_term_is_of_the_same_body() -> None:
    with pytest.raises(StepError, match="is of 'de.mv.landtag'"):
        run(election(FAILED, FAILED), end_of_term(20, 60, body="de.mv.landtag"))


def test_a_fourth_ballot_is_covered_by_no_rule() -> None:
    ballots = (FAILED, FAILED, {"x": 30, "y": 30}, {"x": 40, "y": 30})
    with pytest.raises(StepError, match="ballot 4 is on record, and this rule covers 1 ballots"):
        run(election(*ballots), end_of_term(20, 60))


def test_a_record_that_leaves_abstentions_open_is_refused() -> None:
    ballots = ({"x": 41, "y": 36}, {"x": 41, "y": 36}, {"x": 40, "y": 30})
    with pytest.raises(StepError, match="must list 'abstain'"):
        run(election(*ballots, options=("x", "y")), end_of_term(20, 60))
