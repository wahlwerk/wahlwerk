"""Winners of units, for a vote whose counts for persons were not published."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from wahlwerk.errors import InputError
from wahlwerk.io.files import read_rows
from wahlwerk.model import Hierarchy, UnitResult

__all__ = ["WINNER_COLUMNS", "read_winners"]

WINNER_COLUMNS = ("within", "party", "count", "source")


def read_winners(
    directory: str | Path, hierarchy: Hierarchy, *, level: str
) -> tuple[UnitResult, ...]:
    """Read ``winners.csv`` of a bundle: how many units each party won in a larger one.

    The file says how many units a party won, not which. The units are therefore given to the
    parties in the order of the rows, and each result has 0 votes, because none are on record.
    The seats of a party do not depend on which unit it was.

    Parameters
    ----------
    directory : str or Path
        The folder of the bundle.
    hierarchy : Hierarchy
        How the units lie in the larger ones.
    level : str
        The level of the units that were won, e.g. a constituency.

    Returns
    -------
    tuple of UnitResult
        One per unit of ``level``, in the order of the units.

    Raises
    ------
    InputError
        If the file is missing or malformed, or the units won in a larger one are not as many
        as lie in it.
    """
    path = Path(directory) / "winners.csv"
    parties: dict[str, list[str]] = defaultdict(list)
    for number, (within, party, count, source) in read_rows(path, WINNER_COLUMNS):
        if not party or not count.isdecimal() or not source:
            raise InputError(f"{path}, row {number}: a party, a whole number and a source needed")
        parties[within] += [party] * int(count)
    units: dict[str, list[str]] = defaultdict(list)
    for unit in hierarchy.get_units_at(level):
        parent = hierarchy.get_parent(unit)
        if parent is None:
            raise InputError(f"{path}: {unit!r} lies in no larger unit")
        units[parent].append(unit)
    if {name: len(found) for name, found in units.items()} != {
        name: len(found) for name, found in parties.items()
    }:
        raise InputError(f"{path}: the units won are not as many as the units of level {level!r}")
    return tuple(
        UnitResult(unit, party, party, 0)
        for within, found in units.items()
        for unit, party in zip(sorted(found), parties[within], strict=True)
    )
