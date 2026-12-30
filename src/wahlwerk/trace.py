"""The trace: every state between the first input and the last result, in order.

A run of a protocol (an election, a vote in a chamber) does not hand over only its
result. Every step appends one :class:`Entry` to a :class:`Trace`: what it read, what
it wrote and which provision of the law told it to. The state after any step can be
rebuilt from the trace, and every fact can be followed back to the step that wrote it.

A trace can start from the result of another trace (the chamber an election formed is
the input of a vote in that chamber), so a decision leads back to the tally.
"""

from __future__ import annotations

import reprlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from wahlwerk.errors import MissingFactError, StepError

__all__ = ["Entry", "Trace"]


@dataclass(frozen=True)
class Entry:
    """One step of a run, as it happened.

    Parameters
    ----------
    index : int
        Position of the entry in its trace, starting at 0.
    step : str
        Name of the step that ran.
    provision : str or None
        The provision of the law the step follows, e.g. ``Sec. 35 (4)``. ``None`` for a
        step that no provision asks for (a toy law, a counterfactual).
    reads : tuple of str
        Names of the facts the step read.
    writes : Mapping of str to object
        The facts the step wrote, by name. Empty only when the step was skipped.
    skipped_because : str or None
        Why the step wrote nothing, in words. ``None`` when it wrote something.
    phase : str or None
        The phase of the law the step stands in, where the law has phases.
    within : str or None
        The name of the loop the step ran in, ``None`` outside a loop.
    round : int or None
        Which round of that loop, counted from 0.
    """

    index: int
    step: str
    provision: str | None
    reads: tuple[str, ...]
    writes: Mapping[str, object]
    skipped_because: str | None = None
    phase: str | None = None
    within: str | None = None
    round: int | None = None


