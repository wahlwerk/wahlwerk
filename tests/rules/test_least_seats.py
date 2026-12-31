"""Seats per unit by a count, a threshold in each unit, and a chamber raised until every
party has the seats it has a claim to. On invented counts."""

from __future__ import annotations

from fractions import Fraction

import pytest

from wahlwerk import calc
from wahlwerk.engine import run_protocol
from wahlwerk.errors import StepError
from wahlwerk.model import Counts, Hierarchy, ListsPerUnit, Tally, TallyRow, UnitResult
from wahlwerk.rules import (
    ENTITLEMENT,
    ENTITLEMENT_PER_LIST,
    HELD_PER_LIST,
    HIERARCHIES,
    LISTS,
    MANDATES_UNIT,
    SEATS_LEAST,
    SEATS_TO_APPORTION,
    SIZE_CHAMBER,
    SIZE_PER_UNIT,
    TALLY,
    ApplyThresholdPerUnit,
    ApportionSeatsPerUnit,
    ApportionSeatsToUnits,
    ApportionToLists,
    RaiseUntilLeastSeats,
    SetLeastSeatsPerList,
    get_counts_fact,
)
from wahlwerk.trace import Trace

VOTES = get_counts_fact("list", "district", "eligible party")
ALL_VOTES = get_counts_fact("list", "district", "party")
ROWS = {
    "north": {"red": 600, "blue": 310},
    "south": {"red": 300, "blue": 110},
    "west": {"red": 100, "blue": 90},
}
PEOPLE = {"north": 500, "south": 300, "west": 200}
TREE = Hierarchy(
    "electoral",
    {
        "land": ("country", None),
        **{name: ("district", "land") for name in ROWS},
        **{f"{name}-{n}": ("seat", name) for name in ROWS for n in range(1, 7)},
    },
)
# the first division of ten seats: five, three and two per district
FIRST = {"blue": {"north": 2, "south": 1, "west": 1}, "red": {"north": 3, "south": 2, "west": 1}}


def win(party: str, district: str, number: int) -> tuple[UnitResult, ...]:
    """The first ``number`` seats of a district, won by one party."""
    return tuple(UnitResult(f"{district}-{n}", "ada", party, 1) for n in range(1, number + 1))


def test_seats_go_to_the_units_by_a_count_that_is_not_a_vote() -> None:
    tally = Tally(
        TallyRow(unit, "people", None, None, None, count) for unit, count in PEOPLE.items()
    )
    step = ApportionSeatsToUnits(method=calc.compute_sainte_lague, kind="people", level="district")
    given = {TALLY: tally, HIERARCHIES: {"electoral": TREE}, SIZE_CHAMBER: 10}
    assert run_protocol([step], given).get_fact("size_per_unit") == {
        "north": 5,
        "south": 3,
        "west": 2,
    }
    other = ApportionSeatsToUnits(method=calc.compute_sainte_lague, kind="cars", level="district")
    with pytest.raises(StepError, match="no count of kind 'cars'"):
        run_protocol([other], given)


def test_each_unit_divides_the_seats_it_got() -> None:
    step = ApportionSeatsPerUnit(method=calc.compute_sainte_lague, section="list", level="district")
    trace = run_protocol(
        [step],
        {
            VOTES: Counts("list", "district", "eligible party", ROWS),
            SIZE_PER_UNIT: {"north": 5, "south": 3, "west": 2},
            MANDATES_UNIT: (),
            HIERARCHIES: {"electoral": TREE},
        },
    )
    assert trace.get_fact("entitlement_per_list") == FIRST


def set_least(winners: tuple[UnitResult, ...], *, takes_mean: bool = False) -> Trace:
    """What each list and each party is sure of after the first division."""
    return run_protocol(
        [SetLeastSeatsPerList(level="district", takes_mean=takes_mean)],
        {
            ENTITLEMENT_PER_LIST: FIRST,
            MANDATES_UNIT: winners,
            HIERARCHIES: {"electoral": TREE},
        },
    )


def test_a_party_has_a_claim_to_the_larger_number_of_each_list() -> None:
    trace = set_least((*win("red", "north", 4), *win("blue", "west", 1)))
    # red: four won where three were owed, and the two and the one of its other lists
    assert trace.get_fact("seats_least") == {"blue": 4, "red": 7}
    assert trace.get_fact("held_per_list") == {
        "blue": {"north": 0, "south": 0, "west": 1},
        "red": {"north": 4, "south": 0, "west": 0},
    }


def test_with_the_mean_a_list_is_sure_of_half_of_what_it_was_owed() -> None:
    trace = set_least((*win("red", "north", 4), *win("blue", "west", 1)), takes_mean=True)
    # red in the north: four won; in the south: the mean of none and two; in the west: of
    # none and one, rounded up
    assert trace.get_fact("held_per_list") == {
        "blue": {"north": 1, "south": 1, "west": 1},
        "red": {"north": 4, "south": 1, "west": 1},
    }
    assert trace.get_fact("seats_least") == {"blue": 3, "red": 6}


def raise_seats(least: dict[str, int], *, number_ignored: int = 0) -> Trace:
    """Raise ten seats, of which the first division owed red six and blue four."""
    step = RaiseUntilLeastSeats(
        method=calc.compute_sainte_lague,
        section="list",
        level="district",
        number_ignored=number_ignored,
    )
    return run_protocol(
        [step],
        {
            VOTES: Counts("list", "district", "eligible party", ROWS),
            SEATS_TO_APPORTION: 10,
            SIZE_CHAMBER: 10,
            ENTITLEMENT: {"blue": 4, "red": 6},
            SEATS_LEAST: least,
        },
    )


