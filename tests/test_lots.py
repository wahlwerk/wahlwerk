"""A recorded lot settles exactly the tie it was drawn for. The counts are invented."""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import cast

import pytest

from wahlwerk import InputError, Law, StepError, Trace, UnresolvedTieError
from wahlwerk.io import Bundle, read_bundle, write_bundle
from wahlwerk.model import Chamber, Hierarchy, Lot, Tally, TallyRow, UnitResult
from wahlwerk.rules import get_election_inputs
from wahlwerk.systems.de import LKWG_2011, LWG_2021

BOTH_LAWS = pytest.mark.parametrize("law", [LWG_2021, LKWG_2011], ids=lambda law: law.id)

UNIT_LOT = Lot(
    section="erststimme",
    unit="wk1",
    tied=frozenset({"a.wk1", "b.wk1"}),
    winners=frozenset({"b.wk1"}),
    source="Invented record",
)


def seat_lot(seats: int, *winners: str) -> Lot:
    """A lot between the parties a and b for the last of ``seats`` seats."""
    return Lot(
        section="zweitstimme",
        seats_to_apportion=seats,
        tied=frozenset({"a", "b"}),
        winners=frozenset(winners),
        source="Invented record",
    )


def vote(first: dict[str, int], second: dict[str, int], *lots: Lot) -> Bundle:
    """One constituency: ``first`` per party of the candidate, ``second`` per party."""
    rows = [
        TallyRow("wk1", "votes", "erststimme", None, f"{p}.wk1", n) for p, n in first.items()
    ] + [TallyRow("wk1", "votes", "zweitstimme", None, p, n) for p, n in second.items()]
    return Bundle(
        body="de.example.landtag",
        day=date(2026, 5, 3),
        kinds=("votes",),
        sections=("erststimme", "zweitstimme"),
        channels=(),
        tally=Tally(rows),
        options={
            **{f"{party}.wk1": party for party in first},
            **{party: party for party in second},
        },
        hierarchies={
            "electoral": Hierarchy(
                "electoral", {"land": ("land", None), "wk1": ("wahlkreis", "land")}
            )
        },
        lots=lots,
    )


def get_seats(trace: Trace) -> dict[str | None, int]:
    chamber = trace.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    return {p: sum(m.party == p for m in chamber.mandates) for p in ("a", "b")}


@BOTH_LAWS
def test_a_lot_gives_the_seat_of_a_tied_unit(law: Law) -> None:
    tied = vote({"a": 40, "b": 40}, {"a": 60, "b": 20})
    with pytest.raises(UnresolvedTieError, match=r"unit = 'wk1' and tied = \['a.wk1', 'b.wk1'\]"):
        law.run(get_election_inputs(tied))
    trace = law.run(get_election_inputs(replace(tied, lots=(UNIT_LOT,))))
    (winner,) = cast(tuple[UnitResult, ...], trace.get_fact("mandates_unit"))
    assert (winner.party, winner.lot) == ("b", UNIT_LOT)


@BOTH_LAWS
@pytest.mark.parametrize("drawn", ["a", "b"])
def test_a_lot_gives_the_last_seat_of_a_division(law: Law, drawn: str) -> None:
    # both parties have the same votes, and the number of seats is odd
    size = {LWG_2021.id: 83, LKWG_2011.id: 71}[law.id]
    tied = vote({"a": 50, "b": 40}, {"a": 50, "b": 50})
    with pytest.raises(UnresolvedTieError, match=f"seats_to_apportion = {size}"):
        law.run(get_election_inputs(tied))
    lot = seat_lot(size, drawn)
    trace = law.run(get_election_inputs(replace(tied, lots=(lot,))))
    half = size // 2
    assert get_seats(trace) == {"a": half, "b": half} | {drawn: half + 1}
    assert trace.get_fact("lot_entitlement") == (lot,)


def test_a_lot_for_another_number_of_seats_does_not_count() -> None:
    other = vote({"a": 50, "b": 40}, {"a": 50, "b": 50}, seat_lot(97, "a"))
    with pytest.raises(UnresolvedTieError, match="seats_to_apportion = 83"):
        LWG_2021.run(get_election_inputs(other))


def test_a_raised_chamber_ties_again_and_needs_its_own_lot() -> None:
    # c wins all twelve units on a tenth of the votes, so its overhang raises the chamber
    # from 83 to 91 and 97 seats; a and b are equal and tie at 83 and at 97
    units = [f"wk{number}" for number in range(1, 13)]
    rows = [TallyRow(unit, "votes", "erststimme", None, f"c.{unit}", 9) for unit in units]
    rows += [
        TallyRow("wk1", "votes", "zweitstimme", None, party, count)
        for party, count in {"a": 90, "b": 90, "c": 20}.items()
    ]
    tree: dict[str, tuple[str, str | None]] = {"land": ("land", None)}
    tree.update({unit: ("wahlkreis", "land") for unit in units})
    first, second = seat_lot(83, "a"), seat_lot(97, "b")
    bundle = replace(
        vote({"a": 1}, {"a": 1}),
        tally=Tally(rows),
        options={**{f"c.{unit}": "c" for unit in units}, "a": "a", "b": "b", "c": "c"},
        hierarchies={"electoral": Hierarchy("electoral", tree)},
        lots=(first,),
    )
    with pytest.raises(UnresolvedTieError, match="seats_to_apportion = 97"):
        LWG_2021.run(get_election_inputs(bundle))
    trace = LWG_2021.run(get_election_inputs(replace(bundle, lots=(first, second))))
    drawn = [e.writes["lot_entitlement"] for e in trace.entries if e.step == "ApportionSeats"]
    assert drawn == [(first,), (), (second,)]
    assert get_seats(trace) == {"a": 43, "b": 44}


