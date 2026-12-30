"""The calculations take names or lists and any kind of number, and stay exact."""

from __future__ import annotations

import ast
import sys
from decimal import Decimal
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from wahlwerk import calc

VOTES = [47, 16, 15, 6]
FORMS: dict[str, Any] = {
    "list": VOTES,
    "tuple of floats": tuple(float(count) for count in VOTES),
    "fractions": [Fraction(count, 7) for count in VOTES],
    "decimals": [Decimal(count) / 8 for count in VOTES],
    "a mix": [47, 16.0, Fraction(15), Decimal(6)],
    "array of whole numbers": np.array(VOTES),
    "array of small whole numbers": np.array(VOTES, dtype=np.uint8),
    "array of floats": np.array(VOTES) / 4,
    "array of short floats": np.array(VOTES, dtype=np.float32),
    "values made one by one": (count for count in VOTES),
}


@pytest.mark.parametrize("form", FORMS)
def test_the_seats_do_not_depend_on_the_kind_of_number(form: str) -> None:
    votes = list(FORMS[form]) if form == "values made one by one" else FORMS[form]
    for method in (calc.compute_d_hondt, calc.compute_dean, calc.compute_largest_remainder):
        expected, _ = method(dict(zip("abcd", VOTES, strict=True)), 10)
        assert method(votes, 10) == (list(expected.values()), ())
    assert calc.compute_leaders(votes) == (0,)
    assert calc.compute_effective_number(votes) == calc.compute_effective_number(VOTES)


def test_the_number_of_seats_is_a_whole_number() -> None:
    # 60 votes times 100 seats do not fit into the smallest whole number of NumPy
    small: Any = np.int8(100)
    for method in (calc.compute_sainte_lague, calc.compute_largest_remainder):
        assert method(np.array([60, 40], dtype=np.int8), small) == ([60, 40], ())
        with pytest.raises(TypeError, match="integer"):
            method([60, 40], 2.5)  # type: ignore[call-overload]


def test_an_iterator_is_read_once() -> None:
    assert calc.compute_majority_first(iter([51, 30, 19]), 9) == ([5, 2, 2], ())


def test_a_name_may_be_anything_a_dict_takes() -> None:
    assert calc.compute_d_hondt({1: 60, ("b", 2): 40}, 5) == ({1: 3, ("b", 2): 2}, ())
    assert calc.compute_largest_remainder([50, 50], 1, first=1) == ([0, 1], ())


@pytest.mark.parametrize("share", [0.05, np.float64(0.05), Decimal("0.05"), Fraction(1, 20)])
def test_a_float_is_the_decimal_it_is_written_as(share: Any) -> None:
    # as the computer stores it, 0.05 is a little more, and exactly 5 of 100 would fail
    assert Fraction(0.05) > Fraction(1, 20)
    assert calc.compute_passing_share([95, 5], share) == (0, 1)
    assert calc.compute_share_needed(100, share) == 5
    assert calc.compute_majority_needed(100, share) == 6


def test_a_tie_between_floats_is_a_tie() -> None:
    # the third seat: 0.3 over 3 against 0.1, which are not equal when divided as floats
    assert 0.3 / 3 != 0.1
    assert calc.compute_d_hondt([0.3, 0.1], 3) == ([2, 0], (0, 1))


def test_seats_come_back_as_an_array_can_take_them() -> None:
    seats, _ = calc.compute_sainte_lague(np.array(VOTES), 10)
    assert np.array(seats).sum() == 10
    assert calc.compute_gallagher(np.array(VOTES), np.array(seats)) == pytest.approx(
        calc.compute_gallagher(VOTES, seats)
    )
    assert calc.compute_shapley_shubik(np.array([50, 49, 1]))[0] == Fraction(2, 3)


@pytest.mark.parametrize(
    ("votes", "message"),
    [
        ([], "at least one number"),
        ([5, float("nan")], "finite number, got nan"),
        ([5, float("inf")], "finite number, got inf"),
        ([5, None], "finite number, got None"),
        (np.array([[1, 2], [3, 4]]), "finite number"),
        ([5, -1], "never negative, got -1.0 for 'place 1'"),
        ({"a": 5, "b": -1}, "never negative, got -1.0 for 'b'"),
        ([0, 0], "cannot divide"),
    ],
)
def test_what_is_no_count_is_refused(votes: Any, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        calc.compute_d_hondt(votes, 5)


def test_votes_and_seats_must_have_the_same_form() -> None:
    with pytest.raises(ValueError, match="both by name or both as a list"):
        calc.compute_rae({"a": 1}, [1])
    with pytest.raises(ValueError, match="same length, got 2 and 1"):
        calc.compute_rae([1, 2], [1])


def test_the_package_needs_nothing_else_of_wahlwerk() -> None:
    folder = Path(calc.__file__).parent
    imported = set()
    for path in folder.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                imported.add(str(node.module))
            elif isinstance(node, ast.Import):
                imported |= {alias.name for alias in node.names}
    other = {name for name in imported if not name.startswith("wahlwerk.calc")}
    assert {name.split(".")[0] for name in other} <= set(sys.stdlib_module_names)


def test_a_minimal_majority_needs_each_of_its_members() -> None:
    seats = {"a": 34, "b": 29, "c": 17, "d": 12, "e": 5, "f": 5, "g": 0}
    needed = calc.compute_majority_needed(sum(seats.values()))
    found = calc.compute_minimal_majorities(seats, needed)
    # against every group there is
    groups = [
        group
        for size in range(1, len(seats) + 1)
        for group in combinations(seats, size)
        if sum(seats[name] for name in group) >= needed
        and all(sum(seats[name] for name in group) - seats[one] < needed for one in group)
    ]
    assert sorted(map(sorted, found)) == sorted(map(sorted, groups))
    totals = [sum(seats[name] for name in group) for group in found]
    assert totals == sorted(totals)
    with pytest.raises(ValueError, match="at least one vote"):
        calc.compute_minimal_majorities(seats, 0)
