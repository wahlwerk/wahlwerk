"""A protocol is checked before it runs, and a run records or refuses every step."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import pytest

from wahlwerk import (
    Fact,
    InputError,
    LawError,
    MissingFactError,
    Skipped,
    Step,
    StepError,
    check_protocol,
    run_protocol,
)

COUNT = Fact("count", int, "A number to start from.")
DOUBLE = Fact("double", int, "Twice the count.")


@dataclass(frozen=True, kw_only=True)
class Double(Step):
    """Write twice the count. The switches make it misbehave on purpose."""

    wrong_name: bool = False
    wrong_type: bool = False
    skip: bool = False

    def get_reads(self) -> tuple[Fact, ...]:
        return (COUNT,)

    def get_writes(self) -> tuple[Fact, ...]:
        return (DOUBLE,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object] | Skipped:
        count = facts["count"]
        assert isinstance(count, int)
        if self.skip:
            return Skipped("nothing to double")
        if self.wrong_name:
            return {"triple": count * 3}
        if self.wrong_type:
            return {"double": str(count * 2)}
        return {"double": count * 2}


def test_a_run_records_each_step() -> None:
    trace = run_protocol((Double(provision="Sec. 1"),), {COUNT: 21})
    assert trace.get_fact("double") == 42
    assert trace.entries[0].provision == "Sec. 1"
    assert trace.entries[0].reads == ("count",)


def test_a_step_cannot_read_what_nothing_provides() -> None:
    with pytest.raises(MissingFactError, match="count"):
        check_protocol((Double(),), inputs=())


def test_an_empty_protocol_is_refused() -> None:
    with pytest.raises(LawError, match="at least one step"):
        check_protocol((), inputs=(COUNT,))


def test_one_name_cannot_have_two_types() -> None:
    with pytest.raises(LawError, match="already"):
        check_protocol((Double(),), inputs=(Fact("count", str, "The count as text."),))


def test_an_input_of_the_wrong_type_is_refused() -> None:
    with pytest.raises(InputError, match="must be int"):
        run_protocol((Double(),), {COUNT: "21"})


def test_a_step_that_writes_another_fact_than_declared_is_refused() -> None:
    with pytest.raises(StepError, match="triple"):
        run_protocol((Double(wrong_name=True),), {COUNT: 1})


def test_a_step_that_writes_the_wrong_type_is_refused() -> None:
    with pytest.raises(StepError, match="declared is int"):
        run_protocol((Double(wrong_type=True),), {COUNT: 1})


def test_a_skipped_step_is_in_the_trace_with_its_reason() -> None:
    trace = run_protocol((Double(skip=True),), {COUNT: 1})
    assert trace.entries[0].skipped_because == "nothing to double"
    with pytest.raises(MissingFactError):
        trace.get_fact("double")


def test_a_failed_run_hands_over_its_trace() -> None:
    with pytest.raises(StepError) as caught:
        run_protocol((Double(), Double(wrong_name=True)), {COUNT: 1})
    assert caught.value.trace is not None
    assert caught.value.trace.get_fact("double") == 2
