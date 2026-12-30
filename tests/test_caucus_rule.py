"""Who may form a caucus, who may join, and what leaving does.

The rule is Art. 47 of the Verfassung of Sachsen-Anhalt; the council, its election and
its members are invented.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from wahlwerk import MissingFactError, StepError, Trace
from wahlwerk.errors import InputError
from wahlwerk.io import Term, read_term, write_term
from wahlwerk.model import CaucusChange, Chamber, Counts, Departure, Mandate
from wahlwerk.rules import CAUCUS_MATTER, CHAMBER, CHANGE_OF_CAUCUS, SIZE_CAUCUS, get_counts_fact
from wahlwerk.systems.de import LAWS, VERF_2020_ART_47
from wahlwerk.timeline import Timeline

BODY, DAY = "de.st.landtag", date(2024, 7, 1)
ELIGIBLE = get_counts_fact("zweitstimme", "land", "eligible party")
COUNTS = Counts("zweitstimme", "land", "eligible party", {"land": {"a": 60, "b": 30}})

# three seats of a, two of b, one of c (under the threshold) and one independent member
MANDATES = tuple(
    Mandate(seat, party, won_in)
    for seat, party, won_in in (
        ("a1", "a", None), ("a2", "a", None), ("a3", "a", None),
        ("b1", "b", None), ("b2", "b", None), ("u1", "c", "u1"), ("u2", None, "u2"),
    )
)  # fmt: skip


def move(chamber: Chamber, caucus: str | None, *mandates: str, size: int = 2) -> Chamber:
    change = CaucusChange(DAY, caucus, frozenset(mandates))
    trace = VERF_2020_ART_47.run(
        {CHAMBER: chamber, CHANGE_OF_CAUCUS: change, ELIGIBLE: COUNTS, SIZE_CAUCUS: size}
    )
    moved = trace.get_fact("chamber")
    assert isinstance(moved, Chamber)
    return moved


def test_members_form_a_caucus_leave_it_and_come_back() -> None:
    formed = move(Chamber(MANDATES), "a", "a1", "a2")
    assert formed.get_seats_by_caucus() == {"a": 2, None: 5}
    left = move(formed, None, "a1")
    # one member is fewer than a caucus needs when it is formed; it stays one
    assert left.get_seats_by_caucus() == {"a": 1, None: 6}
    assert move(left, "a", "a1", "a3").get_seats_by_caucus() == {"a": 3, None: 4}


def test_a_caucus_nobody_is_left_in_is_gone() -> None:
    formed = move(Chamber(MANDATES), "b", "b1", "b2")
    assert move(formed, None, "b1", "b2").caucuses == ()


@pytest.mark.parametrize(
    ("caucus", "mandates", "message"),
    [
        ("a", ("a1",), "needs 2 members, 'a' would have 1"),
        ("c", ("u1",), "did not pass the threshold"),
        ("a", ("a1", "b1"), r"\['b1'\] were not elected for 'a'"),
        ("a", ("a1", "a2", "u2"), r"\['u2'\] were not elected for 'a'"),
    ],
)
def test_a_caucus_the_rule_does_not_allow_is_refused(
    caucus: str, mandates: tuple[str, ...], message: str
) -> None:
    with pytest.raises(StepError, match=message):
        move(Chamber(MANDATES), caucus, *mandates)


def test_a_change_that_changes_nothing_is_refused() -> None:
    chamber = Chamber(MANDATES)
    for wrong in ("a1",), ():
        with pytest.raises(InputError, match="not in it yet"):
            chamber.with_caucus(None, frozenset(wrong))
    with pytest.raises(InputError, match="no mandate 'x'"):
        chamber.with_caucus("a", frozenset({"x"}))
    with pytest.raises(InputError, match="are held and not in it yet"):
        chamber.with_vacancy("a1").with_caucus("a", frozenset({"a1"}))


def make_election() -> Trace:
    return Trace({"chamber": Chamber(MANDATES), ELIGIBLE.name: COUNTS, "size_caucus": 2})


def make_term(*changes: CaucusChange, departures: tuple[Departure, ...] = ()) -> Term:
    return Term(BODY, date(2024, 6, 2), DAY, {}, departures, {}, {}, changes)


def test_the_timeline_takes_what_the_law_needs_from_the_election() -> None:
    first = CaucusChange(DAY, "a", frozenset({"a1", "a2"}))
    second = CaucusChange(date(2024, 8, 1), None, frozenset({"a2"}))
    timeline = LAWS.run_term(make_term(first, second), make_election())
    assert timeline.get_state(date(2024, 7, 31)).chamber.get_seats_by_caucus()["a"] == 2
    assert timeline.get_state(date(2024, 8, 1)).chamber.get_seats_by_caucus()["a"] == 1
    # without the threshold of the election nobody can say who may form a caucus
    with pytest.raises(MissingFactError, match="neither the record of the term nor"):
        LAWS.run_term(make_term(first), Trace({"chamber": Chamber(MANDATES)}))


def test_a_run_on_other_facts_than_the_election_left_is_refused() -> None:
    timeline = Timeline(BODY, DAY, make_election())
    state = timeline.states[0]
    law = LAWS.get_in_force(BODY, DAY, matter=CAUCUS_MATTER)
    change = CaucusChange(DAY, "a", frozenset({"a1"}))
    trace = law.run(
        {CHAMBER: state.chamber, CHANGE_OF_CAUCUS: change, ELIGIBLE: COUNTS, SIZE_CAUCUS: 1},
        origins={"chamber": state.trace},
    )
    with pytest.raises(InputError, match=r"starts from other \['size_caucus'\]"):
        timeline.add(trace)


def test_a_wrong_row_is_refused(tmp_path: Path) -> None:
    write_term(make_term(CaucusChange(DAY, "a", frozenset({"a1", "a2"}))), tmp_path)
    path = tmp_path / "caucuses.csv"
    good = path.read_text(encoding="utf-8")
    path.write_text(good.replace("a2", "a1"), encoding="utf-8")
    with pytest.raises(InputError, match="row 3: 'a1' is listed twice"):
        read_term(tmp_path)
    path.write_text(good.replace("a2", ""), encoding="utf-8")
    with pytest.raises(InputError, match="row 3: day and mandate must be given"):
        read_term(tmp_path)
    path.write_text(good.replace("2024-07-01", "2024-06-01"), encoding="utf-8")
    with pytest.raises(InputError, match="changes of caucus are listed in the order"):
        read_term(tmp_path)
