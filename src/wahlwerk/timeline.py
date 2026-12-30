"""The timeline of a body: which members it had on which day, and why.

A body changes between two elections. Each state of its chamber is the result of a run:
the election first, then one run per event. The timeline keeps these runs in order, so
the chamber of a day can be handed to a vote of that day, and the vote leads back
through every event to the election.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import date

from wahlwerk.errors import InputError
from wahlwerk.model import ByElection, CaucusChange, Chamber, Departure, NextChamberMeets
from wahlwerk.rules import ELECTION_INPUTS
from wahlwerk.trace import Trace

__all__ = ["State", "Timeline"]

# What a run brings with it instead of taking it from the runs before: the event itself,
# and in a by-election the vote.
_BROUGHT = frozenset({"event", *(fact.name for fact in ELECTION_INPUTS)})


@dataclass(frozen=True)
class State:
    """The chamber from one day on, until the next state begins.

    Parameters
    ----------
    day : date
        The first day of the state.
    trace : Trace
        The run that led to it.
    chamber : Chamber
        The chamber in this state.
    """

    day: date
    trace: Trace
    chamber: Chamber


def _get_chamber(trace: Trace, day: date) -> Chamber:
    """The chamber a run ended with."""
    chamber = trace.get_fact("chamber")
    if not isinstance(chamber, Chamber):
        raise InputError(f"the run for {day} holds no chamber, but {chamber!r}")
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
    holders : Mapping of str to str, optional
        Who took which mandate, by mandate id. A run of an election gives seats, not
        persons; without this the holders are not on record.
    """

    def __init__(
        self, body: str, day: date, election: Trace, holders: Mapping[str, str] | None = None
    ) -> None:
        self.body = body
        chamber = _get_chamber(election, day).with_holders(holders or {})
        self._states: list[State] = [State(day, election, chamber)]
        self._departures: list[Departure] = []
        self._facts: dict[str, object] = {**election.get_state(), "chamber": chamber}

    @property
    def facts(self) -> Mapping[str, object]:
        """Everything the runs so far have left, by name, with the chamber as it is now.

        A law that needs more than the event finds it here: who passed the threshold of
        the election, or who can still follow.
        """
        return dict(self._facts)

    @property
    def states(self) -> tuple[State, ...]:
        """Every state, the first one first: one per run, each with its seat filled again.

        The next run starts from the chamber of the last one. For the chamber of a
        certain day, in which a seat may still be vacant, use :meth:`get_state`.
        """
        return tuple(self._states)

    @property
    def day_end(self) -> date | None:
        """The first day the chamber is no longer in office, ``None`` if that is not known."""
        day_end = self._facts.get("day_end")
        return day_end if isinstance(day_end, date) else None

    def add(self, trace: Trace) -> State:
        """Append the state an event led to.

        The day is the day of the event. The run has to start where the timeline stands:
        from its last chamber, and from what else the last run handed on, such as the
        persons who can still follow.

        Raises
        ------
        InputError
            If the run has no event, the event lies before the last state or concerns a
            vacant seat, the term is over, or the run does not start from the last state.
        """
        last = self._states[-1]
        event = trace.get_state(-1).get("event")
        if not isinstance(event, Departure | CaucusChange | ByElection | NextChamberMeets):
            raise InputError(f"a run on a timeline starts from an event, got {event!r}")
        if event.day < last.day:
            raise InputError(
                f"the event of {event.day} lies before the last state, which began on {last.day}"
            )
        if self.day_end is not None:
            raise InputError(f"nothing changes a chamber whose term ended on {self.day_end}")
        concerned: frozenset[str] = frozenset()
        if isinstance(event, Departure):
            concerned = frozenset({event.mandate})
        elif isinstance(event, CaucusChange):
            concerned = event.mandates
        vacant = sorted(concerned & self.get_state(event.day).chamber.vacant)
        if vacant:
            raise InputError(f"on {event.day} nobody holds the mandates {vacant[:3]}")
        if trace.get_origin("chamber") is not last.trace:
            raise InputError(
                f"the run for {event.day} does not start from the chamber of {last.day}; "
                "give the last run as the origin of the chamber"
            )
        # what the runs before left and this one starts from must be the same
        known, given = self._facts, trace.get_state(-1)
        changed = sorted(
            name
            for name in given
            if name not in _BROUGHT and name in known and given[name] != known[name]
        )
        if changed:
            raise InputError(
                f"the run for {event.day} starts from other {changed} than the runs before left"
            )
        state = State(event.day, trace, _get_chamber(trace, event.day))
        self._states.append(state)
        left = trace.get_state()
        if isinstance(event, ByElection):
            # the counts of one unit do not take the place of those of the election
            left = {name: left[name] for name in ("chamber", "by_elections_due")}
        self._facts.update(left)
        if isinstance(event, Departure):
            self._departures.append(event)
        return state

    def get_state(self, on: date) -> State:
        """The state on the day ``on``: the last one that began on it or before it.

        An event counts for the whole of its day. A seat whose successor follows later
        is vacant until then.

        Raises
        ------
        InputError
            If the body had not met yet, or its term was over.
        """
        if self.day_end is not None and on >= self.day_end:
            raise InputError(
                f"the term of {self.body!r} that began on {self._states[0].day} ended on "
                f"{self.day_end}; the chamber of {on} is another one"
            )
        found = [state for state in self._states if state.day <= on]
        if not found:
            raise InputError(
                f"the timeline of {self.body!r} begins on {self._states[0].day}, not by {on}"
            )
        chamber = found[-1].chamber
        for departure in self._departures:
            if departure.day > on:
                break
            waits = departure.day_followed is not None and on < departure.day_followed
            # a seat nobody follows into is vacant already
            if waits and departure.mandate not in chamber.vacant:
                chamber = chamber.with_vacancy(departure.mandate)
        return replace(found[-1], chamber=chamber)
