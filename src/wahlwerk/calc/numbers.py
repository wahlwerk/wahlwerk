"""What the calculations accept: names or a plain list, and any kind of number.

Votes and seats come in as a mapping from a name to a number, or as a list, a tuple, an
array or a column of a table. The numbers may be ``int``, ``float``, ``Fraction``,
``Decimal`` or those of NumPy. They are made exact here, once, and everything after that
is computed in fractions.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from decimal import Decimal
from fractions import Fraction
from numbers import Rational
from typing import TypeVar, overload

__all__ = [
    "MethodByPlace",
    "Name",
    "Number",
    "Seats",
    "SeatsByPlace",
    "compute_shares",
    "get_exact",
    "join_names",
    "name_values",
    "split_names",
]

Name = TypeVar("Name", bound=Hashable)
"""What the votes are counted for: a party, a candidate, a state."""

Number = int | float | Fraction | Decimal
"""Any real number. A number of NumPy works as well."""

Seats = tuple[dict[Name, int], tuple[Name, ...]]
"""The seats per name, and the names in a tie."""

SeatsByPlace = tuple[list[int], tuple[int, ...]]
"""The seats in the order of the votes, and the places in a tie, counted from 0."""

MethodByPlace = Callable[[list[Fraction], int], SeatsByPlace]
"""A method that divides seats among votes in a list, such as ``compute_d_hondt``."""

Value = TypeVar("Value")


def get_exact(value: Number) -> Fraction:
    """The number as a fraction. A float counts as the decimal it is written as.

    ``0.05`` is stored by the computer as a little more than 5/100. Here it is 5/100, so
    a party with exactly 5 % passes a threshold of ``0.05``. One third has no such
    decimal: write ``Fraction(1, 3)``.

    Raises
    ------
    ValueError
        If the value is no finite number.

    Examples
    --------
    >>> get_exact(0.05)
    Fraction(1, 20)
    >>> get_exact(Decimal("47.5"))
    Fraction(95, 2)
    """
    if isinstance(value, Rational):  # int, Fraction and the whole numbers of NumPy
        return Fraction(int(value.numerator), int(value.denominator))
    try:
        return Fraction(str(value))
    except ValueError:
        raise ValueError(f"expected a finite number, got {value!r}") from None


def split_names(
    counts: Mapping[Name, Number] | Iterable[Number],
) -> tuple[list[Name] | None, list[Fraction]]:
    """The names, or None for a plain list, and the numbers in the same order.

    Raises
    ------
    ValueError
        If there is no number at all, or one is negative or not finite.
    """
    names = list(counts) if isinstance(counts, Mapping) else None
    values = counts.values() if isinstance(counts, Mapping) else counts
    exact = [get_exact(value) for value in values]
    if not exact:
        raise ValueError("expected at least one number, got none")
    if min(exact) < 0:
        place = exact.index(min(exact))
        raise ValueError(
            f"a count is never negative, got {float(exact[place])} for "
            f"{names[place] if names else f'place {place}'!r}"
        )
    return names, exact


def join_names(
    names: Sequence[Name] | None, seats: list[int], tied: Sequence[int]
) -> Seats[Name] | SeatsByPlace:
    """The result in the form the votes came in: by name, or in their order."""
    if names is None:
        return seats, tuple(tied)
    return dict(zip(names, seats, strict=True)), tuple(names[place] for place in tied)


def name_values(
    names: Sequence[Name] | None, values: list[Value]
) -> dict[Name, Value] | list[Value]:
    """The values in the form the numbers came in: by name, or in their order."""
    return values if names is None else dict(zip(names, values, strict=True))


@overload
def compute_shares(counts: Mapping[Name, Number]) -> dict[Name, Fraction]: ...
@overload
def compute_shares(counts: Iterable[Number]) -> list[Fraction]: ...
def compute_shares(
    counts: Mapping[Name, Number] | Iterable[Number],
) -> dict[Name, Fraction] | list[Fraction]:
    """Each count as a share of their sum.

    >>> compute_shares({"a": 3, "b": 1})
    {'a': Fraction(3, 4), 'b': Fraction(1, 4)}
    """
    names, exact = split_names(counts)
    total = sum(exact)
    if not total:
        raise ValueError("a share cannot be taken of counts that are all 0")
    return name_values(names, [count / total for count in exact])
