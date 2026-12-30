"""Indices and divisor methods against published values and against counting by hand."""

from __future__ import annotations

import random
from collections.abc import Callable, Mapping
from fractions import Fraction
from itertools import permutations

import pytest

from wahlwerk import calc, indices

Method = Callable[[Mapping[str, int], int], tuple[dict[str, int], tuple[str, ...]]]

# the divisors as the methods are usually written down
DIVISORS: dict[Method, Callable[[int], Fraction]] = {
    calc.compute_d_hondt: lambda k: Fraction(k + 1),
    calc.compute_sainte_lague: lambda k: Fraction(2 * k + 1),
    calc.compute_modified_sainte_lague: lambda k: Fraction(2 * k + 1) if k else Fraction(14, 10),
    calc.compute_danish: lambda k: Fraction(3 * k + 1),
    calc.compute_imperiali: lambda k: Fraction(k + 2),
}


@pytest.mark.parametrize("method", DIVISORS, ids=lambda method: method.__name__)
def test_a_divisor_method_gives_seat_after_seat_to_the_highest_average(method: Method) -> None:
    draw = random.Random(method.__name__)
    for _ in range(100):
        votes = {name: draw.randint(1, 60) for name in "abcd"}
        seats = draw.randint(1, 20)
        held = dict.fromkeys(votes, 0)
        for _seat in range(seats):
            averages = {n: votes[n] / DIVISORS[method](held[n]) for n in votes}
            held[max(averages, key=lambda n: averages[n])] += 1
        result, tied = method(votes, seats)
        if tied:  # by hand the first name won the tie, the method leaves the seats open
            assert all(held[n] - result[n] in (0, 1) for n in votes)
            assert {n for n in votes if held[n] > result[n]} < set(tied)
        else:
            assert result == held


def test_huntington_hill_and_dean_favour_the_smaller_name_a_little_more() -> None:
    # The last of 8 seats is the seventh of a or the second of b. b gets it if a has fewer
    # votes per vote of b than the signposts of 6 and 1 seats have to each other:
    # Sainte-Lague 6.5 / 1.5 = 4.33, Huntington-Hill 4.58, Dean 4.85.
    split_a, split_b = {"a": 7, "b": 1}, {"a": 6, "b": 2}
    for votes_a, expected in (
        (430, (split_b, split_b, split_b)),
        (450, (split_a, split_b, split_b)),
        (470, (split_a, split_a, split_b)),
        (490, (split_a, split_a, split_a)),
    ):
        votes = {"a": votes_a, "b": 100}
        methods = (calc.compute_sainte_lague, calc.compute_huntington_hill, calc.compute_dean)
        assert tuple(method(votes, 8)[0] for method in methods) == expected


def test_adams_leaves_the_first_seats_open_if_there_are_fewer_than_names() -> None:
    assert calc.compute_adams({"a": 90, "b": 9, "c": 1}, 2) == (
        {"a": 0, "b": 0, "c": 0},
        ("a", "b", "c"),
    )


def test_claims_closer_than_a_float_can_tell_are_no_tie() -> None:
    assert calc.compute_d_hondt({"a": 10**17 + 1, "b": 10**17}, 1) == ({"a": 1, "b": 0}, ())


def test_gallagher_of_canada_2015() -> None:
    # reference value 0.12 from the test suite of votelib (github.com/simberaj/votelib)
    votes = {"lib": 6943276, "con": 5613614, "ndp": 3470350, "bq": 821144, "green": 602944}
    seats = {"lib": 184, "con": 99, "ndp": 44, "bq": 10, "green": 1, "other": 0}
    assert indices.compute_gallagher({**votes, "other": 91837}, seats) == pytest.approx(
        0.12, abs=1e-3
    )


def test_a_proportional_result_has_the_ideal_value() -> None:
    same = {"a": 7, "b": 5, "c": 3}
    for index in (
        indices.compute_loosemore_hanby,
        indices.compute_gallagher,
        indices.compute_rae,
        indices.compute_largest_deviation,
        indices.compute_sainte_lague_index,
    ):
        assert index(same, same) == 0
    assert indices.compute_d_hondt_index(same, same) == 1


def test_votes_and_seats_must_list_the_same_names() -> None:
    with pytest.raises(ValueError, match=r"only on one side: \['b'\]"):
        indices.compute_loosemore_hanby({"a": 2, "b": 1}, {"a": 1})
    with pytest.raises(ValueError, match="infinite"):
        indices.compute_d_hondt_index({"a": 2, "b": 0}, {"a": 1, "b": 1})


def test_shapley_shubik_of_the_un_security_council() -> None:
    # five members with a veto and ten others, nine votes needed; 421/2145 is the textbook value
    seats = {f"permanent-{n}": 7 for n in range(5)} | {f"elected-{n}": 1 for n in range(10)}
    index = indices.compute_shapley_shubik(seats, needed=39)
    assert index["permanent-0"] == Fraction(421, 2145)
    assert sum(index.values()) == 1


def test_shapley_shubik_against_every_order() -> None:
    seats, needed = {"a": 4, "b": 3, "c": 2, "d": 2, "e": 0}, 6
    decides = dict.fromkeys(seats, 0)
    orders = list(permutations(seats))
    for order in orders:
        held = 0
        for name in order:
            held += seats[name]
            if held >= needed:
                decides[name] += 1
                break
    index = indices.compute_shapley_shubik(seats, needed=needed)
    assert index == {name: Fraction(count, len(orders)) for name, count in decides.items()}
