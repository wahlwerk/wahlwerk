"""The facts more than one part of the rules reads or writes."""

from __future__ import annotations

from wahlwerk.facts import Fact
from wahlwerk.model import Chamber, Counts

__all__ = ["CHAMBER", "MANDATES_UNIT", "SIZE_CAUCUS", "get_counts_fact"]

CHAMBER = Fact("chamber", Chamber, "The mandates of the body.")
MANDATES_UNIT = Fact("mandates_unit", tuple, "The winner of the seat of each unit.")
SIZE_CAUCUS = Fact("size_caucus", int, "The seats a party needs to form a caucus.")


def get_counts_fact(section: str, level: str, by: str) -> Fact:
    """The fact that holds the votes of ``section`` per unit of ``level`` and per ``by``."""
    return Fact(
        f"{section} per {level} and {by}",
        Counts,
        f"The votes of the {section}, summed per {level} and per {by}.",
    )
