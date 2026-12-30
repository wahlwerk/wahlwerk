"""Members, caucuses and named votes, on a chamber small enough to check by hand."""

from __future__ import annotations

from datetime import date
from fractions import Fraction
from pathlib import Path

import pytest

from wahlwerk import Phase, StepError, run_protocol
from wahlwerk.errors import InputError
from wahlwerk.io import read_division, write_division
from wahlwerk.model import Caucus, Chamber, Division, Mandate
from wahlwerk.rules import (
    CHAMBER,
    DIVISION,
    CountBallot,
    CountBallotByCaucus,
    DecideByMajority,
    RepeatBallots,
)


def council() -> Chamber:
    """Five seats: three of party a, one of party b, one independent."""
    seats = [Mandate(f"u{n}", "a", f"u{n}") for n in (1, 2, 3)]
    seats += [Mandate("list.b.001", "b", None), Mandate("u4", None, "u4")]
    return Chamber(tuple(seats)).with_placeholder_holders().with_caucuses_by_party()


def named(**choice: str) -> Division:
    counts: dict[str, int] = {}
    for option in choice.values():
        counts[option] = counts.get(option, 0) + 1
    return Division(
        "example.council", date(2026, 5, 4), "motion", "A motion", ("yes", "no", "abstain"),
        ("yes",), (counts,), False, choices=({k.replace("_", "."): v for k, v in choice.items()},),
    )  # fmt: skip


RULE = RepeatBallots(
    block=(
        CountBallot(),
        CountBallotByCaucus(),
        DecideByMajority(of="members", share=Fraction(1, 2)),
    ),
    number_ballots=1,
)


def test_placeholders_name_every_seat_once() -> None:
    holders = [mandate.holder for mandate in council().mandates]
    assert holders == ["a01", "a02", "a03", "b01", "independent01"]


def test_caucuses_by_party_leave_the_independent_seat_outside() -> None:
    chamber = council()
    assert chamber.get_seats_by_caucus() == {"a": 3, "b": 1, None: 1}
    assert chamber.get_caucus_of("u2") == "a"
    assert chamber.get_caucus_of("u4") is None


def test_a_mandate_is_in_one_caucus_only() -> None:
    seats = council().mandates
    with pytest.raises(InputError, match="already in another caucus"):
        Chamber(seats, caucuses=(Caucus("x", frozenset({"u1"})), Caucus("y", frozenset({"u1"}))))
    with pytest.raises(InputError, match="not in the\n?.*chamber|not in the chamber"):
        Chamber(seats, caucuses=(Caucus("x", frozenset({"u9"})),))


def test_a_named_vote_is_split_by_caucus() -> None:
    record = named(u1="yes", u2="yes", u3="no", list_b_001="yes", u4="abstain")
    trace = run_protocol((Phase("ballot", (RULE,)),), {CHAMBER: council(), DIVISION: record})
    assert trace.get_fact("votes_by_caucus") == {
        "a": {"yes": 2, "no": 1},
        "b": {"yes": 1},
        "none": {"abstain": 1},
    }
    assert trace.get_fact("decision").chosen == "yes"  # type: ignore[attr-defined]


def test_a_vote_of_a_stranger_is_refused() -> None:
    record = named(u1="yes", u7="yes")
    with pytest.raises(StepError, match="not mandates of the chamber"):
        run_protocol((Phase("ballot", (RULE,)),), {CHAMBER: council(), DIVISION: record})


def test_choices_and_counts_must_agree() -> None:
    with pytest.raises(InputError, match="the choices add up to"):
        Division(
            "example.council", date(2026, 5, 4), "motion", "A motion", ("yes", "no"), ("yes",),
            ({"yes": 2},), False, choices=({"u1": "yes"},),
        )  # fmt: skip


def test_a_named_vote_reads_back_as_written(tmp_path: Path) -> None:
    record = named(u1="yes", u2="no", u3="no")
    write_division(record, tmp_path)
    assert (tmp_path / "choices.csv").is_file() and not (tmp_path / "ballots.csv").exists()
    assert read_division(tmp_path) == record


def test_a_secret_vote_cannot_be_split() -> None:
    secret = Division(
        "example.council", date(2026, 5, 4), "motion", "A motion", ("yes", "no"), ("yes",),
        ({"yes": 3, "no": 2},), True,
    )  # fmt: skip
    trace = run_protocol((Phase("ballot", (RULE,)),), {CHAMBER: council(), DIVISION: secret})
    skipped = [e for e in trace.entries if e.step == "CountBallotByCaucus"]
    assert skipped[0].skipped_because == "the vote is on record as counts only"
