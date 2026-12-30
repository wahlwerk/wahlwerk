"""Formulas on plain numbers: who leads, who passes a share, how seats are divided.

Nothing here knows a law, a tally or a chamber. Votes come in as a mapping from a name
to a whole number, shares as exact fractions, and no float is used. A function that can
end in a tie returns the tied names instead of choosing.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from fractions import Fraction

__all__ = [
    "compute_adams",
    "compute_danish",
    "compute_dean",
    "compute_d_hondt",
    "compute_huntington_hill",
    "compute_imperiali",
    "compute_leaders",
    "compute_largest_remainder",
    "compute_majority_first",
    "compute_majority_needed",
    "compute_modified_sainte_lague",
    "compute_sainte_lague",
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


def _divide_by_claims(
    votes: Mapping[str, int],
    seats: int,
    get_signpost: Callable[[int], Fraction],
    *,
    is_squared: bool = False,
) -> tuple[dict[str, int], tuple[str, ...]]:
    """Divide ``seats`` by a divisor method (highest averages).

    A name that has ``k`` seats claims its next one with ``votes / signpost(k)``. The
    highest claims get the seats. The signposts are what one method differs in from
    another (Pukelsheim.ProportionalRepresentationApportionment.2017,
    Balinski.FairRepresentationMeeting.2001).

    With ``is_squared`` the function gives the square of the signpost, and the squares of
    the claims are compared: the order is the same, and no root has to be taken.
    """
    if seats < 0 or sum(votes.values()) <= 0 or min(votes.values()) < 0:
        raise ValueError(f"cannot divide {seats} seats among the votes {dict(votes)}")
    signposts = [get_signpost(number) for number in range(seats)]
    # a signpost of zero makes a claim that comes before every other
    claims = []
    for name, count in votes.items():
        weight = count**2 if is_squared else count
        if weight:  # a name without votes claims nothing
            claims += [
                (not post, weight / post if post else Fraction(0), name) for post in signposts
            ]
    claims.sort(key=lambda claim: claim[:2], reverse=True)
    result = dict.fromkeys(votes, 0)
    if not seats:
        return result, ()
    if len(claims) > seats and claims[seats - 1][:2] == claims[seats][:2]:
        cut = claims[seats][:2]
        for *claim, name in claims:  # those clearly above the cut have their seat
            if tuple(claim) > cut:
                result[name] += 1
        return result, tuple(name for *claim, name in claims if tuple(claim) == cut)
    for _, _, name in claims[:seats]:
        result[name] += 1
    return result, ()


def compute_d_hondt(votes: Mapping[str, int], seats: int) -> tuple[dict[str, int], tuple[str, ...]]:
    """D'Hondt (Jefferson): votes over 1, 2, 3 and so on. Favours larger names.

    >>> compute_d_hondt({"a": 47, "b": 16, "c": 15, "d": 6}, 10)
    ({'a': 6, 'b': 2, 'c': 2, 'd': 0}, ())
    >>> compute_d_hondt({"a": 2, "b": 2, "c": 1}, 1)
    ({'a': 0, 'b': 0, 'c': 0}, ('a', 'b'))
    """
    return _divide_by_claims(votes, seats, lambda k: Fraction(k + 1))


def compute_sainte_lague(
    votes: Mapping[str, int], seats: int
) -> tuple[dict[str, int], tuple[str, ...]]:
    """Sainte-Laguë (Webster): votes over 1, 3, 5 and so on. Favours neither side.

    >>> compute_sainte_lague({"a": 47, "b": 16, "c": 15, "d": 6}, 10)
    ({'a': 5, 'b': 2, 'c': 2, 'd': 1}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: k + Fraction(1, 2))


def compute_modified_sainte_lague(
    votes: Mapping[str, int], seats: int
) -> tuple[dict[str, int], tuple[str, ...]]:
    """Sainte-Laguë with a harder first seat: votes over 1.4, 3, 5 and so on.

    >>> compute_modified_sainte_lague({"a": 60, "b": 28, "c": 12}, 4)
    ({'a': 3, 'b': 1, 'c': 0}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: k + Fraction(1, 2) if k else Fraction(7, 10))


def compute_danish(votes: Mapping[str, int], seats: int) -> tuple[dict[str, int], tuple[str, ...]]:
    """The Danish method: votes over 1, 4, 7 and so on. Favours smaller names.

    >>> compute_danish({"a": 60, "b": 28, "c": 12}, 5)
    ({'a': 3, 'b': 1, 'c': 1}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: k + Fraction(1, 3))


def compute_imperiali(
    votes: Mapping[str, int], seats: int
) -> tuple[dict[str, int], tuple[str, ...]]:
    """Imperiali: votes over 2, 3, 4 and so on. Favours larger names more than D'Hondt.

    >>> compute_imperiali({"a": 60, "b": 28, "c": 12}, 5)
    ({'a': 4, 'b': 1, 'c': 0}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: Fraction(k + 2))


def compute_adams(votes: Mapping[str, int], seats: int) -> tuple[dict[str, int], tuple[str, ...]]:
    """Adams: every name with votes gets a first seat, then votes over 1, 2, 3 and so on.

    >>> compute_adams({"a": 90, "b": 9, "c": 1}, 5)
    ({'a': 3, 'b': 1, 'c': 1}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: Fraction(k))


def compute_dean(votes: Mapping[str, int], seats: int) -> tuple[dict[str, int], tuple[str, ...]]:
    """Dean: the signpost is the harmonic mean of the seats held and one more.

    >>> compute_dean({"a": 47, "b": 16, "c": 15, "d": 6}, 10)
    ({'a': 5, 'b': 2, 'c': 2, 'd': 1}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: k * (k + 1) / (k + Fraction(1, 2)))


def compute_huntington_hill(
    votes: Mapping[str, int], seats: int
) -> tuple[dict[str, int], tuple[str, ...]]:
    """Huntington-Hill: the signpost is the geometric mean of the seats held and one more.

    >>> compute_huntington_hill({"a": 47, "b": 16, "c": 15, "d": 6}, 10)
    ({'a': 5, 'b': 2, 'c': 2, 'd': 1}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: Fraction(k * (k + 1)), is_squared=True)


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