class Trace:
    """The append-only record of one run.

    Parameters
    ----------
    inputs : Mapping of str to object
        The facts the run starts with, by name (``tally``, or ``chamber`` and
        ``motion``).
    origins : Mapping of str to Trace, optional
        For an input that is the result of an earlier run, the trace of that run.
    """

    def __init__(
        self,
        inputs: Mapping[str, object],
        *,
        origins: Mapping[str, Trace] | None = None,
    ) -> None:
        origins = dict(origins or {})
        unknown = sorted(set(origins) - set(inputs))
        if unknown:
            raise MissingFactError(
                f"origins are given for {unknown}, which are not among the inputs {sorted(inputs)}"
            )
        self._inputs: dict[str, object] = dict(inputs)
        self._origins: dict[str, Trace] = origins
        self._entries: list[Entry] = []
        self._now: dict[str, object] = dict(inputs)  # the facts after the last entry

    # ------------------------------------------------------------------
    # Writing
    # ------------------------------------------------------------------
    def record(
        self,
        step: str,
        *,
        reads: Iterable[str],
        writes: Mapping[str, object],
        provision: str | None = None,
        skipped_because: str | None = None,
        phase: str | None = None,
        within: str | None = None,
        round: int | None = None,
    ) -> Entry:
        """Append what one step did.

        Raises
        ------
        MissingFactError
            If the step read a fact that nothing has written yet.
        StepError
            If the step wrote nothing and gives no reason, or gives a reason for
            being skipped and wrote something all the same.
        """
        reads = tuple(reads)
        known = self._now.keys()
        missing = [name for name in reads if name not in known]
        if missing:
            raise MissingFactError(
                f"step {step!r} reads {missing}, which nothing has written; "
                f"known facts: {sorted(known)}"
            )
        if not writes and skipped_because is None:
            raise StepError(
                f"step {step!r} wrote nothing; a step that does not apply says why "
                "(skipped_because)"
            )
        if writes and skipped_because is not None:
            raise StepError(
                f"step {step!r} is marked as skipped ({skipped_because!r}) but wrote "
                f"{sorted(writes)}"
            )
        entry = Entry(
            index=len(self._entries),
            step=step,
            provision=provision,
            reads=reads,
            writes=MappingProxyType(dict(writes)),
            skipped_because=skipped_because,
            phase=phase,
            within=within,
            round=round,
        )
        self._entries.append(entry)
        self._now.update(entry.writes)
        return entry

    def branch(self) -> Trace:
        """A copy to try a round of a loop on.

        The trial is kept with :meth:`adopt` or simply thrown away. This trace is not
        touched until then.
        """
        copy = Trace(self._inputs, origins=self._origins)
        copy._entries = list(self._entries)
        copy._now = dict(self._now)
        return copy

    def adopt(self, branch: Trace) -> None:
        """Take over the entries a branch of this trace has gained."""
        if branch._entries[: len(self._entries)] != self._entries:
            raise StepError("only a branch of this trace can be adopted")
        self._entries.extend(branch._entries[len(self._entries) :])
        self._now = dict(branch._now)

    # ------------------------------------------------------------------
    # Reading
    # ------------------------------------------------------------------
    @property
    def entries(self) -> tuple[Entry, ...]:
        """Every entry, in the order the steps ran."""
        return tuple(self._entries)

    def get_fact_names(self) -> frozenset[str]:
        """The names of all facts known so far, inputs included."""
        return frozenset(self._now)

    def get_state(self, index: int | None = None) -> dict[str, object]:
        """All facts as they stood after entry ``index``.

        ``None`` gives the state now, ``-1`` the inputs before any step.
        """
        last = len(self._entries) - 1 if index is None else index
        if not -1 <= last < len(self._entries):
            raise IndexError(f"the trace has entries 0 to {len(self._entries) - 1}, not {index}")
        if last == len(self._entries) - 1:
            return dict(self._now)
        state = dict(self._inputs)
        for entry in self._entries[: last + 1]:
            state.update(entry.writes)
        return state

    def get_fact(self, name: str) -> object:
        """The current value of the fact ``name``."""
        if name not in self._now:
            raise MissingFactError(f"no fact {name!r}; known facts: {sorted(self._now)}")
        return self._now[name]

    def get_history(self, name: str) -> tuple[tuple[Entry | None, object], ...]:
        """Every value the fact ``name`` had, oldest first.

        Each value comes with the entry that wrote it, ``None`` for an input.
        """
        history: list[tuple[Entry | None, object]] = []
        if name in self._inputs:
            history.append((None, self._inputs[name]))
        for entry in self._entries:
            if name in entry.writes:
                history.append((entry, entry.writes[name]))
        if not history:
            raise MissingFactError(
                f"no fact {name!r}; known facts: {sorted(self.get_fact_names())}"
            )
        return tuple(history)

    def get_origin(self, name: str) -> Trace | None:
        """The earlier run that produced the input ``name``, if one is on record."""
        if name not in self._inputs:
            raise MissingFactError(
                f"{name!r} is not an input of this trace; inputs: {sorted(self._inputs)}"
            )
        return self._origins.get(name)

    def __len__(self) -> int:
        return len(self._entries)

    def __repr__(self) -> str:
        short = reprlib.Repr()
        short.maxdict = short.maxlist = short.maxtuple = 8
        lines = [f"Trace: {len(self._entries)} steps"]
        lines += [f"  input {name} = {short.repr(value)}" for name, value in self._inputs.items()]
        for entry in self._entries:
            cited = f" [{entry.provision}]" if entry.provision else ""
            where = f"{entry.phase}: " if entry.phase else ""
            turn = f" (round {entry.round} of {entry.within})" if entry.within else ""
            lines.append(f"  {entry.index:>3} {where}{entry.step}{cited}{turn}")
            if entry.skipped_because is not None:
                lines.append(f"        skipped: {entry.skipped_because}")
            for name, value in entry.writes.items():
                lines.append(f"        {name} = {short.repr(value)}")
        return "\n".join(lines)
