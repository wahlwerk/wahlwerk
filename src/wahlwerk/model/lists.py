"""Which parties stand with a list per unit instead of one for the whole."""

from __future__ import annotations

from dataclasses import dataclass

from wahlwerk.errors import InputError

__all__ = ["ListsPerUnit"]


@dataclass(frozen=True, kw_only=True)
class ListsPerUnit:
    """The parties that stood with a list of their own in each unit of a level.

    Every other party of the vote stood with one list for the whole. The counts do not
    say which is the case, so it is a record of its own.

    Parameters
    ----------
    level : str
        The level of the units that have lists, e.g. a region or a district.
    parties : frozenset of str
        The parties with a list per unit, empty if none chose that.
    source : str or None
        Where this is published, ``None`` if it is not known.

    Raises
    ------
    InputError
        If no level is named.
    """

    level: str
    parties: frozenset[str]
    source: str | None = None

    def __post_init__(self) -> None:
        if not self.level:
            raise InputError("lists per unit need the level of the units")
