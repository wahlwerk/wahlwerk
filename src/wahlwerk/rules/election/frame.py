"""Phase ``frame``: what the law fixes before any vote is looked at."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import ClassVar

from wahlwerk.engine import Step
from wahlwerk.facts import Fact
from wahlwerk.rules.election.facts import SIZE_CHAMBER, SIZE_MINIMUM

__all__ = ["SetChamberSize"]


@dataclass(frozen=True, kw_only=True)
class SetChamberSize(Step):
    """Set the size of the chamber as the law names it, which is also its minimum.

    Parameters
    ----------
    seats : int
        The number of seats the law names.
    provision : str or None
        The provision of the law this step follows.
    """

    seats: int
    phases: ClassVar[frozenset[str] | None] = frozenset({"frame"})

    def get_reads(self) -> tuple[Fact, ...]:
        return ()

    def get_writes(self) -> tuple[Fact, ...]:
        return (SIZE_CHAMBER, SIZE_MINIMUM)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        return {"size_chamber": self.seats, "size_minimum": self.seats}
