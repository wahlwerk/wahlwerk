"""Lists per unit, on invented counts: who divides what among which lists."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from datetime import date
from fractions import Fraction
from pathlib import Path

import pytest

from wahlwerk import calc
from wahlwerk.engine import run_protocol
from wahlwerk.errors import InputError, MissingFactError, StepError, UnresolvedTieError
from wahlwerk.facts import Fact
from wahlwerk.io import Bundle, read_bundle, write_bundle
from wahlwerk.model import Counts, Hierarchy, ListsPerUnit, Tally, TallyRow, UnitResult
from wahlwerk.rules import (
    CHAMBER,
    ENTITLEMENT,
    HELD_PER_LIST,
    HIERARCHIES,
    LISTS,
    MANDATES_UNIT,
    ApplyThreshold,
    ApplyThresholdPerPart,
    ApportionSeatsPerUnit,
    ApportionToLists,
    CoverUnitSeatsPerList,
    DeductUnitSeatsPerList,
    RaiseListsByVotesLeft,
    RaiseListsFromUnitSeats,
    SetChamberSizePerUnit,
    SetSeatsToApportion,
    SumCastVotes,
    SumCastVotesPerUnit,
    get_cast_fact,
    get_cast_per_unit_fact,
    get_counts_fact,
    get_election_inputs,
)
from wahlwerk.trace import Trace

VOTES = get_counts_fact("list", "district", "eligible party")
ROWS = {
    "north": {"red": 600, "blue": 300},
    "south": {"red": 300, "blue": 100},
    "west": {"red": 100, "blue": 100},
}
RED_PER_DISTRICT = (ListsPerUnit(level="district", parties=frozenset({"red"})),)
TREE = Hierarchy(
    "electoral",
    {
        "land": ("country", None),
        **{name: ("district", "land") for name in ROWS},
        **{f"{name}-{n}": ("seat", name) for name in ROWS for n in (1, 2, 3, 4)},
    },
)


def share_out(
    entitled: dict[str, int],
    *,
    rows: Mapping[str, Mapping[str, int]] = ROWS,
    lists: tuple[ListsPerUnit, ...] = RED_PER_DISTRICT,
    held: dict[str, dict[str | None, int]] | None = None,
) -> object:
    """Run the step on seats per party, with or without seats the lists hold already."""
    step = ApportionToLists(
        method=calc.compute_largest_remainder,
        section="list",
        level="district",
        keeps_held=held is not None,
    )
    given: dict[Fact, object] = {
        VOTES: Counts("list", "district", "eligible party", rows),
        ENTITLEMENT: entitled,
        LISTS: lists,
    }
    if held is not None:
        given[HELD_PER_LIST] = held
    return run_protocol([step], given).get_fact("entitlement_per_list")


def test_a_party_divides_among_its_lists_and_another_has_one_list() -> None:
    assert share_out({"red": 10, "blue": 5}) == {
        "red": {"north": 6, "south": 3, "west": 1},
        "blue": {None: 5},
    }


def test_a_list_that_would_lose_a_seat_is_taken_out_and_the_rest_divided_again() -> None:
    # 13 seats alone would be 8, 4, 1; west holds 4, so 9 seats go to north and south
    held: dict[str, dict[str | None, int]] = {"red": {"north": 6, "south": 3, "west": 4}}
    assert share_out({"red": 13}, held=held) == {"red": {"north": 6, "south": 3, "west": 4}}
    assert share_out({"red": 17}, held=held) == {"red": {"north": 9, "south": 4, "west": 4}}


def test_a_party_cannot_have_fewer_seats_than_its_lists_hold() -> None:
    with pytest.raises(StepError, match="its lists hold 13"):
        share_out({"red": 12}, held={"red": {"north": 6, "south": 3, "west": 4}})
    with pytest.raises(StepError, match="its lists hold 6"):
        share_out({"blue": 5}, held={"blue": {None: 6}})


def test_a_missing_record_and_a_tie_between_lists_stop_the_run() -> None:
    with pytest.raises(StepError, match=r"write it under \[\[lists\]\]"):
        share_out({"red": 10}, lists=())
    with pytest.raises(UnresolvedTieError, match="north.*south"):
        share_out({"red": 3}, rows={"north": {"red": 50}, "south": {"red": 50}})


def deduct(owed: dict[str, dict[str | None, int]], won: list[tuple[str, str]]) -> Trace:
    winners = tuple(UnitResult(unit, party, party, 1) for unit, party in won)
    return run_protocol(
        [DeductUnitSeatsPerList(level="district")],
        {
            Fact("entitlement_per_list", dict, "Seats."): owed,
            MANDATES_UNIT: winners,
            HIERARCHIES: {"electoral": TREE},
        },
    )


def test_unit_seats_count_against_the_list_of_their_place_only() -> None:
    trace = deduct(
        {"red": {"north": 2, "south": 2}, "blue": {None: 4}},
        [("north-1", "red"), ("north-2", "red"), ("north-3", "red"), ("south-1", "blue")],
    )
    # red has 3 of 4 seats in units and still overhang, because all three lie in the north
    assert trace.get_fact("overhang") == {"red": 1}
    assert trace.get_fact("seats_list") == {"red": 2, "blue": 3}
    assert trace.get_fact("held_per_list") == {
        "red": {"north": 3, "south": 2},
        "blue": {None: 4},
    }


def test_a_unit_won_where_the_party_has_no_list_is_overhang() -> None:
    trace = deduct({"red": {"north": 2}}, [("west-1", "red")])
    assert trace.get_fact("overhang") == {"red": 1}
    assert trace.get_fact("seats_list") == {"red": 2}


def raise_lists(
    step: type[RaiseListsByVotesLeft] | type[RaiseListsFromUnitSeats],
    number: int,
    held: dict[str | None, int],
    won: Mapping[str, int],
    rows: Mapping[str, Mapping[str, int]] = ROWS,
) -> object:
    """Raise the lists of red to ``number`` seats, with ``won`` unit seats per district."""
    winners = tuple(
        UnitResult(f"{place}-{n}", "red", "red", 1)
        for place, wins in won.items()
        for n in range(1, wins + 1)
    )
    given: dict[Fact, object] = {
        VOTES: Counts("list", "district", "eligible party", rows),
        ENTITLEMENT: {"red": number},
        HELD_PER_LIST: {"red": held},
        MANDATES_UNIT: winners,
        HIERARCHIES: {"electoral": TREE},
    }
    trace = run_protocol([step(section="list", level="district")], given)
    lists = trace.get_fact("entitlement_per_list")
    assert isinstance(lists, dict)
    return lists["red"]


RAISE = [RaiseListsByVotesLeft, RaiseListsFromUnitSeats]


def test_unit_seats_are_the_least_quota_of_a_list() -> None:
    # quotas 7.8, 3.9 and 1.3, the last one lifted to 3: whole 7, 3, 3, and no seat left
    held: dict[str | None, int] = {"north": 6, "south": 3, "west": 3}
    assert raise_lists(RaiseListsFromUnitSeats, 13, held, {"west": 3}) == {
        "north": 7,
        "south": 3,
        "west": 3,
    }
    # 14 seats: 8.4, 4.2 and 3 use 15 whole seats, one more than there are
    with pytest.raises(StepError, match="cannot be given by fractions"):
        raise_lists(RaiseListsFromUnitSeats, 14, held, {"west": 3})


def test_seats_gained_go_to_the_lists_with_the_most_votes_left() -> None:
    # A seat costs 1000 / 13 votes. West has none left after its three unit seats, so the ten
    # other seats go to 600 and 300 votes: 6.67 and 3.33, and the one gained goes north.
    held: dict[str | None, int] = {"north": 6, "south": 3, "west": 3}
    assert raise_lists(RaiseListsByVotesLeft, 13, held, {"west": 3}) == {
        "north": 7,
        "south": 3,
        "west": 3,
    }


def test_a_list_that_holds_the_seat_of_its_fraction_is_passed_over() -> None:
    # 11 seats: 6.6, 3.3, 1.1. The largest fraction is in the north, which holds 7 already.
    held: dict[str | None, int] = {"north": 7, "south": 3, "west": 0}
    assert raise_lists(RaiseListsByVotesLeft, 11, held, {}) == {"north": 7, "south": 3, "west": 1}
    held = {"north": 7, "south": 3, "west": 1}
    assert raise_lists(RaiseListsByVotesLeft, 12, held, {}) == {"north": 7, "south": 4, "west": 1}


@pytest.mark.parametrize("step", RAISE)
def test_a_party_without_a_gain_or_with_one_list_is_not_divided(
    step: type[RaiseListsByVotesLeft] | type[RaiseListsFromUnitSeats],
) -> None:
    odd: dict[str | None, int] = {"north": 1, "south": 1, "west": 8}
    assert raise_lists(step, 10, odd, {"west": 3}) == odd
    assert raise_lists(step, 12, {None: 10}, {"west": 3}) == {None: 12}


@pytest.mark.parametrize("step", RAISE)
def test_raising_lists_stops_on_a_loss_a_missing_list_and_a_tie(
    step: type[RaiseListsByVotesLeft] | type[RaiseListsFromUnitSeats],
) -> None:
    with pytest.raises(StepError, match="its lists hold 10"):
        raise_lists(step, 9, {"north": 6, "south": 3, "west": 1}, {})
    rows = {"north": {"red": 50}, "south": {"red": 50}}
    with pytest.raises(StepError, match="where it has no list"):
        raise_lists(step, 4, {"north": 1, "south": 1, "west": 1}, {"west": 1}, rows)
    with pytest.raises(UnresolvedTieError, match="north.*south"):
        raise_lists(step, 3, {"north": 1, "south": 1}, {}, rows)


HALVES = Hierarchy(
    "halves",
    {
        "country": ("country", None),
        "upper": ("half", "country"),
        "lower": ("half", "country"),
        "north": ("district", "upper"),
        "south": ("district", "lower"),
    },
)


def test_one_part_of_the_area_is_enough_for_the_threshold() -> None:
    step = ApplyThresholdPerPart(
        share=Fraction(5, 100), section="list", level="district", part="half", number_unit_seats=1
    )
    # green has 5 of 100 cast above and nothing below, grey 4 and 4, blue won a unit
    above = {"red": 90, "green": 5, "grey": 4}
    below = {"red": 895, "grey": 4, "blue": 1}
    given: dict[Fact, object] = {
        get_counts_fact("list", level, "party"): Counts(
            "list", level, "party", {names[0]: above, names[1]: below}
        )
        for level, names in (("district", ("north", "south")), ("half", ("upper", "lower")))
    }
    given[get_cast_per_unit_fact("list", "half")] = {"upper": 100, "lower": 1000}
    given[MANDATES_UNIT] = (UnitResult("u", "blue", "blue", 1),)
    kept = run_protocol([step], given).get_fact("list per district and eligible party")
    assert isinstance(kept, Counts)
    assert set(kept.compute_column_totals()) == {"red", "green", "blue"}
    # with one invalid vote more above, green falls below 5 % of the votes cast
    given[get_cast_per_unit_fact("list", "half")] = {"upper": 101, "lower": 1000}
    kept = run_protocol([step], given).get_fact("list per district and eligible party")
    assert isinstance(kept, Counts)
    assert set(kept.compute_column_totals()) == {"red", "blue"}


def test_votes_cast_are_added_up_per_part() -> None:
    tally = Tally(
        [
            TallyRow("north", "votes", "list", None, "red", 5),
            TallyRow("north", "invalid", "list", None, None, 2),
            TallyRow("south", "votes", "list", None, "red", 3),
        ]
    )
    given = {Fact("tally", Tally, "Counts."): tally, HIERARCHIES: {"halves": HALVES}}
    step = SumCastVotesPerUnit(section="list", level="half", hierarchy="halves")
    assert run_protocol([step], given).get_fact("list cast per half") == {"upper": 7, "lower": 3}
    with pytest.raises(StepError, match="no hierarchy 'electoral'"):
        run_protocol([replace(step, hierarchy="electoral")], given)


@pytest.mark.parametrize(
    ("counts_invalid", "number_unit_seats", "passed"),
    [
        (False, None, {"red", "green"}),
        (True, None, {"red"}),
        (True, 1, {"red", "grey"}),
        (False, 2, {"red", "green"}),
    ],
)
def test_what_the_share_is_taken_of_and_what_does_in_its_place(
    counts_invalid: bool, number_unit_seats: int | None, passed: set[str]
) -> None:
    step = ApplyThreshold(
        share=Fraction(5, 100),
        section="list",
        level="land",
        counts_invalid=counts_invalid,
        number_unit_seats=number_unit_seats,
    )
    counts = Counts("list", "land", "party", {"x": {"red": 94, "green": 5, "grey": 1}})
    given: dict[Fact, object] = {get_counts_fact("list", "land", "party"): counts}
    if counts_invalid:
        given[get_cast_fact("list")] = 101
    if number_unit_seats is not None:
        given[MANDATES_UNIT] = (UnitResult("u", "grey", "grey", 1),)
    kept = run_protocol([step], given).get_fact("list per land and eligible party")
    assert isinstance(kept, Counts)
    assert set(kept.compute_column_totals()) == passed


def vote(*lists: ListsPerUnit, invalid: bool = True) -> Bundle:
    rows = [TallyRow("north", "votes", "list", None, "red", 5)]
    if invalid:
        rows.append(TallyRow("north", "invalid", "list", None, None, 2))
    return Bundle(
        body="xx.parliament",
        day=date(2026, 1, 1),
        kinds=("votes", "invalid"),
        sections=("list",),
        channels=(),
        tally=Tally(rows),
        options={"red": "red"},
        hierarchies={"electoral": TREE},
        lists=lists,
    )


def test_votes_cast_are_the_valid_and_the_invalid_ones() -> None:
    step = SumCastVotes(section="list")
    tally = Fact("tally", Tally, "Counts.")
    assert run_protocol([step], {tally: vote().tally}).get_fact("list cast") == 7
    with pytest.raises(StepError, match="no count of kind 'invalid'"):
        run_protocol([step], {tally: vote(invalid=False).tally})


def test_lists_are_written_and_read_back(tmp_path: Path) -> None:
    bundle = vote(replace(RED_PER_DISTRICT[0], source="a report"))
    write_bundle(bundle, tmp_path)
    assert read_bundle(tmp_path).lists == bundle.lists
    with (tmp_path / "election.toml").open("a", encoding="utf-8") as file:
        file.write('who = "red"\n')
    with pytest.raises(InputError, match=r"unknown fields \['who'\]"):
        read_bundle(tmp_path)


@pytest.mark.parametrize(
    ("lists", "message"),
    [
        ((ListsPerUnit(level="moon", parties=frozenset()),), "no hierarchy has this level"),
        ((ListsPerUnit(level="district", parties=frozenset({"x"})),), "no parties of this vote"),
        (RED_PER_DISTRICT * 2, "on record twice"),
    ],
)
def test_lists_that_do_not_fit_the_vote_are_refused(
    lists: tuple[ListsPerUnit, ...], message: str
) -> None:
    with pytest.raises(InputError, match=message):
        vote(*lists)


def test_a_law_gets_the_lists_only_if_it_asks_for_them() -> None:
    bundle = vote(*RED_PER_DISTRICT)
    assert LISTS not in get_election_inputs(bundle)
    assert get_election_inputs(bundle, (LISTS,)) == {LISTS: RED_PER_DISTRICT}
    with pytest.raises(MissingFactError, match="chamber"):
        get_election_inputs(bundle, (CHAMBER,))


def cover(
    owed: dict[str, dict[str | None, int]], won: list[tuple[str, str | None, int, int]]
) -> Trace:
    """Run the cover step on winners given as unit, party, own votes and votes of the unit."""
    winners = tuple(
        UnitResult(unit, party or "alone", party, votes) for unit, party, votes, _ in won
    )
    counts = {
        unit: {party or "alone": votes, "others": total - votes}
        for unit, party, votes, total in won
    }
    return run_protocol(
        [CoverUnitSeatsPerList(section="person", level_unit="seat", level="district")],
        {
            Fact("entitlement_per_list", dict, "Seats."): owed,
            MANDATES_UNIT: winners,
            HIERARCHIES: {"electoral": TREE},
            get_counts_fact("person", "seat", "option"): Counts("person", "seat", "option", counts),
        },
    )


def winners_of(trace: Trace, fact: str) -> list[UnitResult]:
    results = trace.get_fact(fact)
    assert isinstance(results, tuple)
    return list(results)


def test_winners_are_seated_by_their_share_as_far_as_the_list_covers_them() -> None:
    # 45 of 100 is a larger share than 400 of 1000, so north-2 goes before north-1
    trace = cover(
        {"red": {"north": 2, "south": 3}},
        [
            ("north-1", "red", 400, 1000),
            ("north-2", "red", 45, 100),
            ("north-3", "red", 50, 100),
            ("south-1", "red", 30, 100),
        ],
    )
    assert [w.unit for w in winners_of(trace, "mandates_unit")] == ["north-2", "north-3", "south-1"]
    assert [w.unit for w in winners_of(trace, "winners_without_seat")] == ["north-1"]
    assert trace.get_fact("seats_per_list") == {"red": {"north": 0, "south": 2}}
    assert trace.get_fact("seats_list") == {"red": 2}
    assert trace.get_fact("overhang") == {}


def test_an_independent_winner_is_seated_and_one_of_a_party_outside_is_not() -> None:
    trace = cover(
        {"red": {"north": 1}},
        [("north-1", None, 40, 100), ("north-2", "grey", 60, 100), ("south-1", "red", 60, 100)],
    )
    assert [w.unit for w in winners_of(trace, "mandates_unit")] == ["north-1"]
    # red has no list in the south, so nothing covers its winner there
    assert [w.party for w in winners_of(trace, "winners_without_seat")] == ["grey", "red"]
    assert trace.get_fact("seats_list") == {"red": 1}


def test_a_tie_for_the_last_covered_seat_stops_the_run() -> None:
    with pytest.raises(UnresolvedTieError, match="north-1.*north-2"):
        cover({"red": {"north": 1}}, [("north-1", "red", 50, 100), ("north-2", "red", 5, 10)])


def test_a_party_can_be_exempt_from_the_share() -> None:
    step = ApplyThreshold(
        share=Fraction(5, 100), section="list", level="land", exempt=("grey", "x")
    )
    counts = Counts("list", "land", "party", {"x": {"red": 94, "green": 5, "grey": 1}})
    trace = run_protocol([step], {get_counts_fact("list", "land", "party"): counts})
    kept = trace.get_fact("list per land and eligible party")
    assert isinstance(kept, Counts)
    assert set(kept.compute_column_totals()) == {"red", "green", "grey"}


@pytest.mark.parametrize(("keeps_party_seats", "left"), [(True, 7), (False, 9)])
def test_which_unit_seats_stand_outside_the_division(keeps_party_seats: bool, left: int) -> None:
    step = SetSeatsToApportion(section="list", level="land", keeps_party_seats=keeps_party_seats)
    winners = (
        UnitResult("a", "ada", None, 1),
        UnitResult("b", "bo", "grey", 1),
        UnitResult("c", "cy", "grey", 1),
        UnitResult("d", "di", "red", 1),
    )
    trace = run_protocol(
        [step],
        {
            Fact("size_chamber", int, "Seats."): 10,
            MANDATES_UNIT: winners,
            get_counts_fact("list", "land", "eligible party"): Counts(
                "list", "land", "eligible party", {"x": {"red": 90}}
            ),
        },
    )
    assert trace.get_fact("seats_to_apportion") == left


def divide_per_unit(sizes: dict[str, int], winners: tuple[UnitResult, ...] = ()) -> Trace:
    """Divide the seats of each district by the votes of ROWS in it."""
    return run_protocol(
        [
            SetChamberSizePerUnit(seats=tuple(sizes.items())),
            ApportionSeatsPerUnit(method=calc.compute_d_hondt, section="list", level="district"),
        ],
        {
            VOTES: Counts("list", "district", "eligible party", ROWS),
            MANDATES_UNIT: winners,
            HIERARCHIES: {"electoral": TREE},
        },
    )


def test_each_unit_divides_its_own_seats_by_its_own_votes() -> None:
    trace = divide_per_unit({"north": 3, "south": 4, "west": 2})
    assert trace.get_fact("size_chamber") == 9
    assert trace.get_fact("entitlement_per_list") == {
        "blue": {"north": 1, "south": 1, "west": 1},
        "red": {"north": 2, "south": 3, "west": 1},
    }
    assert trace.get_fact("entitlement") == {"blue": 3, "red": 6}


def test_a_seat_won_outside_the_division_is_taken_off_its_own_unit() -> None:
    alone = (UnitResult("south-1", "ada", None, 1),)
    trace = divide_per_unit({"north": 3, "south": 5, "west": 2}, alone)
    owed = trace.get_fact("entitlement_per_list")
    assert isinstance(owed, dict)
    # the south divides four seats, as without the winner it divided four of four
    assert (owed["red"]["south"], owed["blue"]["south"], owed["red"]["north"]) == (3, 1, 2)
    assert trace.get_fact("seats_to_apportion") == 9


def test_seats_for_a_unit_without_votes_and_a_tie_in_a_unit_stop_the_run() -> None:
    with pytest.raises(StepError, match="gives seats to"):
        divide_per_unit({"north": 3, "south": 4})
    with pytest.raises(UnresolvedTieError, match="'west'"):
        divide_per_unit({"north": 3, "south": 4, "west": 1})
