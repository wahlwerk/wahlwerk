"""Formulas on plain numbers: who leads, who passes a share, how seats are divided.

Nothing here knows a law, a tally or a chamber. Votes come in as a mapping from a name
to a whole number, shares as exact fractions, and no float is used. A function that can
end in a tie returns the tied names instead of choosing.
"""

from __future__ import annotations

from collections.abc import Mapping
from fractions import Fraction

__all__ = [
    "compute_leaders",
    "compute_largest_remainder",
    "compute_majority_first",
    "compute_majority_needed",
    "compute_share_needed",
    "compute_votes_from_outside",
    "compute_passing_share",
    "compute_whole_seats",
]


def compute_leaders(votes: Mapping[str, int]) -> tuple[str, ...]:
    """The names with the most votes: one name, or several if they are tied.

    >>> compute_leaders({"a": 5, "b": 7, "c": 7})
    ('b', 'c')
    """
    if not votes:
        raise ValueError("leaders needs at least one name")
    most = max(votes.values())
    return tuple(name for name, count in votes.items() if count == most)


def compute_passing_share(votes: Mapping[str, int], share: Fraction) -> tuple[str, ...]:
    """The names with at least ``share`` of all votes.

    The comparison is made in whole numbers, so exactly ``share`` passes.

    >>> compute_passing_share({"a": 95, "b": 5, "c": 0}, Fraction(5, 100))
    ('a', 'b')
    """
    total = sum(votes.values())
    return tuple(
        name
        for name, count in votes.items()
        if count * share.denominator >= total * share.numerator
    )


def compute_largest_remainder(
    votes: Mapping[str, int], seats: int, *, first: str | None = None
) -> tuple[dict[str, int], tuple[str, ...]]:
    """Divide ``seats`` by the Hare quota and the largest remainders (Hare/Niemeyer).

    Each name gets the whole part of ``votes * seats / total``. The seats left go to the
    largest remainders, one each.

    Parameters
    ----------
    votes : Mapping of str to int
        The votes per name.
    seats : int
        The seats to divide.
    first : str, optional
        A name that takes one of the seats left before any remainder is compared. The
        seats left after that go by the remainders of all names, this one included.
        A majority clause uses this.

    Returns
    -------
    seats : dict of str to int
        The seats per name. Names in a tie have only the seats that are certain.
    tied : tuple of str
        The names with equal remainders at the cut, if the last seats cannot be given
        without a draw. Empty otherwise.

    >>> compute_largest_remainder({"a": 60, "b": 28, "c": 12}, 5)
    ({'a': 3, 'b': 1, 'c': 1}, ())
    >>> compute_largest_remainder({"a": 50, "b": 50}, 1)
    ({'a': 0, 'b': 0}, ('a', 'b'))
    """
    total = sum(votes.values())
    if seats < 0 or total <= 0:
        raise ValueError(f"cannot divide {seats} seats among {total} votes")
    ideal = {name: Fraction(count * seats, total) for name, count in votes.items()}
    result = {name: int(share) for name, share in ideal.items()}  # the whole part
    left = seats - sum(result.values())
    waiting = list(votes)
    if first is not None and left > 0:
        result[first] += 1
        left -= 1
    waiting.sort(key=lambda name: ideal[name] - int(ideal[name]), reverse=True)
    remainder = {name: ideal[name] - int(ideal[name]) for name in waiting}
    if 0 < left < len(waiting) and remainder[waiting[left - 1]] == remainder[waiting[left]]:
        cut = remainder[waiting[left]]
        for name in waiting:  # those clearly above the cut have their seat
            if remainder[name] > cut:
                result[name] += 1
        return result, tuple(name for name in waiting if remainder[name] == cut)
    for name in waiting[:left]:
        result[name] += 1
    return result, ()


def compute_majority_first(
    votes: Mapping[str, int], seats: int
) -> tuple[dict[str, int], tuple[str, ...]]:
    """Largest remainder with a majority clause.

    A name with more than half of the votes that would be left with no more than half
    of the seats takes one of the remaining seats first. The total stays the same.

    >>> compute_majority_first({"a": 501, "b": 499}, 2)
    ({'a': 2, 'b': 0}, ())
    """
    plain, tied = compute_largest_remainder(votes, seats)
    total = sum(votes.values())
    for name, count in votes.items():
        if 2 * count > total and 2 * plain[name] <= seats:
            return compute_largest_remainder(votes, seats, first=name)
    return plain, tied


def compute_majority_needed(base: int, share: Fraction = Fraction(1, 2)) -> int:
    """The fewest votes that are more than ``share`` of ``base``.

    Parameters
    ----------
    base : int
        What the majority is taken of: the members of a chamber, the votes cast.
    share : Fraction, optional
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
    return int(base * share) + 1


def compute_share_needed(base: int, share: Fraction) -> int:
    """The fewest votes that are at least ``share`` of ``base``.

    A majority of two thirds is reached with exactly two thirds, unlike a majority of
    one half, which has to be exceeded (:func:`compute_majority_needed`).

    Parameters
    ----------
    base : int
        What the share is taken of: the members of a chamber, the votes cast.
    share : Fraction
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
    """
    if base < 0:
        raise ValueError(f"a share cannot be taken of {base}")
    return -(-base * share.numerator // share.denominator)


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


def compute_whole_seats(part: Fraction, total: Fraction, seats: int) -> int:
    """The seats a part of the votes is certainly worth under the Hare quota.

    It is the whole part of ``part * seats / total``: what the part gets before any
    remainder is compared.

    >>> compute_whole_seats(Fraction(5), Fraction(100), 83)
    4
    """
    if total <= 0:
        raise ValueError("compute_whole_seats needs a positive total")
    return int(part * seats / total)
