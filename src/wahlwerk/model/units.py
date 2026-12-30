"""How the units of a vote group upwards, and who won the seat of one."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from wahlwerk.errors import InputError
from wahlwerk.model.lots import Lot

__all__ = ["Hierarchy", "UnitResult"]


class Hierarchy:
    """One way the units of a vote group upwards: by constituency, by municipality.

    Parameters
    ----------
    name : str
        The name of the hierarchy, e.g. ``electoral``.
    units : Mapping of str to tuple of (str, str or None)
        For every unit its level and the unit it lies in (``None`` at the top).
    """

    def __init__(self, name: str, units: Mapping[str, tuple[str, str | None]]) -> None:
        self.name = name
        self._units: dict[str, tuple[str, str | None]] = dict(units)
        for unit, (_, parent) in self._units.items():
            if parent is not None and parent not in self._units:
                raise InputError(
                    f"hierarchy {name!r}: unit {unit!r} lies in {parent!r}, which is not listed"
                )
        for unit in self._units:  # walking up must end at a top unit
            seen = {unit}
            parent = self._units[unit][1]
            while parent is not None:
                if parent in seen:
                    raise InputError(f"hierarchy {name!r}: unit {unit!r} lies in itself")
                seen.add(parent)
                parent = self._units[parent][1]

    def __contains__(self, unit: object) -> bool:
        return unit in self._units

    def __len__(self) -> int:
        return len(self._units)

    def get_items(self) -> tuple[tuple[str, str, str | None], ...]:
        """Every unit with its level and the unit it lies in, sorted by unit."""
        return tuple((unit, level, parent) for unit, (level, parent) in sorted(self._units.items()))

    def _entry(self, unit: str) -> tuple[str, str | None]:
        if unit not in self._units:
            raise InputError(f"hierarchy {self.name!r} has no unit {unit!r}")
        return self._units[unit]

    def get_level(self, unit: str) -> str:
        """The level of ``unit``."""
        return self._entry(unit)[0]

    def get_parent(self, unit: str) -> str | None:
        """The unit that ``unit`` lies in, ``None`` at the top."""
        return self._entry(unit)[1]

    def get_levels(self) -> frozenset[str]:
        """Every level that occurs."""
        return frozenset(level for level, _ in self._units.values())

    def get_units_at(self, level: str) -> tuple[str, ...]:
        """Every unit of ``level``, sorted."""
        found = tuple(sorted(unit for unit, (its, _) in self._units.items() if its == level))
        if not found:
            raise InputError(
                f"hierarchy {self.name!r} has no level {level!r}; "
                f"it has {sorted(self.get_levels())}"
            )
        return found

    def get_ancestor(self, unit: str, level: str) -> str:
        """The unit of ``level`` that ``unit`` lies in, or ``unit`` itself.

        Raises
        ------
        InputError
            If nothing of ``level`` lies above ``unit``.
        """
        current: str | None = unit
        while current is not None:
            its_level, parent = self._entry(current)
            if its_level == level:
                return current
            current = parent
        raise InputError(f"hierarchy {self.name!r}: nothing of level {level!r} above {unit!r}")


@dataclass(frozen=True)
class UnitResult:
    """Who won the seat of one unit, e.g. a constituency.

    Parameters
    ----------
    unit : str
        The unit.
    option : str
        The winning option.
    party : str or None
        The party behind it, ``None`` for an independent candidate.
    votes : int
        The votes it won with.
    lot : Lot or None
        The lot that decided between options with the same number of votes, ``None`` if
        the votes did.
    """

    unit: str
    option: str
    party: str | None
    votes: int
    lot: Lot | None = None
