"""Divisor methods against dividing seat by seat, by hand."""

from __future__ import annotations

import random
from collections.abc import Callable, Mapping
from fractions import Fraction

import pytest

from wahlwerk import calc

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
