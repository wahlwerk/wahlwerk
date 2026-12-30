"""Majorities: who leads, and how many votes a decision needs."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from fractions import Fraction
from typing import overload

from wahlwerk.calc.numbers import Name, Number, get_exact, split_names

__all__ = [
    "compute_leaders",
    "compute_majority_needed",
    "compute_minimal_majorities",
    "compute_share_needed",
    "compute_votes_from_outside",
]


@overload
def compute_leaders(votes: Mapping[Name, Number]) -> tuple[Name, ...]: ...
@overload
def compute_leaders(votes: Iterable[Number]) -> tuple[int, ...]: ...
def compute_leaders(
    votes: Mapping[Name, Number] | Iterable[Number],
) -> tuple[Name, ...] | tuple[int, ...]:
    """The names with the most votes: one name, or several if they are tied.

    >>> compute_leaders({"a": 5, "b": 7, "c": 7})
    ('b', 'c')
    >>> compute_leaders([5, 7, 7])  # in a list: the places, counted from 0
    (1, 2)
    """
    names, exact = split_names(votes)
    leading = [place for place, count in enumerate(exact) if count == max(exact)]
    return tuple(leading) if names is None else tuple(names[place] for place in leading)


def compute_majority_needed(base: Number, share: Number = Fraction(1, 2)) -> int:
    """The fewest votes that are more than ``share`` of ``base``.

    Parameters
    ----------
    base : number
        What the majority is taken of: the members of a chamber, the votes cast.
    share : number, optional
        The share that has to be exceeded. One half by default.

    Returns
    -------
    int
        The smallest whole number greater than ``share * base``.

    Examples
    --------
    >>> compute_majority_needed(97)
    49
    >>> compute_majority_needed(96)
    49
    >>> compute_majority_needed(97, Fraction(2, 3))
    65
    """
    if base < 0:
        raise ValueError(f"a majority cannot be taken of {base}")
    return math.floor(get_exact(base) * get_exact(share)) + 1


def compute_minimal_majorities(
    seats: Mapping[Name, int], needed: int
) -> tuple[tuple[Name, ...], ...]:
    """Every group of parties that reaches a majority and needs each of its members.

    If any one of them leaves, the majority is lost. Whether the parties want to work
    together is no question of numbers.

    Parameters
    ----------
    seats : Mapping of name to int
        The seats of each party.
    needed : int
        The votes that are needed, for example from :func:`compute_majority_needed`.

    Returns
    -------
    tuple of tuple of names
        The groups, those with the fewest seats beyond the majority first. In each the party
        with the most seats is the first.

    Examples
    --------
    >>> compute_minimal_majorities({"a": 40, "b": 30, "c": 20, "d": 10}, 51)
    (('a', 'c'), ('b', 'c', 'd'), ('a', 'b'))
    >>> compute_minimal_majorities({"a": 40, "b": 30}, 71)
    ()
    """
    if needed < 1:
        raise ValueError(f"a majority needs at least one vote, got {needed}")
    # the largest first: then the last party that is added is the smallest of its group, and a
    # group that is short without it is short without any other
    names = sorted((name for name in seats if seats[name] > 0), key=lambda name: -seats[name])
    found: list[tuple[int, tuple[Name, ...]]] = []

    def extend(group: tuple[Name, ...], held: int, start: int) -> None:
        left = sum(seats[name] for name in names[start:])
        if held + left < needed:
            return
        for place in range(start, len(names)):
            name = names[place]
            total = held + seats[name]
            if total >= needed:
                found.append((total, (*group, name)))
            else:
                extend((*group, name), total, place + 1)

    extend((), 0, 0)
    return tuple(group for _, group in sorted(found, key=lambda its: (its[0], len(its[1]))))


def compute_share_needed(base: Number, share: Number) -> int:
    """The fewest votes that are at least ``share`` of ``base``.

    A majority of two thirds is reached with exactly two thirds, unlike a majority of
    one half, which has to be exceeded (:func:`compute_majority_needed`).

    Parameters
    ----------
    base : number
        What the share is taken of: the members of a chamber, the votes cast.
    share : number
        The share that has to be reached.

    Returns
    -------
    int
        The smallest whole number not below ``share * base``.

    Examples
    --------
    >>> compute_share_needed(99, Fraction(2, 3))
    66
    >>> compute_share_needed(83, Fraction(2, 3))
    56
    >>> compute_share_needed(100, 0.05)
    5
    """
    if base < 0:
        raise ValueError(f"a share cannot be taken of {base}")
    return math.ceil(get_exact(base) * get_exact(share))


def compute_votes_from_outside(votes: int, seats_own: int) -> int:
    """The fewest votes a candidate must have got from outside the own group.

    In a secret vote nobody knows who voted how. Certain is only this: a candidate
    with more votes than the own group has seats got the difference from others.

    Parameters
    ----------
    votes : int
        The votes the candidate got.
    seats_own : int
        The seats of the group the candidate belongs to.

    Returns
    -------
    int
        ``votes - seats_own``, and 0 if the group alone could have given all votes.

    Examples
    --------
    >>> compute_votes_from_outside(44, 39)
    5
    >>> compute_votes_from_outside(30, 39)
    0
    """
    return max(votes - seats_own, 0)
