"""The examples that the papers print, with the numbers they print."""

from __future__ import annotations

from collections.abc import Callable
from fractions import Fraction

import pytest

from wahlwerk import calc

# Balinski.QuotaMethodApportionment.1975, Table I
STATES = [9061, 7179, 5259, 3319, 1182]


@pytest.mark.parametrize(
    ("method", "seats"),
    [
        (calc.compute_adams, [9, 7, 5, 3, 2]),
        (calc.compute_dean, [9, 7, 5, 4, 1]),
        (calc.compute_huntington_hill, [9, 7, 6, 3, 1]),
        (calc.compute_sainte_lague, [9, 8, 5, 3, 1]),
        (calc.compute_d_hondt, [10, 7, 5, 3, 1]),
        (calc.compute_largest_remainder, [9, 7, 5, 4, 1]),
    ],
)
def test_balinski_and_young_divide_26_seats(
    method: Callable[[list[int], int], object], seats: list[int]
) -> None:
    assert method(STATES, 26) == (seats, ())


def test_balinski_and_young_show_the_alabama_paradox() -> None:
    # D loses a seat when the house grows from 26 to 27
    assert calc.compute_largest_remainder(STATES, 27) == ([9, 8, 6, 3, 1], ())


@pytest.mark.parametrize(
    ("estate", "parts"),
    [
        (100, [Fraction(100, 3)] * 3),
        (200, [50, 75, 75]),
        (300, [50, 100, 150]),
    ],
)
def test_aumann_and_maschler_table_1(estate: int, parts: list[Fraction]) -> None:
    assert calc.compute_contested_garment([100, 200, 300], estate) == parts


def test_jones_and_mainwaring_appendix() -> None:
    assert calc.compute_nationalization([0, 0.10, 0.30, 0.40]) == Fraction("0.5625")


def test_golosov_60_15_15() -> None:
    # his coefficient of party regionalization is 0.5, the index is 1 less that
    assert calc.compute_nationalization_golosov([60, 15, 15]) == Fraction(1, 2)


@pytest.mark.parametrize("units", [2, 5, 16])
def test_only_golosov_reaches_zero_for_a_party_of_one_unit(units: int) -> None:
    shares = [40] + [0] * (units - 1)
    assert calc.compute_nationalization_golosov(shares) == 0
    assert calc.compute_nationalization(shares) == Fraction(1, units)


@pytest.mark.parametrize(
    ("votes", "needed", "decisive"),
    [
        ([2, 1, 1], 3, [3, 1, 1]),
        ([10, 9, 7, 3, 1, 1], 16, [16, 16, 16, 0, 0, 0]),
        # they print 17, 15, 15, 1, 1, 1 for these two, but their own equation 18 gives:
        ([10, 9, 7, 3, 2, 2], 17, [18, 14, 14, 2, 2, 2]),
        ([12, 9, 7, 3, 1, 1], 17, [18, 14, 14, 2, 2, 2]),
    ],
)
def test_alturki_and_rushdi_count_decisive_coalitions(
    votes: list[int], needed: int, decisive: list[int]
) -> None:
    # they count the decisive coalitions, the two functions divide this count
    others = 2 ** (len(votes) - 1)
    assert calc.compute_banzhaf_chance(votes, needed=needed) == [
        Fraction(count, others) for count in decisive
    ]
    assert calc.compute_banzhaf(votes, needed=needed) == [
        Fraction(count, sum(decisive)) for count in decisive
    ]
