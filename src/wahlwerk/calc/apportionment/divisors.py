"""Divisor methods: every seat goes to the highest claim, votes over a divisor.

They differ only in the divisors. All have the same form: votes and a number of seats
in, the seats and whoever is in a tie out.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from fractions import Fraction
from itertools import pairwise
from operator import index
from typing import overload

from wahlwerk.calc.numbers import (
    Name,
    Number,
    Seats,
    SeatsByPlace,
    get_exact,
    join_names,
    split_names,
)

__all__ = [
    "compute_adams",
    "compute_by_divisors",
    "compute_d_hondt",
    "compute_danish",
    "compute_dean",
    "compute_huntington_hill",
    "compute_imperiali",
    "compute_macau",
    "compute_modified_sainte_lague",
    "compute_sainte_lague",
]


def _divide_by_claims(
    votes: Mapping[Name, Number] | Iterable[Number],
    seats: int,
    get_signpost: Callable[[int], Fraction],
    *,
    is_squared: bool = False,
) -> Seats[Name] | SeatsByPlace:
    """Divide ``seats`` by a divisor method (highest averages).

    A name that has ``k`` seats claims its next one with ``votes / signpost(k)``. The
    highest claims get the seats. The signposts are what one method differs in from
    another (Pukelsheim.ProportionalRepresentationApportionment.2017,
    Balinski.FairRepresentationMeeting.2001).

    With ``is_squared`` the function gives the square of the signpost, and the squares of
    the claims are compared: the order is the same, and no root has to be taken.
    """
    names, exact = split_names(votes)
    seats = index(seats)  # a whole number, also one of NumPy
    if seats < 0 or not any(exact):
        raise ValueError(f"cannot divide {seats} seats among {sum(exact)} votes")
    signposts = [get_signpost(number) for number in range(seats)]
    # a signpost of zero makes a claim that comes before every other
    claims = []
    for place, count in enumerate(exact):
        weight = count**2 if is_squared else count
        if weight:  # who has no votes claims nothing
            claims += [
                (not post, weight / post if post else Fraction(0), place) for post in signposts
            ]
    claims.sort(key=lambda claim: claim[:2], reverse=True)
    result = [0] * len(exact)
    if not seats:
        return join_names(names, result, ())
    if len(claims) > seats and claims[seats - 1][:2] == claims[seats][:2]:
        cut = claims[seats][:2]
        for *claim, place in claims:  # those clearly above the cut have their seat
            if tuple(claim) > cut:
                result[place] += 1
        return join_names(names, result, [p for *claim, p in claims if tuple(claim) == cut])
    for _, _, place in claims[:seats]:
        result[place] += 1
    return join_names(names, result, ())


@overload
def compute_d_hondt(votes: Mapping[Name, Number], seats: int) -> Seats[Name]: ...
@overload
def compute_d_hondt(votes: Iterable[Number], seats: int) -> SeatsByPlace: ...
def compute_d_hondt(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int
) -> Seats[Name] | SeatsByPlace:
    """D'Hondt (Jefferson): votes over 1, 2, 3 and so on. Favours larger names.

    >>> compute_d_hondt({"a": 47, "b": 16, "c": 15, "d": 6}, 10)
    ({'a': 6, 'b': 2, 'c': 2, 'd': 0}, ())
    >>> compute_d_hondt({"a": 2, "b": 2, "c": 1}, 1)
    ({'a': 0, 'b': 0, 'c': 0}, ('a', 'b'))
    >>> compute_d_hondt([47, 16, 15, 6], 10)  # a list in, a list out
    ([6, 2, 2, 0], ())
    """
    return _divide_by_claims(votes, seats, lambda k: Fraction(k + 1))


@overload
def compute_sainte_lague(votes: Mapping[Name, Number], seats: int) -> Seats[Name]: ...
@overload
def compute_sainte_lague(votes: Iterable[Number], seats: int) -> SeatsByPlace: ...
def compute_sainte_lague(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int
) -> Seats[Name] | SeatsByPlace:
    """Sainte-Laguë (Webster): votes over 1, 3, 5 and so on. Favours neither side.

    >>> compute_sainte_lague({"a": 47, "b": 16, "c": 15, "d": 6}, 10)
    ({'a': 5, 'b': 2, 'c': 2, 'd': 1}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: k + Fraction(1, 2))


@overload
def compute_modified_sainte_lague(votes: Mapping[Name, Number], seats: int) -> Seats[Name]: ...
@overload
def compute_modified_sainte_lague(votes: Iterable[Number], seats: int) -> SeatsByPlace: ...
def compute_modified_sainte_lague(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int
) -> Seats[Name] | SeatsByPlace:
    """Sainte-Laguë with a harder first seat: votes over 1.4, 3, 5 and so on.

    >>> compute_modified_sainte_lague({"a": 60, "b": 28, "c": 12}, 4)
    ({'a': 3, 'b': 1, 'c': 0}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: k + Fraction(1, 2) if k else Fraction(7, 10))


@overload
def compute_danish(votes: Mapping[Name, Number], seats: int) -> Seats[Name]: ...
@overload
def compute_danish(votes: Iterable[Number], seats: int) -> SeatsByPlace: ...
def compute_danish(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int
) -> Seats[Name] | SeatsByPlace:
    """The Danish method: votes over 1, 4, 7 and so on. Favours smaller names.

    >>> compute_danish({"a": 60, "b": 28, "c": 12}, 5)
    ({'a': 3, 'b': 1, 'c': 1}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: k + Fraction(1, 3))


