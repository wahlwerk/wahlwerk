"""Clauses that change what a method gives: a minimum for each, a bonus for the largest."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from fractions import Fraction
from operator import index
from typing import overload

from wahlwerk.calc.numbers import (
    MethodByPlace,
    Name,
    Number,
    Seats,
    SeatsByPlace,
    join_names,
    split_names,
)

__all__ = ["compute_with_bonus", "compute_with_minimum"]


def _divide_among(
    places: list[int], votes: list[Fraction], seats: int, method: MethodByPlace, fixed: list[int]
) -> tuple[list[int], list[int]]:
    """Divide ``seats`` among ``places``; the other places keep what is ``fixed``."""
    result = list(fixed)
    if not places or not seats:
        return result, []
    given, tied = method([votes[place] for place in places], seats)
    for place, count in zip(places, given, strict=True):
        result[place] = count
    return result, [places[number] for number in tied]


@overload
def compute_with_minimum(
    votes: Mapping[Name, Number], seats: int, *, method: MethodByPlace, minimum: int = 1
) -> Seats[Name]: ...
@overload
def compute_with_minimum(
    votes: Iterable[Number], seats: int, *, method: MethodByPlace, minimum: int = 1
) -> SeatsByPlace: ...
def compute_with_minimum(
    votes: Mapping[Name, Number] | Iterable[Number],
    seats: int,
    *,
    method: MethodByPlace,
    minimum: int = 1,
) -> Seats[Name] | SeatsByPlace:
    """Divide ``seats`` by ``method``, but give every name at least ``minimum``.

    Whoever would get less has the minimum. The seats left are divided again among the
    others, until nobody is below it.

    Parameters
    ----------
    votes : mapping or iterable of numbers
        The votes per name, or in a list or array.
    seats : int
        The seats to divide, the minimum included.
    method : callable
        A method that divides seats among votes in a list, such as
        :func:`wahlwerk.calc.compute_d_hondt`.
    minimum : int
        The least seats of every name, also of one without votes.

    Returns
    -------
    seats : dict or list of int
        The seats per name, or in the order of the votes.
    tied : tuple
        The names or places in a tie of the last division.

    Raises
    ------
    ValueError
        If there are fewer seats than the minimum of all names takes.

    Examples
    --------
    >>> from wahlwerk.calc import compute_d_hondt
    >>> compute_with_minimum({"a": 90, "b": 9, "c": 1}, 10, method=compute_d_hondt)
    ({'a': 8, 'b': 1, 'c': 1}, ())
    """
    names, exact = split_names(votes)
    seats, minimum = index(seats), index(minimum)
    if minimum < 0 or minimum * len(exact) > seats:
        raise ValueError(f"{seats} seats cannot give {minimum} to each of {len(exact)} names")
    free = list(range(len(exact)))
    while True:
        left = seats - minimum * (len(exact) - len(free))
        result, tied = _divide_among(free, exact, left, method, [minimum] * len(exact))
        below = [place for place in free if result[place] < minimum]
        if not below:
            return join_names(names, result, tied)
        free = [place for place in free if place not in below]


@overload
def compute_with_bonus(
    votes: Mapping[Name, Number], seats: int, *, method: MethodByPlace, bonus: int
) -> Seats[Name]: ...
@overload
def compute_with_bonus(
    votes: Iterable[Number], seats: int, *, method: MethodByPlace, bonus: int
) -> SeatsByPlace: ...
def compute_with_bonus(
    votes: Mapping[Name, Number] | Iterable[Number],
    seats: int,
    *,
    method: MethodByPlace,
    bonus: int,
) -> Seats[Name] | SeatsByPlace:
    """Divide ``seats`` by ``method``, but give the largest name at least ``bonus``.

    If the largest name would get less, it has ``bonus`` seats and the others divide the
    rest among themselves.

    Parameters
    ----------
    votes : mapping or iterable of numbers
        The votes per name, or in a list or array.
    seats : int
        The seats to divide, the bonus included.
    method : callable
        A method that divides seats among votes in a list, such as
        :func:`wahlwerk.calc.compute_d_hondt`.
    bonus : int
        The least seats of the largest name.

    Returns
    -------
    seats : dict or list of int
        The seats per name, or in the order of the votes.
    tied : tuple
        The names or places in a tie.

    Raises
    ------
    ValueError
        If the bonus is negative or larger than the chamber, or if two names have the most
        votes: who of them gets the bonus is then not a question of numbers.

    Examples
    --------
    >>> from wahlwerk.calc import compute_d_hondt
    >>> compute_with_bonus({"a": 40, "b": 35, "c": 25}, 10, method=compute_d_hondt, bonus=6)
    ({'a': 6, 'b': 2, 'c': 2}, ())
    """
    names, exact = split_names(votes)
    seats, bonus = index(seats), index(bonus)
    if not 0 <= bonus <= seats:
        raise ValueError(f"a bonus lies between 0 and all {seats} seats, got {bonus}")
    everyone = list(range(len(exact)))
    result, tied = _divide_among(everyone, exact, seats, method, [0] * len(exact))
    largest = exact.index(max(exact))
    if result[largest] >= bonus:
        return join_names(names, result, tied)
    if exact.count(exact[largest]) > 1:
        raise ValueError("two names have the most votes, so the bonus has no clear holder")
    others = [place for place in everyone if place != largest]
    fixed = [bonus if place == largest else 0 for place in everyone]
    return join_names(names, *_divide_among(others, exact, seats - bonus, method, fixed))
