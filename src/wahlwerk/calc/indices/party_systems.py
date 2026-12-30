"""How many parties count, by their votes or by their seats."""

from __future__ import annotations

from fractions import Fraction

from wahlwerk.calc.indices.disproportionality import Counts, _compute_shares
from wahlwerk.calc.numbers import split_names

__all__ = ["compute_effective_number", "compute_golosov"]


def compute_effective_number(counts: Counts) -> Fraction:
    """The effective number of parties (Laakso.EffectiveNumberParties.1979).

    One over the sum of the squared shares: equal parties count in full, small ones little.

    >>> compute_effective_number({"a": 50, "b": 30, "c": 20})
    Fraction(50, 19)
    """
    return 1 / sum((share**2 for share in _compute_shares(split_names(counts)[1])), Fraction(0))


def compute_golosov(counts: Counts) -> Fraction:
    """The effective number of parties after Golosov.EffectiveNumberParties.2010.

    It gives a lower number than :func:`compute_effective_number` where one party is
    much larger than the rest.

    >>> compute_golosov({"a": 1, "b": 1, "c": 1})
    Fraction(3, 1)
    """
    shares = [share for share in _compute_shares(split_names(counts)[1]) if share]
    largest = max(shares)
    return sum((share / (share + largest**2 - share**2) for share in shares), Fraction(0))