def test_the_chamber_grows_until_no_party_is_owed_less_than_before() -> None:
    # ten seats by all votes give red seven and blue three, one fewer than blue was owed
    trace = raise_seats({"blue": 4, "red": 7})
    assert trace.get_fact("entitlement") == {"blue": 4, "red": 7}
    assert (trace.get_fact("seats_to_apportion"), trace.get_fact("size_chamber")) == (11, 11)


def test_the_chamber_grows_until_the_unit_seats_are_covered() -> None:
    trace = raise_seats({"blue": 4, "red": 8})
    assert trace.get_fact("entitlement") == {"blue": 4, "red": 8}
    assert trace.get_fact("size_chamber") == 12


def test_seats_that_are_ignored_stay_overhang() -> None:
    trace = raise_seats({"blue": 4, "red": 8}, number_ignored=1)
    assert trace.get_fact("entitlement") == {"blue": 4, "red": 7}
    assert trace.get_fact("size_chamber") == 11


def test_a_claim_without_votes_stops_the_run() -> None:
    with pytest.raises(StepError, match="'green'.* no votes"):
        raise_seats({"blue": 4, "red": 7, "green": 1})


def divide_among_lists(
    held: dict[str, dict[str | None, int]],
    *,
    allows_short: bool,
    before: dict[str, dict[str | None, int]] | None = None,
) -> Trace:
    """Divide three seats of green, which has votes in the north only, and eight of red.

    ``before`` is what an earlier division gave the lists; without it, it gave them nothing.
    """
    step = ApportionToLists(
        method=calc.compute_sainte_lague,
        section="list",
        level="district",
        keeps_held=True,
        allows_short=allows_short,
    )
    rows = {**ROWS, "north": {**ROWS["north"], "green": 200}}
    return run_protocol(
        [step],
        {
            VOTES: Counts("list", "district", "eligible party", rows),
            ENTITLEMENT: {"green": 3, "red": 8},
            LISTS: (ListsPerUnit(level="district", parties=frozenset({"green", "red"})),),
            HELD_PER_LIST: held,
            ENTITLEMENT_PER_LIST: before or {},
        },
    )


def test_a_single_list_may_hold_more_than_its_party_has() -> None:
    held: dict[str, dict[str | None, int]] = {"green": {"north": 5}, "red": {"north": 5}}
    trace = divide_among_lists(held, allows_short=True)
    owed = trace.get_fact("entitlement_per_list")
    assert isinstance(owed, dict)
    assert owed["green"] == {"north": 3}
    assert owed["red"] == {"north": 5, "south": 2, "west": 1}
    with pytest.raises(StepError, match="'green' has 3 seats, and its lists hold 5"):
        divide_among_lists(held, allows_short=False)


def test_of_several_lists_the_one_with_the_fewest_votes_per_seat_falls_short() -> None:
    held: dict[str, dict[str | None, int]] = {
        "green": {"north": 1},
        "red": {"north": 4, "south": 3, "west": 2},
    }
    # red has eight seats and its lists hold nine; north and west hold more than they were given
    before: dict[str, dict[str | None, int]] = {"red": {"north": 3, "south": 3, "west": 1}}
    trace = divide_among_lists(held, allows_short=True, before=before)
    owed = trace.get_fact("entitlement_per_list")
    assert isinstance(owed, dict)
    votes = ROWS
    claims = {
        unit: Fraction(votes[unit]["red"] * 2, 2 * held["red"][unit] - 1)
        for unit in ("north", "west")
    }
    last = min(claims, key=lambda unit: claims[unit])
    assert owed["red"] == {unit: seats - (unit == last) for unit, seats in held["red"].items()}


def test_lists_that_hold_no_more_than_they_were_given_cannot_fall_short() -> None:
    held: dict[str, dict[str | None, int]] = {"green": {"north": 1}, "red": {"north": 9}}
    before: dict[str, dict[str | None, int]] = {"red": {"north": 9}}
    with pytest.raises(StepError, match="'red' has 8 seats, and its lists hold 9"):
        divide_among_lists(held, allows_short=True, before=before)


def apply_threshold(winners: tuple[UnitResult, ...], number_unit_seats: int | None) -> Counts:
    """Ask 5 % in each district of a vote in which grey is small in the north."""
    rows = {
        "north": {"red": 600, "blue": 310, "grey": 20},
        "south": {"red": 300, "blue": 110, "grey": 40},
    }
    step = ApplyThresholdPerUnit(
        share=Fraction(5, 100),
        section="list",
        level="district",
        number_unit_seats=number_unit_seats,
    )
    trace = run_protocol(
        [step],
        {
            ALL_VOTES: Counts("list", "district", "party", rows),
            MANDATES_UNIT: winners,
            HIERARCHIES: {"electoral": TREE},
        },
    )
    counts = trace.get_fact(VOTES.name)
    assert isinstance(counts, Counts)
    return counts


def test_a_party_takes_part_only_where_it_reaches_the_share() -> None:
    counts = apply_threshold((), None)
    assert counts.rows == {
        "north": {"red": 600, "blue": 310},
        "south": {"red": 300, "blue": 110, "grey": 40},
    }


def test_a_unit_seat_does_in_place_of_the_share_in_its_own_unit() -> None:
    counts = apply_threshold(win("grey", "north", 1), 1)
    assert "grey" in counts.rows["north"]
    assert "grey" not in apply_threshold(win("grey", "south", 1), 1).rows["north"]
