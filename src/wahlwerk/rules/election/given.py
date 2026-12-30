"""A run that starts from a result, where the votes behind it are not on record."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from wahlwerk.engine import Phase, Step

__all__ = ["leave_out_section"]


def leave_out_section(protocol: Sequence[Step | Phase], section: str) -> tuple[Step | Phase, ...]:
    """The protocol without the steps that work on the votes of one section.

    For a vote where those counts were not published. What the steps would have written is then
    given to the run as an input, such as the winners of the units.

    Parameters
    ----------
    protocol : Sequence of Step or Phase
        The protocol of a law.
    section : str
        The section on the paper whose votes are missing.

    Returns
    -------
    tuple of Step or Phase
        The other steps, in the same phases and the same order.
    """

    def is_kept(step: Step) -> bool:
        return getattr(step, "section", None) != section

    kept: list[Step | Phase] = []
    for part in protocol:
        if isinstance(part, Phase):
            kept.append(replace(part, steps=tuple(step for step in part.steps if is_kept(step))))
        elif is_kept(part):
            kept.append(part)
    return tuple(kept)
