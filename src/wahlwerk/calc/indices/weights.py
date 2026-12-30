"""What a vote weighs: ideal seats, seats per vote and votes per seat of each name."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from fractions import Fraction
from operator import index
from typing import overload

from wahlwerk.calc.indices.disproportionality import _compute_pairs
from wahlwerk.calc.numbers import Name, Number, compute_shares, name_values, split_names

__all__ = ["compute_advantages", "compute_ideal_seats", "compute_votes_per_seat"]


@overload
def compute_ideal_seats(votes: Mapping[Name, Number], seats: int) -> dict[Name, Fraction]: ...
@overload
def compute_ideal_seats(votes: Iterable[Number], seats: int) -> list[Fraction]: ...
def compute_ideal_seats(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int
) -> dict[Name, Fraction] | list[Fraction]:
    """The seats of each name if a seat could be split.

    >>> compute_ideal_seats({"a": 60, "b": 40}, 4)
    {'a': Fraction(12, 5), 'b': Fraction(8, 5)}
    """
    names, exact = split_names(votes)
    return name_values(names, [share * index(seats) for share in compute_shares(exact)])


@overload
def compute_advantages(
    votes: Mapping[Name, Number], seats: Mapping[Name, Number]
) -> dict[Name, Fraction]: ...
@overload
def compute_advantages(votes: Iterable[Number], seats: Iterable[Number]) -> list[Fraction]: ...
def compute_advantages(
    votes: Mapping[Name, Number] | Iterable[Number], seats: Mapping[Name, Number] | Iterable[Number]
) -> dict[Name, Fraction] | list[Fraction]:
    """The seat share of each name over its vote share: 1 is proportional, 2 twice as much.

    Raises ``ValueError`` if a name has no votes, because its ratio does not exist.

    >>> compute_advantages({"a": 3, "b": 1}, {"a": 1, "b": 1})
    {'a': Fraction(2, 3), 'b': Fraction(2, 1)}
    """
    votes, seats = _keep(votes), _keep(seats)
    pairs = _compute_pairs(votes, seats)
    if not all(p for p, _ in pairs):
        raise ValueError("a name without votes has no seats per vote")
    return name_values(split_names(votes)[0], [q / p for p, q in pairs])


@overload
def compute_votes_per_seat(
    votes: Mapping[Name, Number], seats: Mapping[Name, Number]
) -> dict[Name, Fraction]: ...
@overload
def compute_votes_per_seat(votes: Iterable[Number], seats: Iterable[Number]) -> list[Fraction]: ...
def compute_votes_per_seat(
    votes: Mapping[Name, Number] | Iterable[Number], seats: Mapping[Name, Number] | Iterable[Number]
) -> dict[Name, Fraction] | list[Fraction]:
    """How many votes stand behind one seat of each name.

    Raises ``ValueError`` if a name has no seats, because its number does not exist.

    >>> compute_votes_per_seat({"a": 300, "b": 100}, {"a": 2, "b": 1})
    {'a': Fraction(150, 1), 'b': Fraction(100, 1)}
    """
    votes, seats = _keep(votes), _keep(seats)
    names, exact = split_names(votes)
    # seats over votes, turned round and put back on the scale of the counts
    pairs = _compute_pairs(votes, seats)
    if not all(q for _, q in pairs):
        raise ValueError("a name without seats has no votes per seat")
    scale = sum(exact, Fraction(0)) / sum(split_names(seats)[1])
    return name_values(names, [scale * p / q for p, q in pairs])


def _keep(
    counts: Mapping[Name, Number] | Iterable[Number],
) -> Mapping[Name, Number] | list[Number]:
    """The counts in a form that can be read twice."""
    return counts if isinstance(counts, Mapping) else list(counts)
