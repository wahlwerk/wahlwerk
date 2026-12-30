"""The step that divides the seats takes any method of the calculations, also a changed one."""

from __future__ import annotations

from functools import partial

import pytest

from wahlwerk import Trace, UnresolvedTieError, calc, run_protocol
from wahlwerk.model import Counts
from wahlwerk.rules import LOTS, SEATS_TO_APPORTION, ApportionSeats, get_counts_fact
from wahlwerk.rules.election.facts import Method

VOTES = {"a": 57, "b": 33, "c": 10}
WITH_IMPERIALI: Method = partial(calc.compute_largest_remainder, quota=calc.compute_imperiali_quota)
WITH_MINIMUM: Method = partial(calc.compute_with_minimum, method=calc.compute_d_hondt)


@pytest.mark.parametrize(
    ("method", "seats"),
    [
        (calc.compute_largest_remainder, {"a": 3, "b": 2, "c": 0}),
        (WITH_IMPERIALI, {"a": 4, "b": 2, "c": 0}),
        (WITH_MINIMUM, {"a": 3, "b": 1, "c": 1}),
        (calc.compute_quota_method, {"a": 3, "b": 2, "c": 0}),
    ],
    ids=["hare", "imperiali", "minimum", "quota method"],
)
def test_a_step_divides_by_any_method(method: Method, seats: dict[str, int]) -> None:
    trace = run(method, sum(seats.values()))
    assert trace.get_fact("entitlement") == seats


def run(method: Method, seats: int) -> Trace:
    counts = Counts("list", "country", "eligible party", {"country": VOTES})
    step = ApportionSeats(method=method, section="list", level="country")
    fact = get_counts_fact("list", "country", "eligible party")
    return run_protocol([step], {fact: counts, SEATS_TO_APPORTION: seats, LOTS: ()})


def test_a_tie_of_the_quota_method_stops_the_run() -> None:
    counts = Counts("list", "country", "eligible party", {"country": {"a": 1, "b": 1}})
    step = ApportionSeats(method=calc.compute_quota_method, section="list", level="country")
    fact = get_counts_fact("list", "country", "eligible party")
    with pytest.raises(UnresolvedTieError):
        run_protocol([step], {fact: counts, SEATS_TO_APPORTION: 3, LOTS: ()})
