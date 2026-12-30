"""The record of a term: read, written, and run into the chamber from day to day.

The council, its members and every departure are invented.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from wahlwerk import StepError, Trace
from wahlwerk.errors import InputError
from wahlwerk.io import Term, read_term, write_term
from wahlwerk.law import LawRegistry
from wahlwerk.model import CaucusChange, Chamber, Departure, Mandate, Reserve, ReserveList
from wahlwerk.systems.de import LWG_2021_SEC_40, LWG_2025_SEC_40, VERF_2020_ART_43

BODY = "de.st.landtag"
ELECTED, MET = date(2024, 6, 2), date(2024, 7, 1)
LAWS = LawRegistry([LWG_2021_SEC_40, LWG_2025_SEC_40, VERF_2020_ART_43])
SEATS = ("list.a.001", "list.a.002", "list.b.001")


def make_term(*departures: Departure, nominated: date | None = date(2024, 1, 10)) -> Term:
    persons = (Reserve("cem", left_party_on=date(2024, 3, 1)), Reserve("dea"), Reserve("eli"))
    return Term(
        body=BODY,
        day_election=ELECTED,
        day_first_met=MET,
        holders=dict(zip(SEATS, ("ann", "ben", "ida"), strict=True)),
        departures=departures,
        reserves={
            "a": ReserveList(nominated, ELECTED, persons),
            "b": ReserveList(None, ELECTED, ()),
        },
        source={"publisher": "Example office"},
    )


def run_election() -> Trace:
    mandates = tuple(Mandate(seat, seat.split(".")[1], None) for seat in SEATS)
    return Trace({"chamber": Chamber(mandates)})


def change(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


FIRST = Departure(date(2024, 9, 2), "list.a.001", "resignation", date(2024, 9, 20))
SECOND = Departure(date(2024, 9, 5), "list.a.002", "death", date(2024, 9, 12))
LATE = Departure(date(2025, 3, 3), "list.b.001", "resignation")


def test_a_term_reads_back_as_it_was_written(tmp_path: Path) -> None:
    changes = (
        CaucusChange(MET, "a", frozenset(SEATS[:2])),
        CaucusChange(MET, None, frozenset({"list.b.001"})),
        CaucusChange(date(2024, 9, 1), None, frozenset({"list.a.001"})),
    )
    term = make_term(FIRST, SECOND, LATE)
    term = replace(term, caucus_changes=changes, day_next_met=date(2029, 7, 2))
    write_term(term, tmp_path)
    assert read_term(tmp_path) == term


def test_a_seat_is_vacant_until_the_successor_follows() -> None:
    timeline = LAWS.run_term(make_term(FIRST, SECOND, LATE), run_election())
    vacant = {
        day: sorted(timeline.get_state(date(2024, 9, day)).chamber.vacant)
        for day in (1, 2, 5, 12, 20)
    }
    assert vacant == {
        1: [], 2: ["list.a.001"], 5: ["list.a.001", "list.a.002"], 12: ["list.a.001"], 20: [],
    }  # fmt: skip
    # the order of the list follows the order of the departures, not of the acceptances
    holders = {m.id: m.holder for m in timeline.states[-1].chamber.mandates}
    assert holders == {"list.a.001": "cem", "list.a.002": "dea", "list.b.001": None}
    # the first member is on record as holding the seat before
    assert timeline.get_state(MET).chamber.get_mandate("list.a.001").holder == "ann"


def test_each_departure_runs_under_the_law_of_its_day() -> None:
    """Who left the party between the nomination and the election can follow under the
    first version and cannot under the second."""
    late = Departure(date(2025, 3, 3), "list.a.001", "resignation")
    timeline = LAWS.run_term(make_term(late), run_election())
    assert timeline.states[-1].chamber.get_mandate("list.a.001").holder == "dea"


def test_a_term_ends_when_the_next_chamber_meets() -> None:
    ended = replace(make_term(FIRST), day_next_met=date(2029, 7, 2))
    timeline = LAWS.run_term(ended, run_election())
    assert timeline.day_end == date(2029, 7, 2)
    assert timeline.states[-1].trace.entries[-1].provision == "Art. 43 S. 2"
    # the last day still has the chamber as the last departure left it
    last = timeline.get_state(date(2029, 7, 1)).chamber
    assert last.get_mandate("list.a.001").holder == "cem"
    with pytest.raises(InputError, match="the chamber of 2029-07-02 is another one"):
        timeline.get_state(date(2029, 7, 2))
    with pytest.raises(InputError, match="whose term ended on 2029-07-02"):
        timeline.add(timeline.states[-1].trace)
    # a term that has not ended has no last day
    assert LAWS.run_term(make_term(FIRST), run_election()).day_end is None
    with pytest.raises(InputError, match="but the next chamber met on 2024-09-02"):
        replace(make_term(FIRST), day_next_met=date(2024, 9, 2))


def test_a_missing_day_of_nomination_stops_only_a_run_that_needs_it() -> None:
    early = make_term(FIRST, nominated=None)
    assert LAWS.run_term(early, run_election()).states[-1].chamber.vacant == frozenset()
    late = make_term(Departure(date(2025, 3, 3), "list.a.001", "death"), nominated=None)
    with pytest.raises(StepError, match="the nomination of 'a', which is not on record"):
        LAWS.run_term(late, run_election())


def test_nobody_leaves_a_seat_that_is_still_vacant() -> None:
    again = Departure(date(2024, 9, 10), "list.a.001", "death")
    with pytest.raises(InputError, match="on 2024-09-10 nobody holds"):
        LAWS.run_term(make_term(FIRST, again), run_election())


def test_a_holder_is_given_to_a_seat_that_has_none() -> None:
    chamber = Chamber((Mandate("u1", "a", "u1", "ann"), Mandate("u2", "a", "u2")))
    assert chamber.with_holders({"u2": "ben"}).get_mandate("u2").holder == "ben"
    with pytest.raises(InputError, match="'u1' is vacant or has a holder already"):
        chamber.with_holders({"u1": "ben"})
    with pytest.raises(InputError, match="no mandate 'u9'"):
        chamber.with_holders({"u9": "ben"})


@pytest.mark.parametrize(
    ("file", "old", "new", "message"),
    [
        ("term.toml", "schema = 5", "schema = 4", "schema must be 5"),
        ("term.toml", 'lists = ["a", "b"]', 'lists = ["a"]', None),
        ("term.toml", 'lists = ["a", "b"]', 'lists = ["b"]', "row 2: the name is empty or 'a'"),
        ("term.toml", "a = 2024-01-10", "c = 2024-01-10", r"nominations of \['c'\]"),
        ("term.toml", "first_met = 2024", "first_met = 2023", "before it was elected"),
        ("holders.csv", "list.a.002,ben", "list.a.001,ben", "row 3: 'list.a.001' is empty"),
        ("departures.csv", "2024-09-02", "2.9.2024", "row 2: a day is written 2021-06-06"),
        ("departures.csv", "2024-09-20", "2024-08-20", "before the member leaves"),
        ("departures.csv", "2024-09-02", "2024-09-06", "in the order of their days"),
        ("departures.csv", "resignation", "", "day, mandate and reason must be given"),
        ("reserves.csv", "dea", "cem", "'cem' is listed twice"),
    ],
)
def test_a_record_that_is_wrong_is_refused(
    tmp_path: Path, file: str, old: str, new: str, message: str | None
) -> None:
    write_term(make_term(FIRST, SECOND), tmp_path)
    change(tmp_path / file, old, new)
    if message is None:  # a list that nobody needs may be missing
        assert set(read_term(tmp_path).reserves) == {"a"}
        return
    with pytest.raises(InputError, match=message):
        read_term(tmp_path)
