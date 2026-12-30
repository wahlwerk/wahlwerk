"""A vote in a chamber: the record is checked, and a majority is never guessed."""

from __future__ import annotations

from datetime import date
from fractions import Fraction
from pathlib import Path

import pytest

from wahlwerk import Phase, StepError, run_protocol
from wahlwerk.errors import InputError
from wahlwerk.io import read_division, write_division
from wahlwerk.model import Chamber, Decision, Division, Mandate
from wahlwerk.rules import (
    CHAMBER,
    DIVISION,
    CountBallot,
    DecideByMajority,
    RepeatBallots,
    compute_decision,
)


def chamber(seats: int) -> Chamber:
    return Chamber(tuple(Mandate(f"seat.{n}", "a", None) for n in range(seats)))


def division(*ballots: dict[str, int], candidates: tuple[str, ...] = ("yes",)) -> Division:
    options = tuple(dict.fromkeys((*candidates, "no", "abstain")))
    return Division(
        "example.council",
        date(2026, 5, 4),
        "motion",
        "A motion",
        options,
        candidates,
        ballots,
        False,
    )


def decide(record: Division, seats: int, of: str, number_ballots: int | None = 2) -> Decision:
    rule = RepeatBallots(
        block=(CountBallot(), DecideByMajority(of=of, share=Fraction(1, 2))),
        number_ballots=number_ballots,
    )
    trace = run_protocol((Phase("ballot", (rule,)),), {CHAMBER: chamber(seats), DIVISION: record})
    decision = trace.get_fact("decision")
    assert isinstance(decision, Decision)
    return decision


def test_half_of_the_members_is_not_a_majority() -> None:
    assert not decide(division({"yes": 5, "no": 5}), 10, "members").is_reached
    assert decide(division({"yes": 6, "no": 4}), 10, "members").chosen == "yes"


def test_the_base_changes_the_outcome() -> None:
    record = division({"yes": 4, "no": 3})  # three of ten members did not vote
    assert not decide(record, 10, "members").is_reached
    assert decide(record, 10, "votes_cast").votes_needed == 4


def test_two_persons_can_stand() -> None:
    record = division({"x": 6, "y": 3, "abstain": 1}, candidates=("x", "y"))
    assert decide(record, 10, "members").chosen == "x"


def test_more_votes_than_members_are_refused() -> None:
    with pytest.raises(StepError, match="the chamber has 10 members"):
        decide(division({"yes": 8, "no": 3}), 10, "members")


def test_a_ballot_the_rule_does_not_cover_is_refused() -> None:
    three = division({"yes": 1, "no": 9}, {"yes": 2, "no": 8}, {"yes": 3, "no": 7})
    with pytest.raises(StepError, match="this rule covers 2 ballots"):
        decide(three, 10, "members")


def test_a_ballot_after_the_decision_is_refused() -> None:
    with pytest.raises(StepError, match="ballot 1 decided"):
        decide(division({"yes": 9, "no": 1}, {"yes": 9, "no": 1}), 10, "members")


def test_a_division_reads_back_as_written(tmp_path: Path) -> None:
    record = division({"yes": 4, "no": 5}, {"yes": 6, "no": 3, "abstain": 1})
    write_division(record, tmp_path, source={"publisher": "Example council"})
    assert read_division(tmp_path) == record


def test_a_gap_in_the_ballots_is_refused(tmp_path: Path) -> None:
    write_division(division({"yes": 4, "no": 5}, {"yes": 6, "no": 3}), tmp_path)
    path = tmp_path / "ballots.csv"
    path.write_text(path.read_text().replace("2,yes", "3,yes").replace("2,no", "3,no"))
    with pytest.raises(InputError, match="numbered 1, 2, 3"):
        read_division(tmp_path)


def test_a_vote_for_an_unknown_option_is_refused() -> None:
    with pytest.raises(InputError, match="votes for 'maybe'"):
        division({"yes": 4, "maybe": 1})


# ----------------------------------------------------------------------
# One ballot on votes given by hand
# ----------------------------------------------------------------------
TEN = Chamber(tuple(Mandate(f"s{number}", "a", None) for number in range(10)))


def test_a_vote_by_hand_is_decided_by_the_majority_asked_for() -> None:
    votes = {"yes": 5, "no": 3, "abstain": 2}
    reached = {
        of: (decision.is_reached, decision.votes_needed)
        for of in ("members", "votes_cast", "votes_without_abstentions")
        for decision in [compute_decision(TEN, votes, of=of)]
    }
    assert reached == {
        "members": (False, 6), "votes_cast": (False, 6), "votes_without_abstentions": (True, 5),
    }  # fmt: skip
    persons = compute_decision(TEN, {"x": 6, "y": 4}, of="members", candidates=("x", "y"))
    assert persons.chosen == "x"


def test_a_vote_by_hand_that_cannot_be_right_is_refused() -> None:
    with pytest.raises(StepError, match="records 11 votes, the chamber has 10 members"):
        compute_decision(TEN, {"yes": 6, "no": 5}, of="members")
    with pytest.raises(StepError, match="must list 'abstain'"):
        compute_decision(TEN, {"yes": 6, "no": 4}, of="votes_without_abstentions")
    with pytest.raises(InputError):
        compute_decision(TEN, {"aye": 6, "no": 4}, of="members")


def test_a_rule_without_a_number_covers_every_ballot_on_record() -> None:
    failed = {"yes": 5, "no": 5}
    record = division(failed, failed, failed, {"yes": 6, "no": 4})
    decision = decide(record, 10, "members", number_ballots=None)
    assert (decision.is_reached, decision.number_ballot) == (True, 4)
    with pytest.raises(StepError, match="ballot 3 is on record"):
        decide(record, 10, "members", number_ballots=2)