def test_a_lot_that_no_tie_asks_for_changes_nothing() -> None:
    plain = vote({"a": 50, "b": 40}, {"a": 60, "b": 40})
    with_lot = replace(plain, lots=(UNIT_LOT, seat_lot(83, "b")))
    traces = [LWG_2021.run(get_election_inputs(bundle)) for bundle in (plain, with_lot)]
    assert traces[0].get_fact("chamber") == traces[1].get_fact("chamber")
    assert traces[1].get_fact("lot_entitlement") == ()


def test_a_lot_must_give_as_many_seats_as_are_left() -> None:
    # three equal parties and 83 seats: 27 each, and two seats are left
    lot = Lot(
        section="zweitstimme",
        seats_to_apportion=83,
        tied=frozenset({"a", "b", "c"}),
        winners=frozenset({"a"}),
    )
    bundle = vote({"a": 50, "b": 40}, {"a": 30, "b": 30, "c": 30}, lot)
    with pytest.raises(StepError, match="2 of 83 seats are tied, but the lot on record gives 1"):
        LWG_2021.run(get_election_inputs(bundle))


@pytest.mark.parametrize(
    ("unit", "seats", "winners", "message"),
    [
        (None, None, {"a"}, "either the unit"),
        ("wk1", 83, {"a"}, "either the unit"),
        (None, 83, set(), "not by none or all"),
        (None, 83, {"a", "b", "c"}, "not by none or all"),
        (None, 83, {"x"}, "not by none or all"),
        ("wk1", None, {"a", "b"}, "gives one seat"),
    ],
)
def test_a_draw_that_cannot_have_happened_is_refused(
    unit: str | None, seats: int | None, winners: set[str], message: str
) -> None:
    with pytest.raises(InputError, match=message):
        Lot(
            section="zweitstimme",
            unit=unit,
            seats_to_apportion=seats,
            tied=frozenset({"a", "b", "c"}),
            winners=frozenset(winners),
        )


@pytest.mark.parametrize(
    ("lots", "message"),
    [
        ((replace(UNIT_LOT, section="other"),), "undeclared section 'other'"),
        ((replace(UNIT_LOT, unit="wk9"),), "'wk9', which no hierarchy lists"),
        ((replace(seat_lot(83, "a"), tied=frozenset({"a", "z"})),), r"\['z'\], which are no part"),
        ((seat_lot(83, "a"), seat_lot(83, "b")), "two lots are on record"),
    ],
)
def test_a_lot_that_does_not_fit_the_vote_is_refused(lots: tuple[Lot, ...], message: str) -> None:
    with pytest.raises(InputError, match=message):
        vote({"a": 50, "b": 40}, {"a": 50, "b": 50}, *lots)


def test_lots_read_back_as_they_were_written(tmp_path: Path) -> None:
    lots = (UNIT_LOT, seat_lot(83, "a"))
    write_bundle(vote({"a": 40, "b": 40}, {"a": 50, "b": 50}, *lots), tmp_path)
    assert read_bundle(tmp_path).lots == lots


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("seats_to_apportion = 83", 'seats_to_apportion = "83"', "must be a whole number"),
        ("seats_to_apportion = 83", "seats = 83", r"unknown fields \['seats'\]"),
        ('winners = ["a"]', 'winners = ["a", "a"]', "names someone twice"),
        ('winners = ["a"]\n', "", "'winners' must be a list"),
    ],
)
def test_a_malformed_lot_is_named_with_its_number(
    tmp_path: Path, old: str, new: str, message: str
) -> None:
    write_bundle(vote({"a": 50, "b": 40}, {"a": 50, "b": 50}, seat_lot(83, "a")), tmp_path)
    path = tmp_path / "election.toml"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")
    with pytest.raises(InputError, match=rf"election\.toml, lot 1: .*{message}"):
        read_bundle(tmp_path)


def test_a_lot_without_a_record_is_a_warning(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    lot = replace(seat_lot(83, "a"), source=None)
    write_bundle(vote({"a": 50, "b": 40}, {"a": 50, "b": 50}, lot), tmp_path)
    with caplog.at_level("WARNING"):
        assert read_bundle(tmp_path).lots == (lot,)
    assert "lot 1: the record of the draw is not stated" in caplog.text
