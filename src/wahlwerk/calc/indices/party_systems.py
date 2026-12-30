"""How many parties count, by their votes or by their seats."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from fractions import Fraction

from wahlwerk.calc.indices.disproportionality import Counts, compute_loosemore_hanby
from wahlwerk.calc.numbers import Name, Number, compute_shares, split_names

__all__ = [
    "compute_competitiveness",
    "compute_concentration",
    "compute_effective_number",
    "compute_golosov",
    "compute_nationalization",
    "compute_nationalization_golosov",
    "compute_system_nationalization",
    "compute_volatility",
]


def compute_effective_number(counts: Counts) -> Fraction:
    """The effective number of parties (Laakso.EffectiveNumberParties.1979).

    One over the sum of the squared shares: equal parties count in full, small ones little.

    >>> compute_effective_number({"a": 50, "b": 30, "c": 20})
    Fraction(50, 19)
    """
    return 1 / sum((share**2 for share in compute_shares(split_names(counts)[1])), Fraction(0))


def compute_golosov(counts: Counts) -> Fraction:
    """The effective number of parties after Golosov.EffectiveNumberParties.2010.

    It gives a lower number than :func:`compute_effective_number` where one party is
    much larger than the rest.

    >>> compute_golosov({"a": 1, "b": 1, "c": 1})
    Fraction(3, 1)
    """
    shares = [share for share in compute_shares(split_names(counts)[1]) if share]
    largest = max(shares)
    return sum((share / (share + largest**2 - share**2) for share in shares), Fraction(0))


def _get_two_largest(counts: Counts) -> tuple[Fraction, Fraction]:
    shares = sorted(compute_shares(split_names(counts)[1]), reverse=True)
    if len(shares) < 2:
        raise ValueError("this index compares the two largest parties, got only one")
    return shares[0], shares[1]


def compute_concentration(counts: Counts) -> Fraction:
    """The share of the two largest parties together.

    >>> compute_concentration({"a": 50, "b": 30, "c": 20})
    Fraction(4, 5)
    """
    return sum(_get_two_largest(counts), Fraction(0))


def compute_competitiveness(counts: Counts) -> Fraction:
    """1 less the lead of the largest party: 1 where the two largest are equal.

    >>> compute_competitiveness({"a": 50, "b": 30, "c": 20})
    Fraction(4, 5)
    """
    largest, second = _get_two_largest(counts)
    return 1 - (largest - second)


def compute_volatility(before: Counts, after: Counts) -> Fraction:
    """The share that changed sides between two elections (Pedersen.DynamicsEuropeanParty.1979).

    Half the sum of all differences between the shares. Both sides list the same
    parties; one that is new or gone has 0 on the other side.

    >>> compute_volatility({"a": 50, "b": 50, "c": 0}, {"a": 50, "b": 30, "c": 20})
    Fraction(1, 5)
    """
    return compute_loosemore_hanby(before, after)  # the same formula on other counts


def compute_nationalization(shares: Counts) -> Fraction:
    """How evenly one party is spread over the units.

    The score of Jones.NationalizationPartiesParty.2003: 1 less the Gini coefficient of its
    vote shares. Every unit weighs the same, whatever its size. 1 is the same share
    everywhere. All votes in one of n units is 1/n, not 0.

    Parameters
    ----------
    shares : mapping or iterable of numbers
        The vote share of the party in each unit.

    Examples
    --------
    >>> compute_nationalization({"north": 0.4, "south": 0.2})
    Fraction(5, 6)
    """
    exact = sorted(split_names(shares)[1])
    number, total = len(exact), sum(exact)
    if not total:
        raise ValueError("a party without votes in any unit is spread in no way")
    ranked = sum((rank * share for rank, share in enumerate(exact, start=1)), Fraction(0))
    return 1 - (2 * ranked / (number * total) - Fraction(number + 1, number))


def compute_nationalization_golosov(shares: Counts) -> Fraction:
    """The same question after Golosov: 0 is all votes in one unit, 1 the same everywhere.

    The effective number of units, set to run from 0 to 1
    (Golosov.PartySystemNationalization.2016, equation 4). The parameters are those of
    :func:`compute_nationalization`, with at least two units.

    >>> compute_nationalization_golosov({"north": 0.4, "south": 0.2})
    Fraction(4, 5)
    """
    exact = split_names(shares)[1]
    if len(exact) < 2:
        raise ValueError("this index needs at least two units")
    return (compute_effective_number(exact) - 1) / (len(exact) - 1)


def compute_system_nationalization(
    votes: Mapping[Name, Mapping[str, Number]] | Iterable[Mapping[str, Number]],
    *,
    get_score: Callable[[list[Fraction]], Fraction] = compute_nationalization,
) -> Fraction:
    """How evenly all parties are spread, each weighed by its share of all votes.

    Parameters
    ----------
    votes : mapping or iterable of mappings
        The votes per party in each unit. Every unit lists the same parties.
    get_score : callable
        The score of one party from its shares in the units:
        :func:`compute_nationalization` or :func:`compute_nationalization_golosov`.

    Examples
    --------
    >>> compute_system_nationalization([{"a": 40, "b": 60}, {"a": 20, "b": 80}])
    Fraction(9, 10)
    """
    units = list(votes.values()) if isinstance(votes, Mapping) else list(votes)
    if not units:
        raise ValueError("expected at least one unit, got none")
    parties = list(units[0])
    if any(set(unit) != set(parties) for unit in units):
        raise ValueError("every unit must list the same parties, one without votes with 0")
    shares = [compute_shares(unit) for unit in units]
    totals = compute_shares(
        {party: sum(split_names([unit[party] for unit in units])[1]) for party in parties}
    )
    return sum(
        (
            get_score([unit[party] for unit in shares]) * weight
            for party, weight in totals.items()
            if weight  # who has no votes at all weighs nothing
        ),
        Fraction(0),
    )
