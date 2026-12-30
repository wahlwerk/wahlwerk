"""Indices against published values and against counting by hand."""

from __future__ import annotations

from fractions import Fraction
from itertools import permutations

import pytest

from wahlwerk import calc


def test_gallagher_of_canada_2015() -> None:
    # reference value 0.12 from the test suite of votelib (github.com/simberaj/votelib)
    votes = {"lib": 6943276, "con": 5613614, "ndp": 3470350, "bq": 821144, "green": 602944}
    seats = {"lib": 184, "con": 99, "ndp": 44, "bq": 10, "green": 1, "other": 0}
    assert calc.compute_gallagher({**votes, "other": 91837}, seats) == pytest.approx(0.12, abs=1e-3)


def test_a_proportional_result_has_the_ideal_value() -> None:
    same = {"a": 7, "b": 5, "c": 3}
    for index in (
        calc.compute_loosemore_hanby,
        calc.compute_gallagher,
        calc.compute_rae,
        calc.compute_largest_deviation,
        calc.compute_sainte_lague_index,
    ):
        assert index(same, same) == 0
    assert calc.compute_d_hondt_index(same, same) == 1


def test_votes_and_seats_must_list_the_same_names() -> None:
    with pytest.raises(ValueError, match=r"only on one side: \['b'\]"):
        calc.compute_loosemore_hanby({"a": 2, "b": 1}, {"a": 1})
    with pytest.raises(ValueError, match="infinite"):
        calc.compute_d_hondt_index({"a": 2, "b": 0}, {"a": 1, "b": 1})


def test_shapley_shubik_of_the_un_security_council() -> None:
    # five members with a veto and ten others, nine votes needed; 421/2145 is the textbook value
    seats = {f"permanent-{n}": 7 for n in range(5)} | {f"elected-{n}": 1 for n in range(10)}
    index = calc.compute_shapley_shubik(seats, needed=39)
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
    index = calc.compute_shapley_shubik(seats, needed=needed)
    assert index == {name: Fraction(count, len(orders)) for name, count in decides.items()}
