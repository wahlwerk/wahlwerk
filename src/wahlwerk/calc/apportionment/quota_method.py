"""The quota method: D'Hondt seat by seat, but nobody above the rounded-up ideal share."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from fractions import Fraction
from math import ceil
from operator import index
from typing import overload

from wahlwerk.calc.numbers import Name, Number, Seats, SeatsByPlace, join_names, split_names

__all__ = ["compute_quota_method"]


def _sort_equals(seats: Sequence[int], equals: list[list[int]]) -> tuple[int, ...]:
    """The same division with the seats of equal votes in falling order.

    Names with equal votes can change places, so only one of these divisions is followed.
    """
    result = list(seats)
    for places in equals:
        for place, held in zip(
            places, sorted((seats[p] for p in places), reverse=True), strict=True
        ):
            result[place] = held
    return tuple(result)


@overload
def compute_quota_method(votes: Mapping[Name, Number], seats: int) -> Seats[Name]: ...
@overload
def compute_quota_method(votes: Iterable[Number], seats: int) -> SeatsByPlace: ...
def compute_quota_method(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int
) -> Seats[Name] | SeatsByPlace:
    """The quota method of Balinski and Young.

    The seats are given one after the other to the highest claim, votes over the seats held
    and one more, as with D'Hondt. A name takes part only while the next seat keeps it within
    its ideal share of the chamber so far, rounded up. So no name strays a full seat from
    its ideal share, and none loses a seat when the chamber grows
    (Balinski.FairRepresentationMeeting.2001).

    Where claims are equal, every order is followed to the end. Names that have the same
    seats in all of them are certain, the others are tied.

    Parameters
    ----------
    votes : mapping or iterable of numbers
        The votes per name, or in a list or array.
    seats : int
        The seats to divide.

    Returns
    -------
    seats : dict or list of int
        The seats per name, or in the order of the votes. Names in a tie have only the
        seats that are certain.
    tied : tuple
        The names or places in a tie. Empty otherwise.

    Examples
    --------
    >>> compute_quota_method({"a": 70, "b": 10, "c": 10, "d": 10}, 10)
    ({'a': 7, 'b': 1, 'c': 1, 'd': 1}, ())
    >>> compute_quota_method([50, 50], 3)
    ([1, 1], (0, 1))
    """
    names, exact = split_names(votes)
    seats, total = index(seats), sum(exact)
    if seats < 0 or not total:
        raise ValueError(f"cannot divide {seats} seats among {total} votes")
    equals = [
        [place for place, count in enumerate(exact) if count == value] for value in set(exact)
    ]
    divisions = {(0,) * len(exact)}
    for size in range(1, seats + 1):
        limits = [ceil(count * size / total) for count in exact]
        following = set()
        for held in divisions:
            claims = {
                place: Fraction(count, held[place] + 1)
                for place, count in enumerate(exact)
                if held[place] < limits[place]
            }
            highest = max(claims.values())
            for place, claim in claims.items():
                if claim == highest:
                    more = [*held[:place], held[place] + 1, *held[place + 1 :]]
                    following.add(_sort_equals(more, equals))
        divisions = following
    # names with equal votes can have what any of them has
    options: list[set[int]] = [set() for _ in exact]
    for places in equals:
        reached = {held[place] for held in divisions for place in places}
        for place in places:
            options[place] = reached
    certain = [min(option) for option in options]
    return join_names(names, certain, [p for p, option in enumerate(options) if len(option) > 1])
