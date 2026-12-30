"""Indices: numbers that describe a result, but decide nothing in it.

How far the seats stray from the votes, how many parties count, how much power a number
of seats gives. No law on record uses one, so they stand apart from :mod:`wahlwerk.calc`.
Like there, names and whole numbers come in and exact fractions go out. One index is a
square root and is returned as a float (:func:`compute_gallagher`).
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from fractions import Fraction

from wahlwerk.calc import compute_majority_needed

__all__ = [
    "compute_d_hondt_index",
    "compute_effective_number",
    "compute_gallagher",
    "compute_golosov",
    "compute_largest_deviation",
    "compute_loosemore_hanby",
    "compute_rae",
    "compute_sainte_lague_index",
    "compute_shapley_shubik",
]


def _compute_shares(counts: Mapping[str, int]) -> dict[str, Fraction]:
    total = sum(counts.values())
    if total <= 0 or min(counts.values()) < 0:
        raise ValueError(f"shares need counts that are not negative and not all 0: {dict(counts)}")
    return {name: Fraction(count, total) for name, count in counts.items()}


def _compute_pairs(
    votes: Mapping[str, int], seats: Mapping[str, int]
) -> list[tuple[Fraction, Fraction]]:
    """The share of the votes and of the seats per name; both sides list the same names."""
    if set(votes) != set(seats):
        raise ValueError(
            f"votes and seats must list the same names, a party without seats with 0; "
            f"only on one side: {sorted(set(votes) ^ set(seats))}"
        )
    share_votes, share_seats = _compute_shares(votes), _compute_shares(seats)
    return [(share_votes[name], share_seats[name]) for name in votes]


# ----------------------------------------------------------------------
# How far the seats stray from the votes
# (Gallagher.ProportionalityDisproportionalityElectoral.1991)
# ----------------------------------------------------------------------
def compute_loosemore_hanby(votes: Mapping[str, int], seats: Mapping[str, int]) -> Fraction:
    """Loosemore-Hanby: the share of the seats that went to other names than by votes.

    Half the sum of all differences between seat share and vote share. 0 is proportional.

    >>> compute_loosemore_hanby({"a": 68, "b": 22}, {"a": 2, "b": 0})
    Fraction(11, 45)
    """
    return sum((abs(p - q) for p, q in _compute_pairs(votes, seats)), Fraction(0)) / 2


def compute_gallagher(votes: Mapping[str, int], seats: Mapping[str, int]) -> float:
    """Gallagher (least squares): many small differences weigh less than a large one.

    The root of half the sum of the squared differences. 0 is proportional.

    >>> round(compute_gallagher({"a": 50, "b": 30, "c": 20}, {"a": 6, "b": 3, "c": 1}), 6)
    0.1
    """
    return math.sqrt(sum(((p - q) ** 2 for p, q in _compute_pairs(votes, seats)), Fraction(0)) / 2)


def compute_rae(votes: Mapping[str, int], seats: Mapping[str, int]) -> Fraction:
    """Rae: the mean difference between seat share and vote share over all names.

    >>> compute_rae({"a": 68, "b": 22, "c": 10}, {"a": 1, "b": 1, "c": 0})
    Fraction(14, 75)
    """
    pairs = _compute_pairs(votes, seats)
    return sum((abs(p - q) for p, q in pairs), Fraction(0)) / len(pairs)


def compute_largest_deviation(votes: Mapping[str, int], seats: Mapping[str, int]) -> Fraction:
    """The largest difference between seat share and vote share of one name (Lijphart).

    >>> compute_largest_deviation({"a": 68, "b": 22, "c": 10}, {"a": 1, "b": 1, "c": 0})
    Fraction(7, 25)
    """
    return max(abs(p - q) for p, q in _compute_pairs(votes, seats))


def compute_sainte_lague_index(votes: Mapping[str, int], seats: Mapping[str, int]) -> Fraction:
    """The squared difference per vote share, which the Sainte-Laguë method makes smallest.

    Raises ``ValueError`` if a name without votes has seats: the index is then infinite.

    >>> compute_sainte_lague_index({"a": 3, "b": 1}, {"a": 1, "b": 1})
    Fraction(1, 3)
    """
    pairs = _get_pairs_with_votes(_compute_pairs(votes, seats))
    return sum(((q - p) ** 2 / p for p, q in pairs), Fraction(0))


def compute_d_hondt_index(votes: Mapping[str, int], seats: Mapping[str, int]) -> Fraction:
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


# ----------------------------------------------------------------------
# How many parties count
# ----------------------------------------------------------------------
def compute_effective_number(counts: Mapping[str, int]) -> Fraction:
    """The effective number of parties (Laakso.EffectiveNumberParties.1979).

    One over the sum of the squared shares: equal parties count in full, small ones little.

    >>> compute_effective_number({"a": 50, "b": 30, "c": 20})
    Fraction(50, 19)
    """
    return 1 / sum((share**2 for share in _compute_shares(counts).values()), Fraction(0))


def compute_golosov(counts: Mapping[str, int]) -> Fraction:
    """The effective number of parties after Golosov.EffectiveNumberParties.2010.

    It gives a lower number than :func:`compute_effective_number` where one party is
    much larger than the rest.

    >>> compute_golosov({"a": 1, "b": 1, "c": 1})
    Fraction(3, 1)
    """
    shares = [share for share in _compute_shares(counts).values() if share]
    largest = max(shares)
    return sum((share / (share + largest**2 - share**2) for share in shares), Fraction(0))


# ----------------------------------------------------------------------
# How much power seats give
# ----------------------------------------------------------------------
def compute_shapley_shubik(
    seats: Mapping[str, int], *, needed: int | None = None
) -> dict[str, Fraction]:
    """How often a party tips a vote (Shapley.MethodEvaluatingDistribution.1954).

    The parties say yes one after the other, in every possible order. The one whose seats
    first reach ``needed`` decides. The index is the share of the orders it decides.

    Parameters
    ----------
    seats : Mapping of str to int
        The seats per party.
    needed : int, optional
        The votes a decision needs. More than half of all seats by default.

    Returns
    -------
    dict of str to Fraction
        The index per party. The sum is 1.

    Raises
    ------
    ValueError
        If a number of seats is negative, or all seats together do not reach ``needed``.

    Examples
    --------
    >>> compute_shapley_shubik({"a": 50, "b": 49, "c": 1})
    {'a': Fraction(2, 3), 'b': Fraction(1, 6), 'c': Fraction(1, 6)}
    """
    total, number = sum(seats.values()), len(seats)
    needed = compute_majority_needed(total) if needed is None else needed
    if not 0 < needed <= total or min(seats.values()) < 0:
        raise ValueError(f"{needed} votes are not reached by the seats {dict(seats)}")
    result = {}
    for name, own in seats.items():
        # groups of the others by (members, seats): how many there are of each
        groups = {(0, 0): 1}
        for other, count in seats.items():
            if other == name:
                continue
            for (members, held), ways in list(groups.items()):
                key = (members + 1, held + count)
                groups[key] = groups[key] + ways if key in groups else ways
        # the party decides where the group before it falls short and it fills the gap
        orders = sum(
            ways * math.factorial(members) * math.factorial(number - members - 1)
            for (members, held), ways in groups.items()
            if held < needed <= held + own
        )
        result[name] = Fraction(orders, math.factorial(number))
    return result
