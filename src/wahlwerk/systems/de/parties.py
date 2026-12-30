"""The colours of German parties in drawings, each for a light and a dark background.

A party has the colour it is usually shown in, toned to sit beside the others. The keys
are the party slugs of the archive. The order is the one drawings use from left to right;
it is a convention of ours and not the seating of any chamber.
"""

from __future__ import annotations

from collections.abc import Mapping

__all__ = ["PARTY_COLORS"]

PARTY_COLORS: Mapping[str, tuple[str, str]] = {
    "linke": ("#b3276d", "#dc5a98"),
    "pds": ("#b3276d", "#dc5a98"),
    "linkspartei-pds": ("#b3276d", "#dc5a98"),
    "bsw": ("#6d2a55", "#b0619a"),
    "gruene": ("#3e8a25", "#62b046"),
    "gruene-al": ("#3e8a25", "#62b046"),
    "buendnis-90-gruene": ("#8fb83a", "#a9d15a"),
    "piraten": ("#c65a00", "#f0883e"),
    "spd": ("#d0141e", "#ec4a4f"),
    "ssw": ("#003c8f", "#4f7fcf"),
    "fdp": ("#d9a800", "#f0c93a"),
    "cdu-csu": ("#2a2c31", "#c9c7c0"),
    "cdu": ("#2a2c31", "#c9c7c0"),
    "csu": ("#0080c8", "#3a9ee0"),
    "fw": ("#e58a00", "#f5ab40"),
    "afd": ("#0a8fcf", "#3aa9e0"),
    "npd": ("#7a4a1f", "#b07a48"),
}
"""Per party the colour on a light and on a dark background."""
