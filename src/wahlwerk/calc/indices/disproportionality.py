"""How far the seats stray from the votes.

The indices are those of Gallagher.ProportionalityDisproportionalityElectoral.1991. Votes
and seats come in the same form: both by name, or both as lists in the same order.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from fractions import Fraction
from typing import Any

from wahlwerk.calc.numbers import Number, split_names

__all__ = [
    "compute_d_hondt_index",
    "compute_gallagher",
    "compute_largest_deviation",
    "compute_loosemore_hanby",
    "compute_rae",
    "compute_sainte_lague_index",
]

Counts = Mapping[Any, Number] | Iterable[Number]
"""Votes or seats by name, whatever the names are, or in a list or array."""


def _compute_shares(counts: list[Fraction]) -> list[Fraction]:
    if not any(counts):
        raise ValueError("a share cannot be taken of counts that are all 0")
    return [count / sum(counts) for count in counts]


def _compute_pairs(votes: Counts, seats: Counts) -> list[tuple[Fraction, Fraction]]:
    """The share of the votes and of the seats of each; both sides list the same ones."""
    names_votes, exact_votes = split_names(votes)
    names_seats, exact_seats = split_names(seats)
    if (names_votes is None) != (names_seats is None):
        raise ValueError("votes and seats come both by name or both as a list")
    if names_votes is not None and names_seats is not None:
        if set(names_votes) != set(names_seats):
            raise ValueError(
                f"votes and seats must list the same names, a party without seats with 0; "
                f"only on one side: {sorted(set(names_votes) ^ set(names_seats), key=str)}"
            )
        exact_seats = [exact_seats[names_seats.index(name)] for name in names_votes]
    if len(exact_votes) != len(exact_seats):
        raise ValueError(
            f"votes and seats must be of the same length, got {len(exact_votes)} and "
            f"{len(exact_seats)}; a party without seats has 0"
        )
    shares = _compute_shares(exact_votes), _compute_shares(exact_seats)
    return list(zip(*shares, strict=True))


def compute_loosemore_hanby(votes: Counts, seats: Counts) -> Fraction:
    """Loosemore-Hanby: the share of the seats that went to other names than by votes.

    Half the sum of all differences between seat share and vote share. 0 is proportional.

    >>> compute_loosemore_hanby({"a": 68, "b": 22}, {"a": 2, "b": 0})
    Fraction(11, 45)
    """
    return sum((abs(p - q) for p, q in _compute_pairs(votes, seats)), Fraction(0)) / 2


def compute_gallagher(votes: Counts, seats: Counts) -> float:
    """Gallagher (least squares): many small differences weigh less than a large one.

    The root of half the sum of the squared differences. 0 is proportional.

    >>> round(compute_gallagher({"a": 50, "b": 30, "c": 20}, {"a": 6, "b": 3, "c": 1}), 6)
    0.1
    """
    return math.sqrt(sum(((p - q) ** 2 for p, q in _compute_pairs(votes, seats)), Fraction(0)) / 2)


def compute_rae(votes: Counts, seats: Counts) -> Fraction:
    """Rae: the mean difference between seat share and vote share over all names.

    >>> compute_rae({"a": 68, "b": 22, "c": 10}, {"a": 1, "b": 1, "c": 0})
    Fraction(14, 75)
    """
    pairs = _compute_pairs(votes, seats)
    return sum((abs(p - q) for p, q in pairs), Fraction(0)) / len(pairs)


def compute_largest_deviation(votes: Counts, seats: Counts) -> Fraction:
    """The largest difference between seat share and vote share of one name (Lijphart).

    >>> compute_largest_deviation({"a": 68, "b": 22, "c": 10}, {"a": 1, "b": 1, "c": 0})
    Fraction(7, 25)
    """
    return max(abs(p - q) for p, q in _compute_pairs(votes, seats))


def compute_sainte_lague_index(votes: Counts, seats: Counts) -> Fraction:
    """The squared difference per vote share, which the Sainte-Laguë method makes smallest.

    Raises ``ValueError`` if a name without votes has seats: the index is then infinite.

    >>> compute_sainte_lague_index({"a": 3, "b": 1}, {"a": 1, "b": 1})
    Fraction(1, 3)
    """
    pairs = _get_pairs_with_votes(_compute_pairs(votes, seats))
    return sum(((q - p) ** 2 / p for p, q in pairs), Fraction(0))


def compute_d_hondt_index(votes: Counts, seats: Counts) -> Fraction:
    """The most seats per vote any name has, which the D'Hondt method makes smallest.

    1 is proportional. Raises ``ValueError`` if a name without votes has seats.

    >>> compute_d_hondt_index({"a": 3, "b": 1}, {"a": 1, "b": 1})
    Fraction(2, 1)
    """
    return max(q / p for p, q in _get_pairs_with_votes(_compute_pairs(votes, seats)))


def _get_pairs_with_votes(
    pairs: list[tuple[Fraction, Fraction]],
) -> list[tuple[Fraction, Fraction]]:
    if any(q and not p for p, q in pairs):
        raise ValueError("a name without votes has seats, so the index is infinite")
    return [(p, q) for p, q in pairs if p]
