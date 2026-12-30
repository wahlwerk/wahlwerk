"""A quorum and a majority of two thirds, under Art. 51 and 78 Verf. LSA, on invented votes."""

from __future__ import annotations

from datetime import date
from fractions import Fraction
from pathlib import Path

import pytest

from wahlwerk import Law, Phase, StepError, Trace, run_protocol
from wahlwerk.errors import InputError
from wahlwerk.io import read_division, write_division
from wahlwerk.model import Chamber, Decision, Division, Mandate, Quorum
from wahlwerk.rules import CHAMBER, DIVISION, CheckQuorum, CountBallot, RepeatBallots
from wahlwerk.systems.de import LAWS, VERF_2020_ART_51, VERF_2020_ART_78


def chamber(size: int) -> Chamber:
    return Chamber(tuple(Mandate(f"seat.{n}", "a", None) for n in range(size)))


def motion(yes: int, no: int, abstain: int = 0, *, present: tuple[int, ...] = ()) -> Division:
    return Division(
        "de.st.landtag", date(2030, 3, 1), "motion", "A motion", ("yes", "no", "abstain"),
        ("yes",), ({"yes": yes, "no": no, "abstain": abstain},), False, present=present,
    )  # fmt: skip


def run(law: Law, record: Division, size: int = 83) -> Trace:
    return law.run({CHAMBER: chamber(size), DIVISION: record})


def decide(law: Law, record: Division, size: int = 83) -> Decision:
    decision = run(law, record, size).get_fact("decision")
    assert isinstance(decision, Decision)
    return decision


def test_the_laws_are_found_by_what_is_decided() -> None:
    day = date(2026, 12, 8)
    assert LAWS.get_in_force("de.st.landtag", day, matter="motion") is VERF_2020_ART_51
    found = LAWS.get_in_force("de.st.landtag", day, matter="amendment-of-constitution")
    assert found is VERF_2020_ART_78


def test_a_motion_needs_more_yes_than_no_and_abstentions_do_not_count() -> None:
    assert decide(VERF_2020_ART_51, motion(21, 20, 42)).is_reached
    tie = decide(VERF_2020_ART_51, motion(30, 30, 23))
    assert not tie.is_reached and tie.votes_needed == 31


def test_exactly_two_thirds_of_the_members_are_enough() -> None:
    assert decide(VERF_2020_ART_78, motion(66, 33), size=99).is_reached
    missed = decide(VERF_2020_ART_78, motion(65, 0), size=99)
    assert not missed.is_reached and missed.votes_needed == 66
    assert decide(VERF_2020_ART_78, motion(56, 27)).votes_needed == 56  # of 83 members


@pytest.mark.parametrize(
    ("record", "quorum"),
    [
        (motion(30, 12), Quorum(True, 42, None, "votes")),
        (motion(20, 10), Quorum(True, 42, None, "presumption")),
        (motion(20, 10, present=(42,)), Quorum(True, 42, 42, "count")),
        (motion(20, 10, present=(41,)), Quorum(False, 42, 41, "count")),
    ],
)
def test_the_quorum_says_what_it_rests_on(record: Division, quorum: Quorum) -> None:
    trace = run(VERF_2020_ART_51, record)
    assert trace.get_fact("quorum") == quorum
    (entry,) = [e for e in trace.entries if e.step == "CheckQuorum"]
    assert entry.provision == "Art. 51 (2)"


def test_without_a_quorum_nothing_is_decided() -> None:
    decision = decide(VERF_2020_ART_51, motion(20, 10, present=(41,)))
    assert (decision.is_quorum_met, decision.is_reached, decision.chosen) == (False, False, None)
    assert decision.votes >= decision.votes_needed  # the votes alone would have been enough


def test_a_law_that_presumes_no_quorum_asks_the_record() -> None:
    check = CheckQuorum(share=Fraction(1, 2), is_presumed=False)
    protocol = (Phase("ballot", (RepeatBallots(block=(CountBallot(), check), number_ballots=1),)),)
    with pytest.raises(StepError, match="the record does not say how many were"):
        run_protocol(protocol, {CHAMBER: chamber(83), DIVISION: motion(20, 10)})


def test_more_members_present_than_seats_are_refused() -> None:
    with pytest.raises(StepError, match="84 members present, the chamber has 83"):
        run(VERF_2020_ART_51, motion(20, 10, present=(84,)))


def test_more_votes_than_members_present_are_refused() -> None:
    with pytest.raises(InputError, match="30 votes from 29 members present"):
        motion(20, 10, present=(29,))
    with pytest.raises(InputError, match="2 ballots have the members present"):
        motion(20, 10, present=(50, 50))


def test_the_members_present_read_back_as_written(tmp_path: Path) -> None:
    record = motion(20, 10, present=(50,))
    write_division(record, tmp_path)
    assert read_division(tmp_path) == record
    path = tmp_path / "division.toml"
    path.write_text(path.read_text().replace("[50]", '["50"]'))
    with pytest.raises(InputError, match="'present' must be a list of whole numbers"):
        read_division(tmp_path)
