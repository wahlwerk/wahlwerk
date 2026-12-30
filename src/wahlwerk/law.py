"""A law: one version of a set of rules, as a protocol, with when it was in force."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, fields, replace
from datetime import date

from wahlwerk.engine import Loop, Phase, Step, check_protocol, get_steps_with_phase, run_protocol
from wahlwerk.errors import LawError, MissingFactError
from wahlwerk.facts import Fact
from wahlwerk.io import Term
from wahlwerk.model import CaucusChange, Departure, NextChamberMeets
from wahlwerk.rules import CAUCUS_MATTER, SUCCESSION_MATTER, TERM_MATTER
from wahlwerk.timeline import Timeline
from wahlwerk.trace import Trace

__all__ = ["Law", "LawRegistry"]

MATTER_BY_EVENT: Mapping[type, str] = {
    Departure: SUCCESSION_MATTER,
    CaucusChange: CAUCUS_MATTER,
    NextChamberMeets: TERM_MATTER,
}
"""Per kind of event, the matter its law is found by."""

# A key such as ``de.st.lwg.2021``: lower-case parts joined by dots.
_KEY = re.compile(r"^[a-z][a-z0-9]*(\.[a-z0-9][a-z0-9_-]*)+$")


def _check_key(value: str, what: str) -> None:
    """Refuse an id that is not a dotted lower-case key."""
    if not _KEY.fullmatch(value):
        raise LawError(
            f"{what} must be a dotted lower-case key such as 'de.st.lwg.2021', got {value!r}"
        )


@dataclass(frozen=True, kw_only=True)
class Law:
    """One version of a law, as the protocol that carries it out.

    Parameters
    ----------
    id : str
        The key of this version, jurisdiction first, e.g. ``de.st.lwg.2021``.
    title : str
        The title of the law.
    body : str
        The key of the body it governs, e.g. ``de.st.landtag``.
    matter : str
        What it decides for that body, as a short key: ``election`` for the law the
        body is elected under, ``election-of-head-of-government`` for the rule by
        which it elects one. A body has one law in force per matter.
    version : str
        Which text this version follows: the publication and its last amendment.
    inputs : tuple of Fact
        The facts a run under this law starts with.
    protocol : tuple of Step or Phase
        The steps in the order the law applies them, usually grouped into phases.
    source : str or None
        Where the text was retrieved from.
    in_force_from, in_force_until : date or None
        The first and the last day it was in force. ``None`` means not on record.
    based_on : str or None
        For a counterfactual made with :meth:`with_changes`, the id of the law it changes.
        ``None`` for a law as enacted.
    """

    id: str
    title: str
    body: str
    matter: str
    version: str
    inputs: tuple[Fact, ...]
    protocol: tuple[Step | Phase, ...]
    source: str | None = None
    in_force_from: date | None = None
    in_force_until: date | None = None
    based_on: str | None = None

    def __post_init__(self) -> None:
        _check_key(self.id, "a law id")
        _check_key(self.body, f"the body of law {self.id!r}")
        if not self.title or not self.version or not self.matter:
            raise LawError(f"law {self.id!r} needs a title, a matter and the version of its text")
        if (
            self.in_force_from is not None
            and self.in_force_until is not None
            and self.in_force_until < self.in_force_from
        ):
            raise LawError(
                f"law {self.id!r} ends on {self.in_force_until}, before it starts on "
                f"{self.in_force_from}"
            )
        if self.based_on is None:
            uncited = [step.name for step in self.get_steps() if not step.provision]
            if uncited:
                raise LawError(
                    f"law {self.id!r} is recorded as enacted, so every step cites its "
                    f"provision; these do not: {uncited}"
                )
        try:
            check_protocol(self.protocol, self.inputs)
        except LawError as error:
            raise type(error)(f"law {self.id!r}: {error}") from error

    def get_steps(self) -> tuple[Step, ...]:
        """Every step of the law, those inside a loop included, in order."""
        found: list[Step] = []
        for _, step in get_steps_with_phase(self.protocol):
            found.append(step)
            if isinstance(step, Loop):
                found.extend(step.block)
        return tuple(found)

    def get_produced(self) -> frozenset[str]:
        """The names of the facts its protocol writes."""
        return frozenset(fact.name for step in self.get_steps() for fact in step.get_writes())

    def is_in_force(self, on: date) -> bool:
        """Whether this version governed the day ``on``.

        A side that is not on record counts as open. A counterfactual without dates
        of its own is in force on no day.
        """
        if self.based_on and self.in_force_from is None and self.in_force_until is None:
            return False
        starts = self.in_force_from is None or self.in_force_from <= on
        ends = self.in_force_until is None or on <= self.in_force_until
        return starts and ends

    def with_changes(self, *, id: str, **changes: object) -> Law:
        """A counterfactual: this law with ``changes``, under a new ``id``.

        The new law records this one in ``based_on`` and has no source and no dates
        unless they are given.

        Raises
        ------
        LawError
            If ``id`` is this law's own, a change names no field of a law, or the
            result is not a valid law.
        """
        if id == self.id:
            raise LawError(f"a revised law needs an id of its own, not {id!r}")
        unknown = sorted(set(changes) - {field.name for field in fields(self)})
        if unknown:
            raise LawError(f"a law has no field {unknown}")
        new: dict[str, object] = {
            "based_on": self.id,
            "source": None,
            "in_force_from": None,
            "in_force_until": None,
            **changes,
            "id": id,
        }
        return replace(self, **new)  # type: ignore[arg-type]

    def run(
        self,
        inputs: Mapping[Fact, object],
        *,
        origins: Mapping[str, Trace] | None = None,
    ) -> Trace:
        """Run the protocol on ``inputs``; see :func:`wahlwerk.engine.run_protocol`."""
        given = {fact.name for fact in inputs}
        wanted = {fact.name for fact in self.inputs}
        if given != wanted:
            raise LawError(f"law {self.id!r} starts from {sorted(wanted)}, got {sorted(given)}")
        return run_protocol(self.protocol, inputs, origins=origins)


class LawRegistry:
    """The known versions of laws, found by id or by body, day and matter.

    Parameters
    ----------
    laws : Iterable of Law
        The versions. Each id may appear once.
    """

    def __init__(self, laws: Iterable[Law]) -> None:
        self._by_id: dict[str, Law] = {}
        for law in laws:
            if law.id in self._by_id:
                raise LawError(f"law {law.id!r} is registered twice")
            self._by_id[law.id] = law

    def __len__(self) -> int:
        return len(self._by_id)

    def __iter__(self) -> Iterator[Law]:
        return iter(self._by_id.values())

    def __getitem__(self, law_id: str) -> Law:
        if law_id not in self._by_id:
            raise LawError(f"no law {law_id!r}; known: {sorted(self._by_id)}")
        return self._by_id[law_id]

    def get_in_force(self, body: str, on: date, *, matter: str) -> Law:
        """The version that governed ``matter`` for ``body`` on the day ``on``.

        A body is governed by several laws at once: one elects it, others say how it
        decides this or that. The matter picks the law.

        Parameters
        ----------
        body : str
            The key of the body.
        on : date
            The day of the election or the vote.
        matter : str
            What is decided, e.g. ``election``.

        Raises
        ------
        LawError
            If no version fits, or several do. Several mean that the dates on record
            overlap, which is a gap in the registry and not a choice to make here.
        """
        found = [
            law for law in self if law.body == body and law.matter == matter and law.is_in_force(on)
        ]
        if not found:
            matters = sorted({law.matter for law in self if law.body == body})
            raise LawError(
                f"no law on record for {matter!r} of {body!r} on {on}; "
                f"matters on record for this body: {matters}"
            )
        if len(found) > 1:
            raise LawError(
                f"several laws govern {matter!r} of {body!r} on {on}: "
                f"{sorted(law.id for law in found)}; record their dates"
            )
        return found[0]

    def run_term(self, term: Term, election: Trace) -> Timeline:
        """Run every event of a term, each under the law in force on its day.

        A law gets what it reads: the event, the chamber as it stands, and what the
        record or an earlier run holds, the election first.

        Parameters
        ----------
        term : Term
            Who won the seats, who left and who could follow.
        election : Trace
            The run of the election that formed the chamber.

        Returns
        -------
        Timeline
            The chamber from day to day.

        Raises
        ------
        MissingFactError
            If a law reads something that neither the record nor an earlier run holds.
        """
        timeline = Timeline(term.body, term.day_first_met, election, term.holders)
        recorded: dict[str, object] = {
            "reserves": term.reserves,
            "day_first_met": term.day_first_met,
            "by_elections_due": frozenset(),
        }
        for event in term.get_events():
            law = self.get_in_force(term.body, event.day, matter=MATTER_BY_EVENT[type(event)])
            known = {**recorded, **timeline.facts, "event": event}
            missing = [fact.name for fact in law.inputs if fact.name not in known]
            if missing:
                raise MissingFactError(
                    f"law {law.id!r} reads {missing} for the event of {event.day}, which neither "
                    f"the record of the term nor an earlier run holds"
                )
            trace = law.run(
                {fact: known[fact.name] for fact in law.inputs},
                origins={"chamber": timeline.states[-1].trace},
            )
            timeline.add(trace)
        return timeline
