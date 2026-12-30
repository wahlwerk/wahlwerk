"""Phase ``frame``: what the law fixes before any vote is looked at."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import ClassVar, cast

from wahlwerk.engine import Step
from wahlwerk.errors import StepError
from wahlwerk.facts import Fact
from wahlwerk.model import Hierarchy
from wahlwerk.rules.election.facts import HIERARCHIES, SIZE_CHAMBER, SIZE_MINIMUM, SIZE_PER_UNIT

__all__ = ["SetChamberSize", "SetChamberSizeByUnits", "SetChamberSizePerUnit"]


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


@dataclass(frozen=True, kw_only=True)
class SetChamberSizePerUnit(Step):
    """Set the seats of each unit as the law names them. The chamber has their sum.

    For a law that divides the seats in each part of the country by itself.

    Parameters
    ----------
    seats : tuple of (str, int)
        Each unit with the number of seats the law names for it.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If a unit is named twice.
    """

    seats: tuple[tuple[str, int], ...]
    phases: ClassVar[frozenset[str] | None] = frozenset({"frame"})

    def __post_init__(self) -> None:
        units = [unit for unit, _ in self.seats]
        if len(set(units)) != len(units):
            raise StepError(f"{self.name}: a unit is named twice in {units}")

    def get_reads(self) -> tuple[Fact, ...]:
        return ()

    def get_writes(self) -> tuple[Fact, ...]:
        return (SIZE_PER_UNIT, SIZE_CHAMBER, SIZE_MINIMUM)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        size = sum(seats for _, seats in self.seats)
        return {"size_per_unit": dict(self.seats), "size_chamber": size, "size_minimum": size}


@dataclass(frozen=True, kw_only=True)
class SetChamberSizeByUnits(Step):
    """Give the chamber one seat for each unit of ``level``.

    For a law that names no number, but the units that send a member each.

    Parameters
    ----------
    level : str
        The level of the units, e.g. ``constituency``.
    hierarchy : str
        The hierarchy the units stand in.
    provision : str or None
        The provision of the law this step follows.
    """

    level: str
    hierarchy: str = "electoral"
    phases: ClassVar[frozenset[str] | None] = frozenset({"frame"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (HIERARCHIES,)

    def get_writes(self) -> tuple[Fact, ...]:
        return (SIZE_CHAMBER, SIZE_MINIMUM)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        ways = cast(dict[str, Hierarchy], facts["hierarchies"])
        if self.hierarchy not in ways:
            raise StepError(f"{self.name}: the vote has no hierarchy {self.hierarchy!r}")
        seats = len(ways[self.hierarchy].get_units_at(self.level))
        return {"size_chamber": seats, "size_minimum": seats}
