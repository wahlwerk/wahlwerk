"""How mixed the votes or seats are, with a dial for the weight of the small names.

The order says how much small names count. At 0 every name counts the same, at 1 by its
share, at 2 the large ones count more, and so on.
"""

from __future__ import annotations

import math
from fractions import Fraction

from wahlwerk.calc.indices.disproportionality import Counts
from wahlwerk.calc.numbers import Number, compute_shares, get_exact, split_names

__all__ = [
    "compute_effective_number_of_order",
    "compute_entropy",
    "compute_fractionalization",
    "compute_largest_share",
    "compute_renyi",
]


def _get_shares_above_zero(counts: Counts) -> list[Fraction]:
    return [share for share in compute_shares(split_names(counts)[1]) if share]


def compute_entropy(counts: Counts) -> float:
    """Shannon: how uncertain the name on a vote drawn at random is, in natural units.

    0 is one name with everything. A name without votes adds nothing
    (Shannon.MathematicalTheoryCommunication.1948).

    >>> round(compute_entropy({"a": 50, "b": 50}), 6)
    0.693147
    """
    return math.fsum(-float(p) * math.log(p) for p in _get_shares_above_zero(counts))


def compute_renyi(counts: Counts, order: Number) -> float:
    """Rényi: the entropy with an order, the logarithm of the effective number.

    At order 1 it is :func:`compute_entropy`. Renyi.MeasuresEntropyInformation.1961 takes the
    logarithm to base 2, here it is the natural one.

    >>> round(compute_renyi({"a": 50, "b": 30, "c": 20}, 2), 6)
    0.967584
    """
    exact = get_exact(order)
    if exact < 0:
        raise ValueError(f"an order is not negative, got {order}")
    if exact == 1:
        return compute_entropy(counts)
    power = float(exact)
    total = math.fsum(float(share) ** power for share in _get_shares_above_zero(counts))
    return math.log(total) / (1 - power)


def compute_effective_number_of_order(counts: Counts, order: Number) -> float:
    """The number of equal names that would be as mixed as these.

    The diversity number of Hill.DiversityEvennessUnifying.1973.
    At order 2 it is the number of Laakso and Taagepera, which
    :func:`wahlwerk.calc.compute_effective_number` gives as an exact fraction. At order 0
    it counts the names with votes.

    >>> round(compute_effective_number_of_order({"a": 50, "b": 30, "c": 20}, 2), 6)
    2.631579
    """
    return math.exp(compute_renyi(counts, order))


def compute_fractionalization(counts: Counts) -> Fraction:
    """The chance that two votes drawn at random are for different names.

    1 less the sum of the squared shares, also known as Gini-Simpson.

    >>> compute_fractionalization({"a": 50, "b": 30, "c": 20})
    Fraction(31, 50)
    """
    return 1 - sum((share**2 for share in _get_shares_above_zero(counts)), Fraction(0))


def compute_largest_share(counts: Counts) -> Fraction:
    """The share of the largest name (Berger-Parker).

    >>> compute_largest_share({"a": 50, "b": 30, "c": 20})
    Fraction(1, 2)
    """
    return max(_get_shares_above_zero(counts))
