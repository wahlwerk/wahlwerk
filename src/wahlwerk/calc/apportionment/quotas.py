"""Quota methods: whole parts of the votes first, then the largest remainders."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from fractions import Fraction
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

__all__ = ["compute_largest_remainder", "compute_majority_first", "compute_whole_seats"]


def _divide_by_quota(
    votes: Sequence[Fraction], seats: int, first: int | None = None
) -> tuple[list[int], list[int]]:
    """The seats per place and the places in a tie, see :func:`compute_largest_remainder`."""
    seats, total = index(seats), sum(votes)
    if seats < 0 or not total:
        raise ValueError(f"cannot divide {seats} seats among {total} votes")
    ideal = [count * seats / total for count in votes]
    result = [int(share) for share in ideal]  # the whole part
    remainder = [share - whole for share, whole in zip(ideal, result, strict=True)]
    left = seats - sum(result)
    if first is not None and left > 0:
        result[first] += 1
        left -= 1
    waiting = sorted(range(len(votes)), key=lambda place: remainder[place], reverse=True)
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
    votes: Mapping[Name, Number], seats: int, *, first: Name | None = None
) -> Seats[Name]: ...
@overload
def compute_largest_remainder(
    votes: Iterable[Number], seats: int, *, first: int | None = None
) -> SeatsByPlace: ...
def compute_largest_remainder(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int, *, first: Name | int | None = None
) -> Seats[Name] | SeatsByPlace:
    """Divide ``seats`` by the Hare quota and the largest remainders (Hare/Niemeyer).

    Each name gets the whole part of ``votes * seats / total``. The seats left go to the
    largest remainders, one each.

    Parameters
    ----------
    votes : mapping or iterable of numbers
        The votes per name, or in a list or array.
    seats : int
        The seats to divide.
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

    Examples
    --------
    >>> compute_largest_remainder({"a": 60, "b": 28, "c": 12}, 5)
    ({'a': 3, 'b': 1, 'c': 1}, ())
    >>> compute_largest_remainder({"a": 50, "b": 50}, 1)
    ({'a': 0, 'b': 0}, ('a', 'b'))
    """
    names, exact = split_names(votes)
    known: Sequence[object] = range(len(exact)) if names is None else names
    if first is not None and first not in known:
        raise ValueError(f"{first!r} is to take a seat first, but has no votes listed")
    place = None if first is None else known.index(first)
    return join_names(names, *_divide_by_quota(exact, seats, place))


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
