"""Running a protocol: the steps, the check that they fit, and the run itself.

A protocol is an ordered sequence of steps. Each step declares the facts it reads and
the facts it writes. :func:`check_protocol` refuses a protocol whose steps do not fit
before anything runs, and :func:`run` applies the steps in order and records each one
in a :class:`~wahlwerk.trace.Trace`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import partial
from types import MappingProxyType
from typing import ClassVar

from wahlwerk.errors import InputError, LawError, MissingFactError, StepError, WahlwerkError
from wahlwerk.facts import Fact
from wahlwerk.trace import Trace

__all__ = [
    "Loop",
    "Phase",
    "Rounds",
    "Skipped",
    "Step",
    "check_protocol",
    "run_protocol",
    "get_steps_with_phase",
]


@dataclass(frozen=True)
class Skipped:
    """What a step returns when it does not apply: the reason, in words."""

    reason: str


@dataclass(frozen=True, kw_only=True)
class Step(ABC):
    """One step of a protocol.

    A step is a frozen record of its settings. It gets the facts it declared in
    :meth:`get_reads` and nothing else, and returns the facts it declared in
    :meth:`get_writes`.

    Parameters
    ----------
    provision : str or None
        The provision of the law the step follows, e.g. ``Sec. 35 (4)``.
    """

    provision: str | None = None

    phases: ClassVar[frozenset[str] | None] = None
    """The phases of a law this kind of step may stand in; ``None`` for any."""

    @property
    def name(self) -> str:
        """The name the step has in a trace: its class name."""
        return type(self).__name__

    @abstractmethod
    def get_reads(self) -> tuple[Fact, ...]:
        """The facts the step needs."""

    @abstractmethod
    def get_writes(self) -> tuple[Fact, ...]:
        """The facts the step produces."""

    @abstractmethod
    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object] | Skipped:
        """Do the work.

        Parameters
        ----------
        facts : Mapping of str to object
            The values of the facts named in :meth:`get_reads`, by name.

        Returns
        -------
        Mapping of str to object or Skipped
            A value for every fact named in :meth:`get_writes`, or :class:`Skipped` with
            the reason the step did not apply.
        """

    def get_stand_in(self) -> Step | None:
        """The step to run in place of this one where a law is tried without the rule.

        Some rules can be left out and the law still says what happens: without a threshold
        every party takes part. ``None`` says that nothing can take the place of this one.
        """
        return None


@dataclass(frozen=True, kw_only=True)
class Loop(Step):
    """A step that holds a block of steps and runs it as often as the law asks.

    A subclass says in :meth:`repeat` when a round is due. Every step of every round
    is recorded in the trace with the number of its round.

    Parameters
    ----------
    block : tuple of Step
        The steps of one round, in order.
    """

    block: tuple[Step, ...]

    def get_own_reads(self) -> tuple[Fact, ...]:
        """Facts the loop itself needs to decide, beside what its block reads."""
        return ()

    def get_own_writes(self) -> tuple[Fact, ...]:
        """Facts the loop itself sets before a round, beside what its block writes."""
        return ()

    def get_reads(self) -> tuple[Fact, ...]:
        """What the block needs from outside, and what the loop itself reads."""
        # what the loop sets before a round is there for the block
        written: set[str] = {fact.name for fact in self.get_own_writes()}
        needed: dict[str, Fact] = {fact.name: fact for fact in self.get_own_reads()}
        for step in self.block:
            for fact in step.get_reads():
                if fact.name not in written:
                    needed[fact.name] = fact  # must come from outside the block
            written.update(fact.name for fact in step.get_writes())
        return tuple(needed.values())

    def get_writes(self) -> tuple[Fact, ...]:
        """What the steps of the block write, and what the loop itself sets."""
        facts = {fact.name: fact for step in self.block for fact in step.get_writes()}
        facts.update({fact.name: fact for fact in self.get_own_writes()})
        return tuple(facts.values())

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object] | Skipped:
        """Refuse: a loop is run round by round with :meth:`repeat`."""
        raise StepError(f"loop {self.name!r} is run round by round, not applied")

    @abstractmethod
    def repeat(self, start: Mapping[str, object], rounds: Rounds) -> None:
        """Run the rounds the law asks for.

        Parameters
        ----------
        start : Mapping of str to object
            The facts the loop reads or writes, as they stand before the first round.
        rounds : Rounds
            ``rounds.run(changes)`` tries one round and returns the facts after it;
            ``rounds.keep()`` makes that round part of the result, and
            ``rounds.drop(reason)`` discards it and records why.
        """


class Rounds:
    """What a loop uses to try, keep and drop its rounds; made by :func:`run`."""

    def __init__(self, loop: Loop, trace: Trace, phase: str | None) -> None:
        self._loop = loop
        self._trace = trace
        self._phase = phase
        self._names = {fact.name: fact for fact in (*loop.get_reads(), *loop.get_writes())}
        self._trial: Trace | None = None
        self.number_kept = 0
        self.number_dropped = 0

    def get_state(self, trace: Trace | None = None) -> Mapping[str, object]:
        """The facts the loop may see, as they stand in ``trace`` (default: now)."""
        everything = (trace or self._trace).get_state()
        return MappingProxyType({n: everything[n] for n in self._names if n in everything})

    def run(self, changes: Mapping[str, object]) -> Mapping[str, object]:
        """Try one round: set ``changes``, run the block, return the facts after it."""
        if self._trial is not None:
            raise StepError(f"loop {self._loop.name!r}: keep or drop the last round first")
        loop, trial = self._loop, self._trace.branch()
        declared = {fact.name: fact for fact in loop.get_own_writes()}
        for name, value in changes.items():
            if name not in declared or not declared[name].holds(value):
                raise StepError(f"loop {loop.name!r} may not set {name!r} to {value!r}")
        if changes:
            trial.record(
                loop.name,
                reads=(),
                writes=changes,
                provision=loop.provision,
                phase=self._phase,
                within=loop.name,
                round=self.number_kept,
            )
        for step in loop.block:
            _run_step(step, trial, self._phase, within=loop.name, round=self.number_kept)
        self._trial = trial
        return self.get_state(trial)

    def keep(self) -> None:
        """Make the round just tried part of the result."""
        if self._trial is None:
            raise StepError(f"loop {self._loop.name!r}: there is no round to keep")
        self._trace.adopt(self._trial)
        self._trial = None
        self.number_kept += 1

    def drop(self, reason: str) -> None:
        """Discard the round just tried and record why."""
        if self._trial is None:
            raise StepError(f"loop {self._loop.name!r}: there is no round to drop")
        self._trial = None
        self.number_dropped += 1
        self._trace.record(
            self._loop.name,
            reads=(),
            writes={},
            provision=self._loop.provision,
            skipped_because=reason,
            phase=self._phase,
            within=self._loop.name,
            round=self.number_kept,
        )


@dataclass(frozen=True)
class Phase:
    """A named part of a law: the steps that stand in it, in order.

    Parameters
    ----------
    name : str
        The name of the phase, e.g. ``count``.
    steps : tuple of Step
        Its steps. Each must allow this phase (:attr:`Step.phases`).
    """

    name: str
    steps: tuple[Step, ...]


def get_steps_with_phase(protocol: Sequence[Step | Phase]) -> Iterator[tuple[str | None, Step]]:
    """Every top-level step of a protocol with the name of its phase, in order."""
    for part in protocol:
        if isinstance(part, Phase):
            for step in part.steps:
                yield part.name, step
        else:
            yield None, part


def check_protocol(protocol: Sequence[Step | Phase], inputs: Iterable[Fact]) -> dict[str, Fact]:
    """Check that the steps of a protocol fit together, without running them.

    Parameters
    ----------
    protocol : Sequence of Step or Phase
        The steps in the order they run, plain or grouped into phases.
    inputs : Iterable of Fact
        The facts the run starts with.

    Returns
    -------
    dict of str to Fact
        Every fact known when the protocol has run, by name.

    Raises
    ------
    MissingFactError
        If a step reads a fact that neither an input nor an earlier step provides.
    LawError
        If the protocol is empty, a phase is named twice, a step stands in a phase it
        does not allow, a step writes nothing, or one name is declared with two types.
    """
    names = [part.name for part in protocol if isinstance(part, Phase)]
    twice = sorted({name for name in names if names.count(name) > 1})
    if twice:
        raise LawError(f"the phases {twice} are named twice")
    known: dict[str, Fact] = {}
    for fact in inputs:
        _declare(known, fact, "the inputs")
    position = -1
    for position, (phase, step) in enumerate(get_steps_with_phase(protocol)):
        _check_step(step, phase, known, f"step {position} ({step.name})")
    if position < 0:
        raise LawError("a protocol needs at least one step")
    return known


def _check_step(step: Step, phase: str | None, known: dict[str, Fact], where: str) -> None:
    """Check one step against what is known so far, then add what it writes."""
    if phase is not None and step.phases is not None and phase not in step.phases:
        raise LawError(
            f"{where} stands in the phase {phase!r}; it may only stand in {sorted(step.phases)}"
        )
    for fact in step.get_reads():
        if fact.name not in known:
            raise MissingFactError(
                f"{where} reads {fact.name!r}, which no input and no earlier step "
                f"provides; known at that point: {sorted(known)}"
            )
        _declare(known, fact, where)
    if not step.get_writes():
        raise LawError(f"{where} declares no fact that it writes")
    if isinstance(step, Loop):
        if not step.block:
            raise LawError(f"{where} holds no steps")
        for fact in step.get_own_writes():
            _declare(known, fact, where)
        for inner in step.block:
            _check_step(inner, phase, known, f"{where}, inside it {inner.name}")
    for fact in step.get_writes():
        _declare(known, fact, where)


def _declare(known: dict[str, Fact], fact: Fact, where: str) -> None:
    """Add ``fact`` to ``known``; refuse a name that already has another type."""
    if fact.name in known and known[fact.name].kind is not fact.kind:
        raise LawError(
            f"{where} declares {fact.name!r} as {fact.kind.__name__}, but it is already "
            f"declared as {known[fact.name].kind.__name__}"
        )
    known[fact.name] = fact


def run_protocol(
    protocol: Sequence[Step | Phase],
    inputs: Mapping[Fact, object],
    *,
    origins: Mapping[str, Trace] | None = None,
) -> Trace:
    """Apply the steps of a protocol in order and record each one.

    Parameters
    ----------
    protocol : Sequence of Step or Phase
        The steps in the order they run, plain or grouped into phases.
    inputs : Mapping of Fact to object
        The value of every fact the run starts with.
    origins : Mapping of str to Trace, optional
        For an input that came out of an earlier run, the trace of that run.

    Returns
    -------
    Trace
        Every step as it happened. The result is its last state.

    Raises
    ------
    InputError
        If an input does not have its declared type.
    LawError
        If the protocol does not pass :func:`check_protocol`.
    StepError
        If a step fails, or writes something else than it declared. The error
        carries the trace up to that step in its ``trace`` attribute.
    """
    check_protocol(protocol, inputs)
    for fact, value in inputs.items():
        if not fact.holds(value):
            raise InputError(
                f"input {fact.name!r} must be {fact.kind.__name__}, got {type(value).__name__}"
            )
    trace = Trace({fact.name: value for fact, value in inputs.items()}, origins=origins)
    for phase, step in get_steps_with_phase(protocol):
        try:
            _run_step(step, trace, phase)
        except WahlwerkError as error:
            error.trace = trace  # the state before the failure stays readable
            raise
    return trace


def _run_step(
    step: Step,
    trace: Trace,
    phase: str | None,
    *,
    within: str | None = None,
    round: int | None = None,
) -> None:
    """Hand ``step`` its facts, check what it returns and record it."""
    if isinstance(step, Loop):
        rounds = Rounds(step, trace, phase)
        step.repeat(rounds.get_state(), rounds)
        if rounds._trial is not None:  # noqa: SLF001
            raise StepError(f"loop {step.name!r} left a round neither kept nor dropped")
        if not rounds.number_kept and not rounds.number_dropped:
            trace.record(
                step.name,
                reads=(),
                writes={},
                provision=step.provision,
                skipped_because="no round was due",
                phase=phase,
                within=step.name,
                round=0,
            )
        return
    reads = tuple(fact.name for fact in step.get_reads())
    result = step.apply(MappingProxyType({name: trace.get_fact(name) for name in reads}))
    record = partial(
        trace.record,
        step.name,
        reads=reads,
        provision=step.provision,
        phase=phase,
        within=within,
        round=round,
    )
    if isinstance(result, Skipped):
        record(writes={}, skipped_because=result.reason)
        return
    declared = {fact.name: fact for fact in step.get_writes()}
    if set(result) != set(declared):
        raise StepError(
            f"step {step.name!r} declares that it writes {sorted(declared)} "
            f"and wrote {sorted(result)}"
        )
    for name, value in result.items():
        if not declared[name].holds(value):
            raise StepError(
                f"step {step.name!r} wrote {name!r} as {type(value).__name__}, "
                f"declared is {declared[name].kind.__name__}"
            )
    record(writes=result)
