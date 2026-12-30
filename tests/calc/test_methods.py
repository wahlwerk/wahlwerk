"""The quota method, the clauses, the claims and the checks, against counting by hand."""

from __future__ import annotations

import random
from fractions import Fraction
from itertools import combinations
from math import ceil, floor
from typing import Any

import numpy as np
import pytest

from wahlwerk import calc


def follow_every_order(votes: list[int], seats: int) -> set[tuple[int, ...]]:
    """The quota method written down as it is defined, every order of a tie followed."""
    reached = {(0,) * len(votes)}
    for size in range(1, seats + 1):
        following = set()
        for held in reached:
            open_places = [
                p for p, v in enumerate(votes) if held[p] < ceil(Fraction(v * size, sum(votes)))
            ]
            best = max(Fraction(votes[p], held[p] + 1) for p in open_places)
            for p in open_places:
                if Fraction(votes[p], held[p] + 1) == best:
                    following.add(tuple(h + (q == p) for q, h in enumerate(held)))
        reached = following
    return reached


def test_the_quota_method_against_every_order() -> None:
    chance = random.Random(7)
    ties = 0
    for _ in range(200):
        votes = [chance.randint(1, 12) for _ in range(chance.randint(2, 5))]
        seats = chance.randint(1, 12)
        given, tied = calc.compute_quota_method(votes, seats)
        ends = follow_every_order(votes, seats)
        columns = list(zip(*ends, strict=True))
        assert given == [min(column) for column in columns], (votes, seats)
        assert list(tied) == [p for p, column in enumerate(columns) if len(set(column)) > 1]
        # nobody in a tie is more than one seat apart, so a lot can settle it
        assert all(max(column) - min(column) <= 1 for column in columns)
        assert all(not calc.compute_outside_quota(votes, end) for end in ends)
        ties += bool(tied)
    assert ties > 20  # the case with a tie was tested


def test_the_quota_method_never_takes_a_seat_when_the_chamber_grows() -> None:
    votes = [27744, 25178, 19951, 14610, 9225, 3292]
    before = [0] * len(votes)
    for seats in range(1, 60):
        after, tied = calc.compute_quota_method(votes, seats)
        assert not tied and sum(after) == seats
        assert calc.compute_losers(before, after) == ()
        before = after


def test_many_equal_names_do_not_make_the_quota_method_slow() -> None:
    assert calc.compute_quota_method([1] * 40, 60) == ([1] * 40, tuple(range(40)))


