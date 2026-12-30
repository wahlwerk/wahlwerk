"""How much power a number of seats gives."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from fractions import Fraction
from typing import overload

from wahlwerk.calc.majorities import compute_majority_needed
from wahlwerk.calc.numbers import Name, Number, get_exact, split_names

__all__ = ["compute_shapley_shubik"]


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
    total, number = sum(exact), len(exact)
    goal = Fraction(compute_majority_needed(total)) if needed is None else get_exact(needed)
    if not 0 < goal <= total:
        raise ValueError(f"{goal} votes are not reached by {total} seats")
    result = []
    for place, own in enumerate(exact):
        # groups of the others by (members, seats): how many there are of each
        groups = {(0, Fraction(0)): 1}
        for count in exact[:place] + exact[place + 1 :]:
            for (members, held), ways in list(groups.items()):
                key = (members + 1, held + count)
                groups[key] = groups[key] + ways if key in groups else ways
        # the party decides where the group before it falls short and it fills the gap
        orders = sum(
            ways * math.factorial(members) * math.factorial(number - members - 1)
            for (members, held), ways in groups.items()
            if held < goal <= held + own
        )
        result.append(Fraction(orders, math.factorial(number)))
    return result if names is None else dict(zip(names, result, strict=True))
