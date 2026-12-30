"""Thresholds: who has enough votes to take part."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import overload

from wahlwerk.calc.numbers import Name, Number, get_exact, split_names

__all__ = ["compute_passing_share"]


@overload
def compute_passing_share(
    votes: Mapping[Name, Number], share: Number, *, total: Number | None = None
) -> tuple[Name, ...]: ...
@overload
def compute_passing_share(
    votes: Iterable[Number], share: Number, *, total: Number | None = None
) -> tuple[int, ...]: ...
def compute_passing_share(
    votes: Mapping[Name, Number] | Iterable[Number], share: Number, *, total: Number | None = None
) -> tuple[Name, ...] | tuple[int, ...]:
    """The names with at least ``share`` of all votes. In a list: their places, from 0.

    The comparison is exact, so exactly ``share`` passes. ``total`` is what the share is
    taken of where that is more than the votes given, e.g. with the invalid ones.

    >>> compute_passing_share({"a": 95, "b": 5, "c": 0}, 0.05)
    ('a', 'b')
    >>> compute_passing_share([95, 5, 0], 0.05)
    (0, 1)
    >>> compute_passing_share({"a": 95, "b": 5, "c": 0}, 0.05, total=101)
    ('a',)
    """
    names, exact = split_names(votes)
    needed = (sum(exact) if total is None else get_exact(total)) * get_exact(share)
    passing = [place for place, count in enumerate(exact) if count >= needed]
    return tuple(passing) if names is None else tuple(names[place] for place in passing)