@overload
def compute_imperiali(votes: Mapping[Name, Number], seats: int) -> Seats[Name]: ...
@overload
def compute_imperiali(votes: Iterable[Number], seats: int) -> SeatsByPlace: ...
def compute_imperiali(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int
) -> Seats[Name] | SeatsByPlace:
    """Imperiali: votes over 2, 3, 4 and so on. Favours larger names more than D'Hondt.

    >>> compute_imperiali({"a": 60, "b": 28, "c": 12}, 5)
    ({'a': 4, 'b': 1, 'c': 0}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: Fraction(k + 2))


@overload
def compute_adams(votes: Mapping[Name, Number], seats: int) -> Seats[Name]: ...
@overload
def compute_adams(votes: Iterable[Number], seats: int) -> SeatsByPlace: ...
def compute_adams(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int
) -> Seats[Name] | SeatsByPlace:
    """Adams: every name with votes gets a first seat, then votes over 1, 2, 3 and so on.

    >>> compute_adams({"a": 90, "b": 9, "c": 1}, 5)
    ({'a': 3, 'b': 1, 'c': 1}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: Fraction(k))


@overload
def compute_dean(votes: Mapping[Name, Number], seats: int) -> Seats[Name]: ...
@overload
def compute_dean(votes: Iterable[Number], seats: int) -> SeatsByPlace: ...
def compute_dean(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int
) -> Seats[Name] | SeatsByPlace:
    """Dean: the signpost is the harmonic mean of the seats held and one more.

    >>> compute_dean({"a": 47, "b": 16, "c": 15, "d": 6}, 10)
    ({'a': 5, 'b': 2, 'c': 2, 'd': 1}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: k * (k + 1) / (k + Fraction(1, 2)))


@overload
def compute_huntington_hill(votes: Mapping[Name, Number], seats: int) -> Seats[Name]: ...
@overload
def compute_huntington_hill(votes: Iterable[Number], seats: int) -> SeatsByPlace: ...
def compute_huntington_hill(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int
) -> Seats[Name] | SeatsByPlace:
    """Huntington-Hill: the signpost is the geometric mean of the seats held and one more.

    >>> compute_huntington_hill({"a": 47, "b": 16, "c": 15, "d": 6}, 10)
    ({'a': 5, 'b': 2, 'c': 2, 'd': 1}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: Fraction(k * (k + 1)), is_squared=True)


@overload
def compute_macau(votes: Mapping[Name, Number], seats: int) -> Seats[Name]: ...
@overload
def compute_macau(votes: Iterable[Number], seats: int) -> SeatsByPlace: ...
def compute_macau(
    votes: Mapping[Name, Number] | Iterable[Number], seats: int
) -> Seats[Name] | SeatsByPlace:
    """The method of Macau: votes over 1, 2, 4, 8 and so on. Holds larger names back.

    >>> compute_macau({"a": 60, "b": 28, "c": 12}, 5)
    ({'a': 3, 'b': 2, 'c': 0}, ())
    """
    return _divide_by_claims(votes, seats, lambda k: Fraction(2**k))


@overload
def compute_by_divisors(
    votes: Mapping[Name, Number], seats: int, *, get_divisor: Callable[[int], Number]
) -> Seats[Name]: ...
@overload
def compute_by_divisors(
    votes: Iterable[Number], seats: int, *, get_divisor: Callable[[int], Number]
) -> SeatsByPlace: ...
def compute_by_divisors(
    votes: Mapping[Name, Number] | Iterable[Number],
    seats: int,
    *,
    get_divisor: Callable[[int], Number],
) -> Seats[Name] | SeatsByPlace:
    """A divisor method with divisors of your own.

    Parameters
    ----------
    votes : mapping or iterable of numbers
        The votes per name, or in a list or array.
    seats : int
        The seats to divide.
    get_divisor : callable
        The divisor of a name that has ``k`` seats and claims its next one, counted
        from 0. With 0 the claim comes before every other. The divisors must not fall.

    Raises
    ------
    ValueError
        If a divisor is negative or smaller than the one before it.

    Examples
    --------
    >>> def get_divisor(k):  # Sainte-Laguë with a first divisor of 1.2
    ...     return 2 * k + 1 if k else 1.2
    >>> compute_by_divisors({"a": 60, "b": 28, "c": 12}, 5, get_divisor=get_divisor)
    ({'a': 3, 'b': 1, 'c': 1}, ())
    """
    divisors = [get_exact(get_divisor(number)) for number in range(index(seats))]
    if any(later < earlier for earlier, later in pairwise([Fraction(0), *divisors])):
        raise ValueError("the divisors must not be negative and must not fall")
    return _divide_by_claims(votes, seats, divisors.__getitem__)
