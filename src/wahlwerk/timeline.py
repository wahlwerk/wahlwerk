"""The timeline of a body: which members it had on which day, and why.

A body changes between two elections. Each state of its chamber is the result of a run:
the election first, then one run per event. The timeline keeps these runs in order, so
the chamber of a day can be handed to a vote of that day, and the vote leads back
through every event to the election.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from wahlwerk.errors import InputError
from wahlwerk.model import Chamber, Departure
from wahlwerk.trace import Trace

__all__ = ["State", "Timeline"]


@dataclass(frozen=True)
class State:
    """The chamber from one day on, until the next state begins.

    Parameters
    ----------
    day : date
        The first day of the state.
    trace : Trace
        The run that led to it. Its fact ``chamber`` is the chamber.
    """

    day: date
    trace: Trace

    @property
    def chamber(self) -> Chamber:
        """The chamber in this state."""
        chamber = self.trace.get_fact("chamber")
        if not isinstance(chamber, Chamber):
            raise InputError(f"the run for {self.day} holds no chamber, but {chamber!r}")
        return chamber


class Timeline:
    """The states of one body between two elections, in order.

    Parameters
    ----------
    body : str
        The key of the body, e.g. ``de.st.landtag``.
    day : date
        The day the body first met in this term.
    election : Trace
        The run of the election that formed the chamber.
    """

    def __init__(self, body: str, day: date, election: Trace) -> None:
        self.body = body
        first = State(day, election)
        _ = first.chamber  # raises here if the run formed no chamber
        self._states: list[State] = [first]

    @property
    def states(self) -> tuple[State, ...]:
        """Every state, the first one first."""
        return tuple(self._states)

    def add(self, trace: Trace) -> State:
        """Append the state an event led to.

        The day is the day of the event. The run has to start where the timeline stands:
        from its last chamber, and from what else the last run handed on, such as the
        persons who can still follow.

        Raises
        ------
        InputError
            If the run has no event, the event lies before the last state, or the run
            does not start from the last state.
        """
        last = self._states[-1]
        event = trace.get_state(-1).get("event")
        if not isinstance(event, Departure):
            raise InputError(f"a run on a timeline starts from an event, got {event!r}")
        if event.day < last.day:
            raise InputError(
                f"the event of {event.day} lies before the last state, which began on {last.day}"
            )
        if trace.get_origin("chamber") is not last.trace:
            raise InputError(
                f"the run for {event.day} does not start from the chamber of {last.day}; "
                "give the last run as the origin of the chamber"
            )
        # what the last run knew and this one starts from must be the same
        known, given = last.trace.get_state(), trace.get_state(-1)
        changed = sorted(
            name
            for name in given
            if name != "event" and name in known and given[name] != known[name]
        )
        if changed:
            raise InputError(
                f"the run for {event.day} starts from other {changed} than the last run left"
            )
        state = State(event.day, trace)
        _ = state.chamber
        self._states.append(state)
        return state

    def get_state(self, on: date) -> State:
        """The state on the day ``on``: the last one that began on it or before it.

        An event counts for the whole of its day.

        Raises
        ------
        InputError
            If the body had not met yet.
        """
        found = [state for state in self._states if state.day <= on]
        if not found:
            raise InputError(
                f"the timeline of {self.body!r} begins on {self._states[0].day}, not by {on}"
            )
        return found[-1]
