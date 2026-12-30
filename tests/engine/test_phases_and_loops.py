"""Phases bind steps, and a loop records every round it tries, keeps or drops."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import ClassVar

import pytest

from wahlwerk import (
    Fact,
    LawError,
    Loop,
    Phase,
    Rounds,
    Step,
    StepError,
    check_protocol,
    run_protocol,
)
from wahlwerk.rules import SetChamberSize, SumVotes

LEVEL = Fact("level", int, "A number that rises.")


@dataclass(frozen=True, kw_only=True)
class AddOne(Step):
    phases: ClassVar[frozenset[str] | None] = frozenset({"climb"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (LEVEL,)

    def get_writes(self) -> tuple[Fact, ...]:
        return (LEVEL,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        level = facts["level"]
        assert isinstance(level, int)
        return {"level": level + 1}


@dataclass(frozen=True, kw_only=True)
class ClimbTo(Loop):
    """Run the block until the level is ``top``; one trial beyond it is dropped."""

    top: int
    overshoot: bool = False
    forget: bool = False

    def get_own_reads(self) -> tuple[Fact, ...]:
        return (LEVEL,)

    def repeat(self, start: Mapping[str, object], rounds: Rounds) -> None:
        state = start
        while state["level"] != self.top:
            state = rounds.run({})
            rounds.keep()
        if self.overshoot:
            rounds.run({})
            rounds.drop("one more would pass the top")
        if self.forget:
            rounds.run({})


def climb(**settings: object) -> ClimbTo:
    return ClimbTo(block=(AddOne(),), **settings)  # type: ignore[arg-type]


def test_every_round_is_in_the_trace_with_its_number() -> None:
    trace = run_protocol((climb(top=3),), {LEVEL: 0})
    assert trace.get_fact("level") == 3
    assert [(e.step, e.within, e.round) for e in trace.entries] == [
        ("AddOne", "ClimbTo", 0),
        ("AddOne", "ClimbTo", 1),
        ("AddOne", "ClimbTo", 2),
    ]


def test_a_dropped_round_leaves_the_state_and_a_reason() -> None:
    trace = run_protocol((climb(top=2, overshoot=True),), {LEVEL: 0})
    assert trace.get_fact("level") == 2
    assert trace.entries[-1].skipped_because == "one more would pass the top"


def test_a_loop_that_runs_no_round_says_so() -> None:
    trace = run_protocol((climb(top=0),), {LEVEL: 0})
    assert trace.entries[0].skipped_because == "no round was due"


def test_a_round_left_undecided_is_refused() -> None:
    with pytest.raises(StepError, match="neither kept nor dropped"):
        run_protocol((climb(top=0, forget=True),), {LEVEL: 0})


def test_a_step_in_a_wrong_phase_is_refused_when_checked() -> None:
    with pytest.raises(LawError, match="may only stand in \\['climb'\\]"):
        check_protocol((Phase("count", (AddOne(),)),), inputs=(LEVEL,))
    with pytest.raises(LawError, match="may only stand in \\['climb'\\]"):
        check_protocol((Phase("count", (climb(top=1),)),), inputs=(LEVEL,))


def test_counting_cannot_stand_in_the_frame() -> None:
    late = SumVotes(section="list", level="land", by="party")
    with pytest.raises(LawError, match="stands in the phase 'frame'"):
        check_protocol((Phase("frame", (SetChamberSize(seats=5), late)),), inputs=late.get_reads())


def test_a_phase_is_named_once() -> None:
    twice = (Phase("climb", (AddOne(),)), Phase("climb", (AddOne(),)))
    with pytest.raises(LawError, match="named twice"):
        check_protocol(twice, inputs=(LEVEL,))


def test_the_phase_is_recorded() -> None:
    trace = run_protocol((Phase("climb", (AddOne(),)),), {LEVEL: 0})
    assert trace.entries[0].phase == "climb"
