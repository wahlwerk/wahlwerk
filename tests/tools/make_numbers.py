# /// script
# requires-python = ">=3.12"
# dependencies = ["apportionment==1.0", "powerindex==0.3.5", "poli-sci-kit==2.0.9"]
# ///
"""Run the tools of stage 7 on fixed inputs and store what they give in ``numbers.json``.

The tests read the file, so wahlwerk does not depend on the tools. Make it again with::

    uv run --no-project --python 3.13 tests/tools/make_numbers.py

The numbers of electoral are not made here. It is written in R, which this project does
not use; its test takes the examples and formulas of its documentation.
"""

from __future__ import annotations

import contextlib
import io
import json
import random
from importlib.metadata import version
from pathlib import Path
from typing import Any

import pandas as pd  # type: ignore[import-untyped, import-not-found, unused-ignore]
from apportionment import methods as ap  # type: ignore[import-not-found]
from poli_sci_kit.appointment import checks, metrics  # type: ignore[import-not-found]
from poli_sci_kit.appointment import methods as psk
from powerindex import Game  # type: ignore[import-not-found]


def draw_votes(seed: int, number: int) -> list[dict[str, Any]]:
    """Votes and seats drawn with a fixed seed. No two names have the same votes."""
    chance = random.Random(seed)
    cases = []
    for _ in range(number):
        votes = chance.sample(range(50, 100_000), chance.randint(3, 9))
        cases.append({"votes": votes, "seats": chance.randint(len(votes), 120)})
    return cases


def run_apportionment(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The seats of every method, with exact fractions where the tool has them."""
    return [
        case
        | {
            "methods": {
                method: ap.compute(method, case["votes"], case["seats"], fractions=True)
                for method in ap.METHODS
            },
            "quota_with_threshold": ap.compute(
                "quota", case["votes"], case["seats"], fractions=True, threshold=0.05
            ),
            "d_hondt_within_quota": ap.within_quota(
                case["votes"], ap.compute("dhondt", case["votes"], case["seats"], fractions=True)
            ),
        }
        for case in cases
    ]


def run_powerindex() -> list[dict[str, Any]]:
    """Both power indices and the contested garment rule."""
    result = []
    for needed, seats in [
        (6, [4, 3, 2, 1]),
        (4, [3, 2, 1, 1]),
        (8, [4, 4, 4, 2, 2, 1]),
        (49, [40, 23, 12, 9, 7, 6]),
        (65, [40, 23, 12, 9, 7, 6]),
    ]:
        game = Game(needed, seats)
        game.calc()
        result.append(
            {
                "needed": needed,
                "seats": seats,
                "banzhaf": game.banzhaf,
                "shapley_shubik": game.shapley_shubik,
                "shares": game.nominal,
            }
        )
    for amount in (100, 200, 300, 400, 500):
        game = Game(amount, [100, 200, 300], absolute=True)
        game.calc_contested_garment()
        result.append(
            {"amount": amount, "claims": [100, 200, 300], "garment": game.contested_garment}
        )
    return result


# The default rule for ties, "majority", raises an error in version 2.0.9 also where nothing
# is tied. No case here has a tie, so the other rule draws nothing.
RULE: Any = {"tie_break": "random"}
QUOTAS = ("Hare", "Droop", "Hagenbach–Bischoff")
AVERAGES = ("Jefferson", "Webster", "Huntington-Hill")
DISPROPORTIONALITY = (
    "Gallagher",
    "Loosemore–Hanby",
    "Rose",
    "Rae",
    "Sainte-Laguë",
    "d’Hondt",
    "Cox-Shugart",
)


def run_poli_sci_kit(cases: list[dict[str, Any]]) -> dict[str, Any]:
    """The methods, their options, and every index."""
    elections = []
    for case in cases:
        votes, seats = case["votes"], case["seats"]
        given = psk.highest_averages("Jefferson", votes, seats, **RULE)
        both = {"shares": votes, "allocations": given}
        elections.append(
            case
            | {
                "quotas": {q: psk.largest_remainder(q, votes, seats, **RULE) for q in QUOTAS},
                "averages": {a: psk.highest_averages(a, votes, seats, **RULE) for a in AVERAGES},
                "with_threshold": psk.highest_averages(
                    "Webster", votes, seats, allocation_threshold=0.05, **RULE
                ),
                "with_modifier": psk.highest_averages(
                    "Webster", votes, seats, modifier=1.4, **RULE
                ),
                "with_minimum": psk.highest_averages("Jefferson", votes, seats, min_alloc=2, **RULE)
                if 2 * len(votes) <= seats
                else None,
                "with_bonus": psk.highest_averages(
                    "Jefferson", votes, seats, majority_bonus=True, **RULE
                ),
                "d_hondt": given,
                "disproportionality": {
                    m: float(metrics.disproportionality_index(**both, metric_type=m))
                    for m in DISPROPORTIONALITY
                },
                "ideal": [metrics.ideal_share(v, sum(votes), seats) for v in votes],
                "advantage": [
                    metrics.alloc_to_share_ratio(v, sum(votes), s, seats)
                    for v, s in zip(votes, given, strict=True)
                ],
                "advantage_error": [
                    metrics.total_allocation_to_share_error(votes, given, proportional=p)
                    for p in (True, False)
                ],
                "votes_per_seat": [
                    metrics.representative_weight(v, s) for v, s in zip(votes, given, strict=True)
                ]
                if all(given)
                else None,
                "votes_per_seat_error": [
                    metrics.total_representative_weight_error(votes, given, proportional=p)
                    for p in (True, False)
                ]
                if all(given)
                else None,
                "diversity": {
                    name: metrics.diversity_index(votes, q, name)
                    for name, q in [
                        ("Shannon", None),
                        ("Renyi", 3),
                        ("Simpson", None),
                        ("Gini-Simpson", None),
                        ("Berger-Parker", None),
                        ("Effective", 3),
                    ]
                },
                "effective": {
                    name: metrics.effective_number_of_groups([v / sum(votes) for v in votes], name)
                    for name in ("Laakso-Taagepera", "Golosov", "Inverse-Simpson")
                },
                "quota_condition": sorted(report)
                if (report := checks.quota_condition(votes, given)) is not True
                else [],
            }
        )
    # the Alabama paradox: 6, 6 and 2 votes for 10 and for 11 seats, by largest remainder
    growth = pd.DataFrame({"10": [4, 4, 2], "11": [5, 5, 1]})
    report = checks.consistency_condition(df_seats=growth, check_type="seat_monotony")
    votes_grow = pd.DataFrame({"old": [50, 50], "new": [51, 60]})
    seats_grow = pd.DataFrame({"old": [3, 2], "new": [2, 3]})
    report_votes = checks.consistency_condition(votes_grow, seats_grow, "share_monotony")
    return {
        "elections": elections,
        "seat_monotony_passed": report is True,
        "share_monotony": [int(row) for row in report_votes.index],
    }


def main() -> None:
    """Write the file beside this script."""
    with contextlib.redirect_stdout(io.StringIO()):  # the tools print as they go
        numbers = {
            "versions": {
                name: version(name) for name in ("apportionment", "powerindex", "poli-sci-kit")
            },
            "apportionment": run_apportionment(draw_votes(seed=1, number=30)),
            "powerindex": run_powerindex(),
            "poli-sci-kit": run_poli_sci_kit(draw_votes(seed=2, number=30)),
        }
    path = Path(__file__).with_name("numbers.json")
    text = json.dumps(numbers, ensure_ascii=False, separators=(",", ":"))
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
