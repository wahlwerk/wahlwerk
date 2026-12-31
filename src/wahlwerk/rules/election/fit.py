"""The votes of an election as another law asks for them.

A law names the votes on its own ballot paper and the units of its own country. To see what it
would have made of an election held elsewhere, its names are looked up in the votes there. What
they do not have is assumed, and every assumption is said.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import cast

from wahlwerk.engine import Loop, Phase, Step
from wahlwerk.errors import InputError, SeatsOutsideError
from wahlwerk.facts import Fact
from wahlwerk.model import INVALID, Hierarchy, ListsPerUnit, Tally, TallyRow
from wahlwerk.rules.election.allocate import RaiseToSeatsOutside, SetSeatsToApportion
from wahlwerk.rules.election.count import SumCastVotes, SumCastVotesPerUnit, SumVotes
from wahlwerk.rules.election.facts import HIERARCHIES, LISTS, TALLY
from wahlwerk.rules.election.lists import ApportionToLists
from wahlwerk.rules.election.qualify import ElectOnePerUnit

__all__ = ["Assumption", "Ballot", "fit_inputs", "fit_protocol", "get_ballot"]


@dataclass(frozen=True)
class Ballot:
    """What is voted on under a law: a person for a unit, and a party where there is such a vote.

    Parameters
    ----------
    section_unit : str
        The section of the paper that elects one person per unit, e.g. ``erststimme``.
    level_unit : str
        The level of these units, e.g. ``wahlkreis``.
    section_party : str
        The section that decides the seats of the parties, e.g. ``zweitstimme``. Where the paper
        has one vote only, it is the same as ``section_unit``.
    """

    section_unit: str
    level_unit: str
    section_party: str


@dataclass(frozen=True)
class Assumption:
    """Something a law asks for that the votes do not have, and what stands in for it.

    Parameters
    ----------
    kind : str
        ``vote`` for a section of the paper, ``unit`` for the units that elect one person each,
        ``whole`` for a level that is missing, so that the whole counts as one unit of it,
        ``lists`` for a level with one unit for which the record names no lists, so that every
        party has one list there,
        ``invalid`` for invalid votes that are not on record, so that none are counted, and
        ``size`` for a chamber too small for the seats won outside the division.
    asked : str
        The name in the law; for ``size`` its number of seats.
    used : str or None
        The name in the votes that stands in for it, ``None`` if nothing does; for ``size`` the
        number of seats the chamber begins with.
    """

    kind: str
    asked: str
    used: str | None = None


def _iterate_steps(protocol: Sequence[Step | Phase]) -> Iterator[Step]:
    """Every step, those of a phase and of a loop included."""
    for part in protocol:
        if isinstance(part, Phase):
            yield from _iterate_steps(part.steps)
        else:
            yield part
            if isinstance(part, Loop):
                yield from _iterate_steps(part.block)


def get_ballot(protocol: Sequence[Step | Phase]) -> Ballot:
    """Read from the steps of a law what is voted on.

    Raises
    ------
    InputError
        If the law elects nobody in a unit.
    """
    steps = list(_iterate_steps(protocol))
    unit = next((step for step in steps if isinstance(step, ElectOnePerUnit)), None)
    if unit is None:
        raise InputError("no step of the law elects one person per unit")
    party = next(
        (step.section for step in steps if isinstance(step, SumVotes) and step.by == "party"),
        unit.section,
    )
    return Ballot(unit.section, unit.level, party)


def fit_inputs(
    inputs: Mapping[Fact, object], ballot: Ballot, protocol: Sequence[Step | Phase]
) -> tuple[dict[Fact, object], tuple[Assumption, ...]]:
    """The inputs of an election with everything another law asks for.

    A vote is matched by what it decides: the vote for a person in a unit stands in for the vote
    for a person in a unit, and the vote for a party for that for a party. On a paper with one
    vote this one does for both. A law that finds all it asks for gets the inputs as they are.

    Parameters
    ----------
    inputs : Mapping of Fact to object
        The inputs of the election.
    ballot : Ballot
        What was voted on there, from :func:`get_ballot` of the law it was held under.
    protocol : Sequence of Step or Phase
        The protocol that is to run.

    Returns
    -------
    tuple of (dict of Fact to object, tuple of Assumption)
        The inputs to run the protocol with, and what had to be assumed.
    """
    steps = list(_iterate_steps(protocol))
    counting = [
        step for step in steps if isinstance(step, (SumVotes, SumCastVotes, SumCastVotesPerUnit))
    ]
    tally, added = _add_sections(cast(Tally, inputs[TALLY]), ballot, counting)
    ways, levels = _add_levels(
        cast("dict[str, Hierarchy]", inputs[HIERARCHIES]), ballot, steps, tally
    )
    fitted = {**inputs, TALLY: tally, HIERARCHIES: ways}
    single: list[Assumption] = []
    if LISTS in inputs:
        # where the whole is the one unit of a level, no party had a list for a part of it
        lists = cast("tuple[ListsPerUnit, ...]", inputs[LISTS])
        whole = [its.asked for its in levels if its.kind == "whole"]
        single = _find_single_lists(lists, whole, steps, ways)
        fitted[LISTS] = (
            *lists,
            *(ListsPerUnit(level=level, parties=frozenset()) for level in whole),
            *(ListsPerUnit(level=its.asked, parties=frozenset()) for its in single),
        )
    assumed = (*added, *levels, *single)
    if not assumed:
        return dict(inputs), assumed
    return fitted, assumed


def fit_protocol(
    protocol: Sequence[Step | Phase], error: SeatsOutsideError
) -> tuple[tuple[Step | Phase, ...], Assumption]:
    """The protocol with room for the seats won outside the division.

    A law can be run on votes under which more units are won by independents and by parties below
    the threshold than it gives the chamber seats. It has no rule for that. This one lets the
    chamber begin with as many seats as were won there.

    Parameters
    ----------
    protocol : Sequence of Step or Phase
        The protocol that stopped.
    error : SeatsOutsideError
        What it stopped with.

    Returns
    -------
    tuple of (tuple of Step or Phase, Assumption)
        The protocol to run instead, and what it assumes.

    Raises
    ------
    InputError
        If the protocol has no step that sets the seats to divide.
    """

    def fit(steps: Sequence[Step | Phase]) -> Iterator[Step | Phase]:
        for part in steps:
            if isinstance(part, Phase):
                yield replace(part, steps=tuple(cast("Iterator[Step]", fit(part.steps))))
                continue
            step = next(
                (its for its in _iterate_steps([part]) if isinstance(its, SetSeatsToApportion)),
                None,
            )
            if step is not None:
                added.append(RaiseToSeatsOutside(section=step.section, level=step.level))
                yield added[-1]
            yield part

    added: list[Step] = []
    fitted = tuple(fit(protocol))
    if not added:
        raise InputError("no step of the protocol sets the seats to divide")
    return fitted, Assumption("size", str(error.size), str(error.outside))


def _add_sections(
    tally: Tally, ballot: Ballot, counting: Sequence[SumVotes | SumCastVotes | SumCastVotesPerUnit]
) -> tuple[Tally, list[Assumption]]:
    """The tally with the sections the steps count, each from the vote that decides the same."""
    held = {row.section for row in tally.rows}
    rows = list(tally.rows)
    assumed = []
    by_person = {step.section for step in counting if isinstance(step, SumVotes)} - {
        step.section for step in counting if isinstance(step, SumVotes) and step.by == "party"
    }
    for section in dict.fromkeys(step.section for step in counting):
        if section in held:
            continue
        source = ballot.section_unit if section in by_person else ballot.section_party
        if source not in held:
            continue  # not on record; the step that counts it says so
        rows += [replace(row, section=section) for row in tally.rows if row.section == source]
        assumed.append(Assumption("vote", section, source))
    for section in dict.fromkeys(
        step.section for step in counting if not isinstance(step, SumVotes)
    ):
        its = [row for row in rows if row.section == section]
        if its and not any(row.kind == INVALID for row in its):
            rows.append(TallyRow(its[0].unit, INVALID, section, None, None, 0))
            assumed.append(Assumption("invalid", section))
    return (Tally(rows) if assumed else tally), assumed


def _find_single_lists(
    lists: Sequence[ListsPerUnit],
    whole: Sequence[str],
    steps: Sequence[Step],
    ways: Mapping[str, Hierarchy],
) -> list[Assumption]:
    """The levels with one unit whose lists a step asks for and the record does not name."""
    named = {its.level for its in lists} | set(whole)
    asked = dict.fromkeys(step.level for step in steps if isinstance(step, ApportionToLists))
    assumed = []
    for level in asked:
        if level in named:
            continue
        numbers = [
            len(way.get_units_at(level)) for way in ways.values() if level in way.get_levels()
        ]
        # with one unit, a list for the unit and a list for the whole are the same list
        if numbers and all(number == 1 for number in numbers):
            assumed.append(Assumption("lists", level))
    return assumed


def _add_levels(
    ways: Mapping[str, Hierarchy], ballot: Ballot, steps: Sequence[Step], tally: Tally
) -> tuple[dict[str, Hierarchy], list[Assumption]]:
    """The hierarchies with the levels the steps ask for."""
    filled = dict(ways)
    assumed = []
    units = {step.level for step in steps if isinstance(step, ElectOnePerUnit)}
    asked = dict.fromkeys(
        (getattr(step, "hierarchy"), getattr(step, "level"))  # noqa: B009 -- not every step has them
        for step in steps
        if hasattr(step, "hierarchy") and hasattr(step, "level")
    )
    for name, level in asked:
        if name in filled and level in filled[name].get_levels():
            continue
        if name not in filled:
            whole = f"whole.{level}"
            # every unit that is known lies in the whole: those with a winner are asked for too
            known = [unit for way in ways.values() for unit, _, _ in way.get_items()]
            below = dict.fromkeys((*known, *(row.unit for row in tally.rows)), ("counted", whole))
            filled[name] = Hierarchy(name, {whole: (level, None), **below})
            assumed.append(Assumption("whole", level))
            continue
        items = filled[name].get_items()
        if level in units:
            filled[name] = Hierarchy(
                name,
                {
                    unit: (level if its == ballot.level_unit else its, parent)
                    for unit, its, parent in items
                },
            )
            assumed.append(Assumption("unit", level, ballot.level_unit))
            continue
        # one unit between the top and everything that lay right under it
        (top,) = (unit for unit, _, parent in items if parent is None)
        whole = f"{top}.{level}"
        filled[name] = Hierarchy(
            name,
            {
                whole: (level, top),
                **{unit: (its, whole if parent == top else parent) for unit, its, parent in items},
            },
        )
        assumed.append(Assumption("whole", level))
    return filled, assumed
