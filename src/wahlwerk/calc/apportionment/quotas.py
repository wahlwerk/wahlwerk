"""Quota methods: whole parts of the votes first, then the largest remainders."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from fractions import Fraction
from math import ceil
from operator import index
from typing import overload

from wahlwerk.calc.numbers import (
    Name,
    Number,
    Seats,
    SeatsByPlace,
    get_exact,
    join_names,
    split_names,
)

__all__ = [
    "Quota",
    "compute_droop_quota",
    "compute_hagenbach_bischoff_quota",
    "compute_hare_quota",
    "compute_imperiali_quota",
    "compute_largest_remainder",
    "compute_majority_first",
    "compute_modified_imperiali_quota",
    "compute_size_for_seats",
    "compute_whole_seats",
]

Quota = Callable[[Fraction, int], Number]
"""The votes one seat costs, from all votes and the number of seats."""


# ===========================================================
# The quotas
# ===========================================================
def compute_hare_quota(total: Number, seats: int) -> Fraction:
    """All votes over the seats: what a seat costs if every vote counts the same.

    >>> compute_hare_quota(100, 8)
    Fraction(25, 2)
    """
    return get_exact(total) / index(seats)


def compute_hagenbach_bischoff_quota(total: Number, seats: int) -> Fraction:
    """All votes over the seats and one more, not rounded.

    >>> compute_hagenbach_bischoff_quota(100, 7)
    Fraction(25, 2)
    """
    return get_exact(total) / (index(seats) + 1)


def compute_droop_quota(total: Number, seats: int) -> Fraction:
    """The smallest whole number of votes that no more names than seats can reach.

    It is the next whole number above the Hagenbach-Bischoff quota, so it needs counted
    votes. With percentages or shares it is too coarse.

    >>> compute_droop_quota(100, 7)
    Fraction(13, 1)
    >>> compute_droop_quota(100, 4)
    Fraction(21, 1)
    """
    return Fraction(int(compute_hagenbach_bischoff_quota(total, seats)) + 1)


def compute_imperiali_quota(total: Number, seats: int) -> Fraction:
    """All votes over the seats and two more. It can give more seats than there are.

    >>> compute_imperiali_quota(100, 8)
    Fraction(10, 1)
    """
    return get_exact(total) / (index(seats) + 2)


def compute_modified_imperiali_quota(total: Number, seats: int) -> Fraction:
    """All votes over the seats and three more. It can give more seats than there are.

    >>> compute_modified_imperiali_quota(100, 7)
    Fraction(10, 1)
    """
    return get_exact(total) / (index(seats) + 3)


# ===========================================================
# The methods
# ===========================================================


def _divide_by_quota(
    votes: Sequence[Fraction],
    seats: int,
    first: int | None = None,
    quota: Quota = compute_hare_quota,
) -> tuple[list[int], list[int]]:
    """The seats per place and the places in a tie, see :func:`compute_largest_remainder`."""
    seats, total = index(seats), sum(votes, Fraction(0))
    if seats < 0 or not total:
        raise ValueError(f"cannot divide {seats} seats among {total} votes")
    if not seats:
        return [0] * len(votes), []
    price = get_exact(quota(total, seats))
    if price <= 0:
        raise ValueError(f"a quota is a positive number of votes, got {price}")
    claims = [count / price for count in votes]
    result = [int(claim) for claim in claims]  # the whole part
    remainder = [claim - whole for claim, whole in zip(claims, result, strict=True)]
    left = seats - sum(result)
    if left < 0:
        raise ValueError(
            f"a quota of {float(price)} votes gives {sum(result)} seats, but there are {seats}; "
            "the rule that is followed has to say what happens then"
        )
    if first is not None and left > 0:
        result[first] += 1
        left -= 1
    # who has no votes waits for no seat
    waiting = [place for place, count in enumerate(votes) if count]
    if left > len(waiting):
        raise ValueError(
            f"a quota of {float(price)} votes leaves {left} seats for {len(waiting)} remainders"
        )
    waiting.sort(key=lambda place: remainder[place], reverse=True)
    if 0 < left < len(waiting) and remainder[waiting[left - 1]] == remainder[waiting[left]]:
        cut = remainder[waiting[left]]
        for place in waiting:  # those clearly above the cut have their seat
            if remainder[place] > cut:
                result[place] += 1
        return result, [place for place in waiting if remainder[place] == cut]
    for place in waiting[:left]:
        result[place] += 1
    return result, []


@overload
def compute_largest_remainder(
    votes: Mapping[Name, Number],
    seats: int,
    *,
    quota: Quota = compute_hare_quota,
    first: Name | None = None,
) -> Seats[Name]: ...
@overload
def compute_largest_remainder(
    votes: Iterable[Number],
    seats: int,
    *,
    quota: Quota = compute_hare_quota,
    first: int | None = None,
) -> SeatsByPlace: ...
def compute_largest_remainder(
    votes: Mapping[Name, Number] | Iterable[Number],
    seats: int,
    *,
    quota: Quota = compute_hare_quota,
    first: Name | int | None = None,
) -> Seats[Name] | SeatsByPlace:
    """Divide ``seats`` by a quota and the largest remainders.

    Each name gets the whole part of its votes over the quota. The seats left go to the
    largest remainders, one each. With the Hare quota this is the method of Hare/Niemeyer
    (Hamilton).

    Parameters
    ----------
    votes : mapping or iterable of numbers
        The votes per name, or in a list or array.
    seats : int
        The seats to divide.
    quota : callable
        What one seat costs: a function of all votes and the seats, such as
        :func:`compute_droop_quota` or one of your own. The Hare quota by default.
    first : optional
        A name (in a list: a place, counted from 0) that takes one of the seats left before
        any remainder is compared. The seats left after that go by the remainders of all
        names, this one included. A majority clause uses this.

    Returns
    -------
    seats : dict or list of int
        The seats per name, or in the order of the votes. Names in a tie have only the
        seats that are certain.
    tied : tuple
        The names or places with equal remainders at the cut, if the last seats cannot be given
        without a draw. Empty otherwise.

    Raises
    ------
    ValueError
        If the quota gives more seats than there are, which the quotas of Imperiali do at
        times, or leaves more seats than there are names with votes.

    Examples
    --------
    >>> compute_largest_remainder({"a": 60, "b": 28, "c": 12}, 5)
    ({'a': 3, 'b': 1, 'c': 1}, ())
    >>> compute_largest_remainder({"a": 50, "b": 50}, 1)
    ({'a': 0, 'b': 0}, ('a', 'b'))
    >>> compute_largest_remainder([60, 28, 12], 5, quota=compute_droop_quota)
    ([3, 1, 1], ())
    """
    names, exact = split_names(votes)
    known: Sequence[object] = range(len(exact)) if names is None else names
    if first is not None and first not in known:
        raise ValueError(f"{first!r} is to take a seat first, but has no votes listed")
    place = None if first is None else known.index(first)
    return join_names(names, *_divide_by_quota(exact, seats, place, quota))


@overload
def compute_majority_first(votes: Mapping[Name, Number], seats: int) -> Seats[Name]: ...
@overload
def compute_majority_first(votes: Iterable[Number], seats: int) -> SeatsByPlace: ...
def compute_majority_first(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int
) -> Seats[Name] | SeatsByPlace:
    """Largest remainder with a majority clause.

    A name with more than half of the votes that would be left with no more than half
    of the seats takes one of the remaining seats first. The total stays the same.

    >>> compute_majority_first({"a": 501, "b": 499}, 2)
    ({'a': 2, 'b': 0}, ())
    """
    names, exact = split_names(votes)
    result, tied = _divide_by_quota(exact, seats)
    for place, count in enumerate(exact):
        if 2 * count > sum(exact) and 2 * result[place] <= seats:
            result, tied = _divide_by_quota(exact, seats, place)
            break
    return join_names(names, result, tied)


def compute_whole_seats(part: Number, total: Number, seats: int) -> int:
    """The seats a part of the votes is certainly worth under the Hare quota.

    It is the whole part of ``part * seats / total``: what the part gets before any
    remainder is compared.

    >>> compute_whole_seats(5, 100, 83)
    4
    """
    if total <= 0:
        raise ValueError("compute_whole_seats needs a positive total")
    return int(get_exact(part) * index(seats) / get_exact(total))


def compute_size_for_seats(seats: int, part: Number, total: Number) -> int:
    """The size at which ``seats`` are what a part of the votes is worth.

    It is ``seats * total / part``, rounded to the nearest whole number. Exactly one half
    is rounded down.

    >>> compute_size_for_seats(53, 424054, 1188714)
    149
    >>> compute_size_for_seats(1, 2, 5)
    2
    """
    if part <= 0 or total <= 0:
        raise ValueError("compute_size_for_seats needs a positive part and a positive total")
    return ceil(index(seats) * get_exact(total) / get_exact(part) - Fraction(1, 2))