@pytest.mark.parametrize(
    "quota",
    [
        calc.compute_hare_quota,
        calc.compute_droop_quota,
        calc.compute_hagenbach_bischoff_quota,
        calc.compute_imperiali_quota,
        calc.compute_modified_imperiali_quota,
    ],
)
def test_a_quota_gives_every_seat_or_says_why_not(quota: calc.Quota) -> None:
    chance = random.Random(3)
    refused = 0
    for _ in range(300):
        votes = [chance.randint(0, 500) for _ in range(6)]
        seats = chance.randint(1, 30)
        try:
            given, tied = calc.compute_largest_remainder(votes, seats, quota=quota)
        except ValueError as error:
            assert "seats" in str(error)
            refused += 1
            continue
        price = quota(Fraction(sum(votes)), seats)
        assert all(
            held in (v // price, v // price + 1) for v, held in zip(votes, given, strict=True)
        )
        assert sum(given) == seats if not tied else sum(given) < seats < sum(given) + len(tied)
        assert all(held == 0 for v, held in zip(votes, given, strict=True) if not v)
    if quota is calc.compute_hare_quota:
        assert refused == 0
    assert refused < 200


def test_the_droop_quota_is_the_smallest_that_no_more_names_than_seats_can_reach() -> None:
    for total in range(1, 60):
        for seats in range(1, 8):
            droop = calc.compute_droop_quota(total, seats)
            assert droop * (seats + 1) > total >= (droop - 1) * (seats + 1)


def test_a_quota_may_be_any_function_and_must_be_positive() -> None:
    assert calc.compute_largest_remainder([60, 28, 12], 4, quota=lambda votes, seats: 25) == (
        [2, 1, 1],
        (),
    )
    with pytest.raises(ValueError, match="positive"):
        calc.compute_largest_remainder([1, 2], 1, quota=lambda votes, seats: 0)
    with pytest.raises(ValueError, match="leaves 7 seats for 2 remainders"):
        calc.compute_largest_remainder([2, 1], 7, quota=lambda votes, seats: 100)


def test_divisors_of_your_own_give_the_known_methods() -> None:
    votes = [6321, 2212, 1003, 501]
    assert calc.compute_by_divisors(votes, 21, get_divisor=lambda k: k + 1) == calc.compute_d_hondt(
        votes, 21
    )
    assert calc.compute_by_divisors(votes, 21, get_divisor=lambda k: 2**k) == calc.compute_macau(
        votes, 21
    )
    with pytest.raises(ValueError, match="must not fall"):
        calc.compute_by_divisors(votes, 3, get_divisor=lambda k: 5 - k)


def test_a_minimum_is_what_divisors_starting_from_it_give() -> None:
    chance = random.Random(11)
    for _ in range(100):
        votes = chance.sample(range(1, 5000), 6)
        seats = chance.randint(12, 60)
        held = [2] * 6
        for _ in range(seats - 12):  # seat by seat, from the minimum on
            claims = [Fraction(v, h + 1) for v, h in zip(votes, held, strict=True)]
            if claims.count(max(claims)) > 1:
                break
            held[claims.index(max(claims))] += 1
        else:
            assert calc.compute_with_minimum(
                votes, seats, method=calc.compute_d_hondt, minimum=2
            ) == (held, ())


def test_a_minimum_holds_for_a_name_without_votes_and_needs_enough_seats() -> None:
    method = calc.compute_largest_remainder
    assert calc.compute_with_minimum({"a": 9, "b": 0}, 5, method=method) == ({"a": 4, "b": 1}, ())
    with pytest.raises(ValueError, match="1 seats cannot give 1 to each of 2 names"):
        calc.compute_with_minimum([9, 1], 1, method=method)


def test_a_bonus_changes_nothing_for_a_name_that_has_it_already() -> None:
    votes, method = {"a": 70, "b": 20, "c": 10}, calc.compute_d_hondt
    assert calc.compute_with_bonus(votes, 10, method=method, bonus=6) == method(votes, 10)
    with pytest.raises(ValueError, match="no clear holder"):
        calc.compute_with_bonus([40, 40, 20], 10, method=method, bonus=6)
    with pytest.raises(ValueError, match="between 0 and all 10 seats"):
        calc.compute_with_bonus(votes, 10, method=method, bonus=11)


def test_every_pair_divides_its_part_like_a_contested_garment() -> None:
    # the rule for many is the one that agrees with the rule for two in every pair
    claims = [Fraction(70), Fraction(110), Fraction(240), Fraction(300)]
    for amount in range(0, 721, 30):
        parts = calc.compute_contested_garment(claims, amount)
        assert sum(parts) == amount
        for a, b in combinations(range(4), 2):
            shared = parts[a] + parts[b]
            alone_a, alone_b = (
                max(shared - claims[b], Fraction(0)),
                max(shared - claims[a], Fraction(0)),
            )
            assert parts[a] == alone_a + (shared - alone_a - alone_b) / 2
    with pytest.raises(ValueError, match="cannot divide"):
        calc.compute_contested_garment(claims, 721)


def test_banzhaf_against_every_coalition() -> None:
    seats, needed = {"a": 4, "b": 3, "c": 2, "d": 2, "e": 0}, 6
    decisive = dict.fromkeys(seats, 0)
    for size in range(1, len(seats) + 1):
        for coalition in combinations(seats, size):
            held = sum(seats[name] for name in coalition)
            for name in coalition:
                decisive[name] += held >= needed > held - seats[name]
    total = sum(decisive.values())
    assert calc.compute_banzhaf(seats, needed=needed) == {
        name: Fraction(count, total) for name, count in decisive.items()
    }
    assert calc.compute_banzhaf_chance(seats, needed=needed) == {
        name: Fraction(count, 16) for name, count in decisive.items()
    }


def test_the_new_functions_take_arrays_and_iterators() -> None:
    votes, seats = np.array([50.5, 29.5, 20.0]), np.array([5, 3, 2])
    ten: Any = np.int64(10)
    assert calc.compute_quota_method(votes, ten) == ([5, 3, 2], ())
    assert calc.compute_ideal_seats(votes, ten)[2] == 2
    assert calc.compute_advantages(iter(votes), iter(seats))[2] == 1
    assert calc.compute_votes_per_seat(iter(votes), iter(seats))[2] == 10
    assert calc.compute_outside_quota(votes, seats) == ()
    assert calc.compute_entropy(votes) == pytest.approx(calc.compute_renyi(votes, 1.0))
    assert calc.compute_effective_number_of_order(votes, 0) == pytest.approx(3)


def test_the_ideal_seats_lie_around_the_seats_within_the_quota() -> None:
    votes, seats = [61, 27, 12], [6, 3, 1]
    assert calc.compute_outside_quota(votes, seats) == ()
    for held, ideal in zip(seats, calc.compute_ideal_seats(votes, 10), strict=True):
        assert floor(ideal) <= held <= ceil(ideal)


def test_a_party_in_one_unit_only_and_one_spread_evenly() -> None:
    assert calc.compute_nationalization_golosov([1, 0, 0]) == 0
    assert calc.compute_nationalization([1, 0, 0]) == Fraction(1, 3)
    for compute_score in (calc.compute_nationalization, calc.compute_nationalization_golosov):
        assert compute_score([0.2, 0.2, 0.2]) == 1
    with pytest.raises(ValueError, match="same parties"):
        calc.compute_system_nationalization([{"a": 1}, {"b": 1}])


def test_counts_of_different_names_are_refused() -> None:
    with pytest.raises(ValueError, match="same names"):
        calc.compute_losers({"a": 1}, {"b": 1})
    with pytest.raises(ValueError, match="one length"):
        calc.compute_outside_quota([1, 2], [1])
    with pytest.raises(ValueError, match="two largest"):
        calc.compute_concentration([5])
    with pytest.raises(ValueError, match="no slope"):
        calc.compute_cox_shugart([5, 5], [1, 2])
