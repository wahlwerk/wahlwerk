"""A draw that settled a tie."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass

from wahlwerk.errors import InputError

__all__ = ["Lot"]


@dataclass(frozen=True, kw_only=True)
class Lot:
    """A draw that was held because the votes left a tie, and who won it.

    It is a record, never drawn here. It settles only the tie it was held for: the same
    names, tied over the same thing. That is either the seat of one unit, or the last of
    a number of seats that were divided.

    Parameters
    ----------
    section : str
        The vote on the paper the tie arose in.
    unit : str or None
        The unit whose seat was tied, ``None`` for a tie over the last seats of a division.
    seats_to_apportion : int or None
        The seats that were divided when the tie arose, ``None`` for the seat of a unit. A
        chamber that is raised divides again, and a tie at another size is another tie.
    tied : frozenset of str
        Everyone with an equal claim: options in a unit, parties in a division.
    winners : frozenset of str
        Those the lot gave a seat, one each.
    source : str or None
        The record of the draw, ``None`` if it is not known.

    Raises
    ------
    InputError
        If it names both a unit and a number of seats or neither, nobody or everybody
        wins, a winner was not tied, or the seat of a unit has several winners.
    """

    section: str
    unit: str | None = None
    seats_to_apportion: int | None = None
    tied: frozenset[str]
    winners: frozenset[str]
    source: str | None = None

    def __post_init__(self) -> None:
        if (self.unit is None) == (self.seats_to_apportion is None):
            raise InputError(
                "a lot names either the unit whose seat was tied or the seats that were "
                f"divided, got unit {self.unit!r} and seats {self.seats_to_apportion!r}"
            )
        if not self.winners < self.tied or not self.winners:
            raise InputError(
                f"a lot is won by some of those who were tied, not by none or all of them: "
                f"tied {sorted(self.tied)}, winners {sorted(self.winners)}"
            )
        if self.unit is not None and len(self.winners) != 1:
            raise InputError(
                f"the lot for {self.unit!r} gives one seat, but names {sorted(self.winners)}"
            )

    def is_for(self, section: str, place: str | int, tied: Collection[str]) -> bool:
        """Whether it was held for this tie; ``place`` is the unit or the seats divided."""
        own = self.unit if self.unit is not None else self.seats_to_apportion
        return self.section == section and own == place and self.tied == frozenset(tied)
