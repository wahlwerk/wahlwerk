"""The tools of stage 7 give the same numbers as wahlwerk on the same input.

What apportionment, powerindex and poli-sci-kit give is stored in ``numbers.json``, with
the version it came from (``make_numbers.py``). electoral is written in R and is not run:
its functions are met on the examples of its documentation, with the numbers its formulas
give there, worked out by hand. Where wahlwerk differs on purpose, the test says so.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from wahlwerk import calc
from wahlwerk.draw import draw_disproportionality, draw_shares

NUMBERS = json.loads(Path(__file__).with_name("numbers.json").read_text(encoding="utf-8"))
Case = dict[str, Any]
Method = Callable[[list[int], int], tuple[list[int], tuple[int, ...]]]


def compute_near(values: list[Fraction]) -> Any:
    """The fractions as the floats a tool gives, within the precision of a float."""
    return pytest.approx([float(value) for value in values], rel=1e-9)


# ===========================================================
# apportionment
# ===========================================================
METHODS: dict[str, Method] = {
    "quota": calc.compute_quota_method,
    "largest_remainder": calc.compute_largest_remainder,
    "dhondt": calc.compute_d_hondt,
    "saintelague": calc.compute_sainte_lague,
    "modified_saintelague": calc.compute_modified_sainte_lague,
    "huntington": calc.compute_huntington_hill,
    "adams": calc.compute_adams,
    "dean": calc.compute_dean,
}


@pytest.mark.parametrize("case", NUMBERS["apportionment"])
def test_apportionment(case: Case) -> None:
    votes, seats = case["votes"], case["seats"]
    assert set(case["methods"]) == set(METHODS)  # none is left out
    for name, given in case["methods"].items():
        assert METHODS[name](votes, seats) == (given, ()), name
    # its threshold sets the votes of a smaller party to 0
    passed = calc.compute_passing_share(votes, 0.05)
    counted = [count if place in passed else 0 for place, count in enumerate(votes)]
    assert calc.compute_quota_method(counted, seats) == (case["quota_with_threshold"], ())
    outside = calc.compute_outside_quota(votes, calc.compute_d_hondt(votes, seats)[0])
    assert (not outside) == case["d_hondt_within_quota"]


def test_a_tie_that_apportionment_gives_to_the_first_party_is_a_result_here() -> None:
    assert calc.compute_quota_method([50, 50], 3) == ([1, 1], (0, 1))


# ===========================================================
# powerindex
# ===========================================================
GAMES = [case for case in NUMBERS["powerindex"] if "needed" in case]
ESTATES = [case for case in NUMBERS["powerindex"] if "amount" in case]


@pytest.mark.parametrize("case", GAMES)
def test_powerindex(case: Case) -> None:
    seats: list[int] = case["seats"]
    needed: int = case["needed"]
    assert compute_near(calc.compute_banzhaf(seats, needed=needed)) == case["banzhaf"]
    assert compute_near(calc.compute_shapley_shubik(seats, needed=needed)) == case["shapley_shubik"]
    assert compute_near(calc.compute_shares(seats)) == case["shares"]


@pytest.mark.parametrize("case", ESTATES)
def test_powerindex_contested_garment(case: Case) -> None:
    claims: list[int] = case["claims"]
    parts = calc.compute_contested_garment(claims, case["amount"])
    assert compute_near(parts) == case["garment"]


def test_a_party_that_wins_alone_leaves_power_to_the_rest() -> None:
    # Three seats of six are enough here, so the first party wins alone, but the other two
    # win together as well. powerindex gives all power to the first. By the definition the
    # others are decisive once each, and the first three times.
    assert calc.compute_banzhaf([3, 2, 1], needed=3) == [
        Fraction(3, 5),
        Fraction(1, 5),
        Fraction(1, 5),
    ]


def test_the_pie_of_powerindex_has_a_counterpart() -> None:
    power = calc.compute_banzhaf({"a": 4, "b": 3, "c": 2, "d": 1}, needed=6)
    assert ">a 41.7 %</text>" in draw_shares(power)


# ===========================================================
# electoral
# ===========================================================
VOTES = [100, 150, 60]  # the two examples of its documentation
MORE_VOTES = [100, 150, 60, 80, 160]


@pytest.mark.parametrize(
    ("quota", "few", "many"),
    [
        # 310 votes for 5 seats and 550 votes for 15 seats, divided by hand
        (calc.compute_hare_quota, [2, 2, 1], [3, 4, 2, 2, 4]),
        (calc.compute_droop_quota, [2, 2, 1], [3, 4, 2, 2, 4]),
        (calc.compute_hagenbach_bischoff_quota, [2, 2, 1], [3, 4, 2, 2, 4]),
        (calc.compute_imperiali_quota, None, [3, 4, 1, 2, 5]),
        (calc.compute_modified_imperiali_quota, None, [3, 4, 1, 2, 5]),
    ],
)
def test_electoral_quotas(quota: calc.Quota, few: list[int] | None, many: list[int]) -> None:
    assert calc.compute_largest_remainder(MORE_VOTES, 15, quota=quota) == (many, ())
    if few is not None:
        assert calc.compute_largest_remainder(VOTES, 5, quota=quota) == (few, ())
        return
    # electoral hands out 6 of 5 seats here and prints a message
    with pytest.raises(ValueError, match="gives 6 seats, but there are 5"):
        calc.compute_largest_remainder(VOTES, 5, quota=quota)


# the divisors of electoral for the n-th seat of a party, as its source writes them
ELECTORAL: dict[str, tuple[Callable[[int], float], Method]] = {
    "dhondt": (lambda n: n, calc.compute_d_hondt),
    "webster": (lambda n: 2 * n - 1, calc.compute_sainte_lague),
    "danish": (lambda n: 3 * n - 2, calc.compute_danish),
    "imperiali": (lambda n: n + 1, calc.compute_imperiali),
    "mod-saint-lague": (
        lambda n: (10 * n - 5) / 7 if n > 1 else 1,
        calc.compute_modified_sainte_lague,
    ),
    "equal-proportions": (lambda n: math.sqrt(n * (n - 1)), calc.compute_huntington_hill),
    "adams": (lambda n: n - 1, calc.compute_adams),
}


def divide_like_electoral(
    votes: list[int], seats: int, get_divisor: Callable[[int], float]
) -> list[int]:
    """Give the seats to the largest quotients, one over 0 first; a tie at the end stays open."""
    quotients = [
        (count / get_divisor(n) if get_divisor(n) else math.inf, place)
        for place, count in enumerate(votes)
        for n in range(1, seats + 1)
    ]
    winners = [
        place
        for value, place in quotients
        if sum(other >= value for other, _ in quotients) <= seats
    ]
    return [winners.count(place) for place in range(len(votes))]


@pytest.mark.parametrize("name", ELECTORAL)
def test_electoral_divisors(name: str) -> None:
    get_divisor, method = ELECTORAL[name]
    for votes, seats in ((VOTES, 7), (MORE_VOTES, 13), ([371, 208, 110, 84, 64, 59], 83)):
        assert method(votes, seats)[0] == divide_like_electoral(votes, seats, get_divisor)


def test_two_methods_of_electoral_have_no_free_first_seat() -> None:
    # What it calls dean and hill-huntington begins with the divisor of the second seat, so
    # a small party can stay without a seat. The usual methods give everyone a first one.
    votes, seats = [900, 90, 10], 5
    dean = calc.compute_by_divisors(
        votes, seats, get_divisor=lambda k: Fraction(2 * (k + 1) * (k + 2), 2 * k + 3)
    )
    hill = calc.compute_by_divisors(
        votes, seats, get_divisor=lambda k: math.sqrt((k + 1) * (k + 2))
    )
    assert dean == (
        divide_like_electoral(votes, seats, lambda n: n * (n + 1) / (n + 0.5)),
        (),
    )
    assert hill == (divide_like_electoral(votes, seats, lambda n: math.sqrt(n * (n + 1))), ())
    assert dean == hill == ([5, 0, 0], ())
    assert calc.compute_dean(votes, seats) == ([3, 1, 1], ())
    assert calc.compute_huntington_hill(votes, seats) == ([3, 1, 1], ())


def test_electoral_does_not_round_the_droop_quota() -> None:
    def compute_quota(total: Fraction, seats: int) -> Fraction:
        return (total + seats + 1) / (seats + 1)

    # its quota can be handed in, and gives its seats
    assert calc.compute_largest_remainder(MORE_VOTES, 15, quota=compute_quota) == (
        [3, 4, 2, 2, 4],
        (),
    )
    assert compute_quota(Fraction(550), 15) == Fraction(566, 16)
    assert calc.compute_droop_quota(550, 15) == 35


def test_electoral_quotas_and_remainders() -> None:
    # who has less than half a quota is out: 32 of 320 votes for 5 seats
    votes, seats = [*VOTES, 10], 5
    passed = calc.compute_passing_share(votes, Fraction(1, 2 * seats))
    assert passed == (0, 1, 2)
    assert calc.compute_largest_remainder([votes[place] for place in passed], seats) == (
        [2, 2, 1],
        (),
    )


def test_electoral_scores_of_a_party_system() -> None:
    assert calc.compute_volatility(VOTES, [80, 120, 100]) == Fraction(13, 93)
    assert calc.compute_concentration(VOTES) == Fraction(25, 31)
    assert calc.compute_competitiveness(VOTES) == Fraction(26, 31)
    assert calc.compute_effective_number(VOTES) == Fraction(961, 361)
    assert calc.compute_golosov(VOTES) == 1 + Fraction(62, 87) + Fraction(62, 125)


def test_electoral_nationalization_of_a_party() -> None:
    low, high = Fraction("0.467265"), Fraction("0.542505")
    # of two shares the Gini coefficient is their difference over twice their sum
    assert calc.compute_nationalization([high, low]) == 1 - (high - low) / (2 * (high + low))
    # and two units are worth (sum of the shares)^2 over the sum of the squares
    assert calc.compute_nationalization_golosov([high, low]) == 2 * high * low / (high**2 + low**2)


def test_electoral_nationalization_of_a_system() -> None:
    first, second = [66389, 55372, 20319], [28156, 18790, 4954]
    expected = {"gini": Fraction(0), "golosov": Fraction(0)}
    for one, two in zip(first, second, strict=True):
        a, b = Fraction(one, sum(first)), Fraction(two, sum(second))
        weight = Fraction(one + two, sum(first) + sum(second))
        expected["gini"] += weight * (1 - abs(a - b) / (2 * (a + b)))
        expected["golosov"] += weight * 2 * a * b / (a**2 + b**2)
    provinces = [dict(zip("123", votes, strict=True)) for votes in (first, second)]
    assert calc.compute_system_nationalization(provinces) == expected["gini"]
    score = calc.compute_nationalization_golosov
    assert calc.compute_system_nationalization(provinces, get_score=score) == expected["golosov"]


# ===========================================================
# poli-sci-kit
# ===========================================================
POLI = NUMBERS["poli-sci-kit"]
QUOTAS = {
    "Hare": calc.compute_hare_quota,
    "Droop": calc.compute_droop_quota,
    "Hagenbach–Bischoff": calc.compute_hagenbach_bischoff_quota,
}
AVERAGES: dict[str, Method] = {
    "Jefferson": calc.compute_d_hondt,
    "Webster": calc.compute_sainte_lague,
    "Huntington-Hill": calc.compute_huntington_hill,
}


@pytest.mark.parametrize("case", POLI["elections"])
def test_poli_sci_kit_methods(case: Case) -> None:
    votes, seats = case["votes"], case["seats"]
    for name, given in case["quotas"].items():
        found = calc.compute_largest_remainder(votes, seats, quota=QUOTAS[name])
        assert found == (given, ()), name
    for name, given in case["averages"].items():
        assert AVERAGES[name](votes, seats) == (given, ()), name
    passed = calc.compute_passing_share(votes, 0.05)
    counted = [count if place in passed else 0 for place, count in enumerate(votes)]
    assert calc.compute_sainte_lague(counted, seats) == (case["with_threshold"], ())
    # its modifier stands for the divisor of the first two seats, not only of the first
    assert calc.compute_by_divisors(
        votes, seats, get_divisor=lambda k: 2 * k + 1 if k > 1 else 1.4
    ) == (case["with_modifier"], ())
    if case["with_minimum"] is not None:
        assert calc.compute_with_minimum(votes, seats, method=calc.compute_d_hondt, minimum=2) == (
            case["with_minimum"],
            (),
        )
    assert calc.compute_with_bonus(
        votes, seats, method=calc.compute_d_hondt, bonus=math.ceil(seats / 2)
    ) == (case["with_bonus"], ())
    assert list(calc.compute_outside_quota(votes, case["d_hondt"])) == case["quota_condition"]


@pytest.mark.parametrize("case", POLI["elections"])
def test_poli_sci_kit_disproportionality(case: Case) -> None:
    votes: list[int] = case["votes"]
    seats: list[int] = case["d_hondt"]
    total: int = case["seats"]
    index = case["disproportionality"]
    same: dict[str, Callable[[list[int], list[int]], float | Fraction]] = {
        "Gallagher": calc.compute_gallagher,
        "Loosemore–Hanby": calc.compute_loosemore_hanby,
        "Rae": calc.compute_rae,
        "Sainte-Laguë": calc.compute_sainte_lague_index,
        "d’Hondt": calc.compute_d_hondt_index,
    }
    assert set(index) - set(same) == {"Rose", "Cox-Shugart"}
    for name, compute_index in same.items():
        assert float(compute_index(votes, seats)) == pytest.approx(index[name], rel=1e-9), name
    # it takes a fraction from 100 for Rose, where 1 is the whole
    assert float(calc.compute_rose(votes, seats)) == pytest.approx(index["Rose"] - 99)
    # its slope is that of seats over votes, ours that of seat shares over vote shares
    slope = calc.compute_cox_shugart(votes, seats) * total / sum(votes)
    assert float(slope) == pytest.approx(index["Cox-Shugart"], rel=1e-9)


@pytest.mark.parametrize("case", POLI["elections"])
def test_poli_sci_kit_weights(case: Case) -> None:
    votes: list[int] = case["votes"]
    seats: list[int] = case["d_hondt"]
    total: int = case["seats"]
    assert compute_near(calc.compute_ideal_seats(votes, total)) == case["ideal"]
    ratios = calc.compute_advantages(votes, seats)
    assert compute_near(ratios) == case["advantage"]
    # the errors it adds up, weighed by the votes and not weighed
    weighed = calc.compute_sainte_lague_index(votes, seats)
    plain = sum(((ratio - 1) ** 2 for ratio in ratios), Fraction(0))
    assert compute_near([weighed, plain]) == case["advantage_error"]
    if case["votes_per_seat"] is None:
        with pytest.raises(ValueError, match="a name without seats"):
            calc.compute_votes_per_seat(votes, seats)
        return
    weights = calc.compute_votes_per_seat(votes, seats)
    assert compute_near(weights) == case["votes_per_seat"]
    errors = [(weight - Fraction(sum(votes), total)) ** 2 for weight in weights]
    shares = calc.compute_shares(votes)
    weighed = sum((s * e for s, e in zip(shares, errors, strict=True)), Fraction(0))
    assert compute_near([weighed, sum(errors, Fraction(0))]) == case["votes_per_seat_error"]


@pytest.mark.parametrize("case", POLI["elections"])
def test_poli_sci_kit_diversity(case: Case) -> None:
    votes = case["votes"]
    found = {
        "Shannon": calc.compute_entropy(votes),
        "Renyi": calc.compute_renyi(votes, 3),
        "Simpson": float(1 - calc.compute_fractionalization(votes)),
        "Gini-Simpson": float(calc.compute_fractionalization(votes)),
        "Berger-Parker": float(calc.compute_largest_share(votes)),
        "Effective": calc.compute_effective_number_of_order(votes, 3),
    }
    assert found == pytest.approx(case["diversity"], rel=1e-9)
    numbers = {
        "Laakso-Taagepera": float(calc.compute_effective_number(votes)),
        "Golosov": float(calc.compute_golosov(votes)),
        "Inverse-Simpson": 1 / calc.compute_entropy(votes),  # so it is defined there
    }
    assert numbers == pytest.approx(case["effective"], rel=1e-9)


def test_poli_sci_kit_growth() -> None:
    # the Alabama paradox: with 11 seats instead of 10 the third party loses one. The tool
    # says that the check fails and leaves open where.
    votes = [6, 6, 2]
    before, after = (calc.compute_largest_remainder(votes, seats)[0] for seats in (10, 11))
    assert (before, after) == ([4, 4, 2], [5, 5, 1])
    assert calc.compute_losers(before, after) == (2,)
    assert not POLI["seat_monotony_passed"]
    lost = calc.compute_losers_despite_votes([50, 50], [3, 2], [51, 60], [2, 3])
    assert list(lost) == POLI["share_monotony"]


def test_the_threshold_of_poli_sci_kit_has_to_be_passed_and_ours_reached() -> None:
    assert calc.compute_passing_share([95, 5], 0.05) == (0, 1)  # there the second is out


def test_the_bar_plot_of_poli_sci_kit_has_a_counterpart() -> None:
    drawing = draw_disproportionality({"a": 60, "b": 40}, {"a": 7, "b": 3})
    assert ">+10.0</text>" in drawing and ">−10.0</text>" in drawing
