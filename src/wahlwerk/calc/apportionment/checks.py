"""What a division of seats keeps and what it breaks: the quota, and growth without loss."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from fractions import Fraction
from math import ceil, floor
from typing import overload

from wahlwerk.calc.numbers import Name, Number, compute_shares, split_names

__all__ = ["compute_losers", "compute_losers_despite_votes", "compute_outside_quota"]


def _match(
    *counts: Mapping[Name, Number] | Iterable[Number],
) -> tuple[list[Name] | None, list[list[Fraction]]]:
    """The names, and all counts in the order of the first; all list the same names."""
    lists = [split_names(count) for count in counts]
    names = lists[0][0]
    result = []
    for others, exact in lists:
        if (names is None) != (others is None) or len(exact) != len(lists[0][1]):
            raise ValueError("all counts must list the same names, or be lists of one length")
        if names is None or others is None:
            result.append(exact)
            continue
        if set(names) != set(others):
            raise ValueError(
                f"all counts must list the same names; only in some: "
                f"{sorted(set(names) ^ set(others), key=str)}"
            )
        result.append([exact[others.index(name)] for name in names])
    return names, result


def _pick(names: list[Name] | None, places: list[int]) -> tuple[Name, ...] | tuple[int, ...]:
    return tuple(places) if names is None else tuple(names[place] for place in places)


@overload
def compute_outside_quota(
    votes: Mapping[Name, Number], seats: Mapping[Name, Number]
) -> tuple[Name, ...]: ...
@overload
def compute_outside_quota(votes: Iterable[Number], seats: Iterable[Number]) -> tuple[int, ...]: ...
def compute_outside_quota(
    votes: Mapping[Name, Number] | Iterable[Number], seats: Mapping[Name, Number] | Iterable[Number]
) -> tuple[Name, ...] | tuple[int, ...]:
    """The names whose seats are not their ideal share, rounded down or up.

    An empty tuple means that the division stays within the quota.

    >>> compute_outside_quota([70, 10, 10, 10], [8, 1, 0, 0])
    (0,)
    """
    names, (exact, given) = _match(votes, seats)
    total = sum(given)
    ideal = [share * total for share in compute_shares(exact)]
    return _pick(
        names,
        [
            place
            for place, (own, share) in enumerate(zip(given, ideal, strict=True))
            if not floor(share) <= own <= ceil(share)
        ],
    )


@overload
def compute_losers(
    before: Mapping[Name, Number], after: Mapping[Name, Number]
) -> tuple[Name, ...]: ...
@overload
def compute_losers(before: Iterable[Number], after: Iterable[Number]) -> tuple[int, ...]: ...
def compute_losers(
    before: Mapping[Name, Number] | Iterable[Number],
    after: Mapping[Name, Number] | Iterable[Number],
) -> tuple[Name, ...] | tuple[int, ...]:
    """The names with fewer seats after than before.

    With the same votes and a larger chamber after, a name found here meets the Alabama
    paradox: it loses a seat because there are more of them.

    >>> from wahlwerk.calc import compute_largest_remainder
    >>> votes = {"a": 6, "b": 6, "c": 2}
    >>> before, _ = compute_largest_remainder(votes, 10)
    >>> after, _ = compute_largest_remainder(votes, 11)
    >>> before, after, compute_losers(before, after)
    ({'a': 4, 'b': 4, 'c': 2}, {'a': 5, 'b': 5, 'c': 1}, ('c',))
    """
    names, (old, new) = _match(before, after)
    return _pick(names, [place for place, held in enumerate(old) if new[place] < held])


@overload
def compute_losers_despite_votes(
    votes_before: Mapping[Name, Number],
    seats_before: Mapping[Name, Number],
    votes_after: Mapping[Name, Number],
    seats_after: Mapping[Name, Number],
) -> tuple[Name, ...]: ...
@overload
def compute_losers_despite_votes(
    votes_before: Iterable[Number],
    seats_before: Iterable[Number],
    votes_after: Iterable[Number],
    seats_after: Iterable[Number],
) -> tuple[int, ...]: ...
def compute_losers_despite_votes(
    votes_before: Mapping[Name, Number] | Iterable[Number],
    seats_before: Mapping[Name, Number] | Iterable[Number],
    votes_after: Mapping[Name, Number] | Iterable[Number],
    seats_after: Mapping[Name, Number] | Iterable[Number],
) -> tuple[Name, ...] | tuple[int, ...]:
    """The names with fewer seats after than before, although they have no fewer votes.

    The votes are compared as they come in. Hand in counts to compare counts and shares
    (:func:`wahlwerk.calc.compute_shares`) to compare shares.

    >>> compute_losers_despite_votes([50, 50], [3, 2], [51, 60], [2, 3])
    (0,)
    """
    names, (votes_old, seats_old, votes_new, seats_new) = _match(
        votes_before, seats_before, votes_after, seats_after
    )
    return _pick(
        names,
        [
            place
            for place in range(len(votes_old))
            if votes_new[place] >= votes_old[place] and seats_new[place] < seats_old[place]
        ],
    )
