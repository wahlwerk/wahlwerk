"""How much power a number of seats gives."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from fractions import Fraction
from typing import overload

from wahlwerk.calc.majorities import compute_majority_needed
from wahlwerk.calc.numbers import Name, Number, get_exact, name_values, split_names

__all__ = ["compute_banzhaf", "compute_banzhaf_chance", "compute_shapley_shubik"]


def _get_goal(exact: list[Fraction], needed: Number | None) -> Fraction:
    """The votes a decision needs: more than half of all seats, or what is asked for."""
    total = sum(exact)
    goal = Fraction(compute_majority_needed(total)) if needed is None else get_exact(needed)
    if not 0 < goal <= total:
        raise ValueError(f"{goal} votes are not reached by {total} seats")
    return goal


def _count_tipped(exact: list[Fraction], goal: Fraction) -> list[dict[int, int]]:
    """Per party the groups of the others that fall short and win with it, by their size."""
    result = []
    for place, own in enumerate(exact):
        # groups of the others by (members, seats): how many there are of each
        groups = {(0, Fraction(0)): 1}
        for count in exact[:place] + exact[place + 1 :]:
            for (members, held), ways in list(groups.items()):
                key = (members + 1, held + count)
                groups[key] = groups[key] + ways if key in groups else ways
        tipped = dict.fromkeys(range(len(exact)), 0)
        for (members, held), ways in groups.items():
            if held < goal <= held + own:
                tipped[members] += ways
        result.append(tipped)
    return result


@overload
def compute_shapley_shubik(
    seats: Mapping[Name, Number], *, needed: Number | None = None
) -> dict[Name, Fraction]: ...
@overload
def compute_shapley_shubik(
    seats: Iterable[Number], *, needed: Number | None = None
) -> list[Fraction]: ...
def compute_shapley_shubik(
    seats: Mapping[Name, Number] | Iterable[Number], *, needed: Number | None = None
) -> dict[Name, Fraction] | list[Fraction]:
    """How often a party tips a vote (Shapley.MethodEvaluatingDistribution.1954).

    The parties say yes one after the other, in every possible order. The one whose seats
    first reach ``needed`` decides. The index is the share of the orders it decides.

    Parameters
    ----------
    seats : mapping or iterable of numbers
        The seats per party, or in a list or array.
    needed : number, optional
        The votes a decision needs. More than half of all seats by default.

    Returns
    -------
    dict or list of Fraction
        The index per party, or in the order of the seats. The sum is 1.

    Raises
    ------
    ValueError
        If a number of seats is negative, or all seats together do not reach ``needed``.

    Examples
    --------
    >>> compute_shapley_shubik({"a": 50, "b": 49, "c": 1})
    {'a': Fraction(2, 3), 'b': Fraction(1, 6), 'c': Fraction(1, 6)}
    """
    names, exact = split_names(seats)
    number = len(exact)
    # a group of the others can stand before the party in this many orders
    result = [
        Fraction(
            sum(
                ways * math.factorial(members) * math.factorial(number - members - 1)
                for members, ways in tipped.items()
            ),
            math.factorial(number),
        )
        for tipped in _count_tipped(exact, _get_goal(exact, needed))
    ]
    return name_values(names, result)


@overload
def compute_banzhaf(
    seats: Mapping[Name, Number], *, needed: Number | None = None
) -> dict[Name, Fraction]: ...
@overload
def compute_banzhaf(seats: Iterable[Number], *, needed: Number | None = None) -> list[Fraction]: ...
def compute_banzhaf(
    seats: Mapping[Name, Number] | Iterable[Number], *, needed: Number | None = None
) -> dict[Name, Fraction] | list[Fraction]:
    """The share of all decisive votes that a party holds (Banzhaf, normalized).

    A party is decisive in a coalition that wins with it and loses without it. These cases
    are counted for every party and divided by the count of all parties together, so the
    index adds up to 1 (Banzhaf.WeightedVotingDoesnt.1964). The parameters are those of
    :func:`compute_shapley_shubik`.

    >>> compute_banzhaf({"a": 4, "b": 3, "c": 2, "d": 1}, needed=6)
    {'a': Fraction(5, 12), 'b': Fraction(1, 4), 'c': Fraction(1, 4), 'd': Fraction(1, 12)}
    """
    names, exact = split_names(seats)
    decisive = [sum(tipped.values()) for tipped in _count_tipped(exact, _get_goal(exact, needed))]
    return name_values(names, [Fraction(count, sum(decisive)) for count in decisive])


@overload
def compute_banzhaf_chance(
    seats: Mapping[Name, Number], *, needed: Number | None = None
) -> dict[Name, Fraction]: ...
@overload
def compute_banzhaf_chance(
    seats: Iterable[Number], *, needed: Number | None = None
) -> list[Fraction]: ...
def compute_banzhaf_chance(
    seats: Mapping[Name, Number] | Iterable[Number], *, needed: Number | None = None
) -> dict[Name, Fraction] | list[Fraction]:
    """How often a party is decisive if all others vote at random (Banzhaf, absolute).

    The same count as in :func:`compute_banzhaf`, divided by the number of coalitions the
    others can form. It does not add up to 1.

    >>> compute_banzhaf_chance({"a": 2, "b": 1, "c": 1})
    {'a': Fraction(3, 4), 'b': Fraction(1, 4), 'c': Fraction(1, 4)}
    """
    names, exact = split_names(seats)
    coalitions = 2 ** (len(exact) - 1)
    tipped = _count_tipped(exact, _get_goal(exact, needed))
    return name_values(names, [Fraction(sum(one.values()), coalitions) for one in tipped])
