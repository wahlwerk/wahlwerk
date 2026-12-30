"""An amount divided among claims that add up to more than it."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from fractions import Fraction
from typing import overload

from wahlwerk.calc.numbers import Name, Number, get_exact, name_values, split_names

__all__ = ["compute_contested_garment"]


def _give_equally(limits: list[Fraction], amount: Fraction) -> list[Fraction]:
    """Give everyone the same, but nobody more than their limit, until the amount is used."""
    result = [Fraction(0)] * len(limits)
    waiting = sorted(range(len(limits)), key=lambda place: limits[place])
    for number, place in enumerate(waiting):
        result[place] = min(limits[place], amount / (len(waiting) - number))
        amount -= result[place]
    return result


@overload
def compute_contested_garment(
    claims: Mapping[Name, Number], amount: Number
) -> dict[Name, Fraction]: ...
@overload
def compute_contested_garment(claims: Iterable[Number], amount: Number) -> list[Fraction]: ...
def compute_contested_garment(
    claims: Mapping[Name, Number] | Iterable[Number], amount: Number
) -> dict[Name, Fraction] | list[Fraction]:
    """Divide an amount by the contested garment rule of the Talmud.

    Up to half of all claims everyone gets the same, but nobody more than half of what they
    claim. Above that everyone loses the same, but nobody more than half. For two claims
    this means: what only one of them claims is theirs, and the rest is halved
    (Aumann.GameTheoreticAnalysis.1985).

    Parameters
    ----------
    claims : mapping or iterable of numbers
        What each one claims.
    amount : number
        What there is to divide. It need not be whole.

    Returns
    -------
    dict or list of Fraction
        The part of each. The sum is ``amount``.

    Raises
    ------
    ValueError
        If the amount is negative or more than all claims together.

    Examples
    --------
    >>> compute_contested_garment([1, Fraction(1, 2)], 1)
    [Fraction(3, 4), Fraction(1, 4)]
    >>> [int(part) for part in compute_contested_garment([100, 200, 300], 200)]
    [50, 75, 75]
    """
    names, exact = split_names(claims)
    given, total = get_exact(amount), sum(exact, Fraction(0))
    if not 0 <= given <= total:
        raise ValueError(f"claims of {total} cannot divide {given}")
    halves = [claim / 2 for claim in exact]
    if 2 * given <= total:
        return name_values(names, _give_equally(halves, given))
    lost = _give_equally(halves, total - given)  # the same rule for what is missing
    return name_values(names, [claim - loss for claim, loss in zip(exact, lost, strict=True)])
