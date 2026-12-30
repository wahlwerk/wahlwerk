"""Thresholds: who has enough votes to take part."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import overload

from wahlwerk.calc.numbers import Name, Number, get_exact, split_names

__all__ = ["compute_passing_share"]


@overload
def compute_passing_share(votes: Mapping[Name, Number], share: Number) -> tuple[Name, ...]: ...
@overload
def compute_passing_share(votes: Iterable[Number], share: Number) -> tuple[int, ...]: ...
def compute_passing_share(
    votes: Mapping[Name, Number] | Iterable[Number], share: Number
) -> tuple[Name, ...] | tuple[int, ...]:
    """The names with at least ``share`` of all votes. In a list: their places, from 0.

    The comparison is exact, so exactly ``share`` passes.

    >>> compute_passing_share({"a": 95, "b": 5, "c": 0}, 0.05)
    ('a', 'b')
    >>> compute_passing_share([95, 5, 0], 0.05)
    (0, 1)
    """
    names, exact = split_names(votes)
    needed = sum(exact) * get_exact(share)
    passing = [place for place, count in enumerate(exact) if count >= needed]
    return tuple(passing) if names is None else tuple(names[place] for place in passing)
