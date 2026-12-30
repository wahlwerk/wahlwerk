"""Berlin: its laws on record."""

from wahlwerk.law import LawRegistry
from wahlwerk.systems.de.be.lwahlg import (
    LWAHLG_1990,
    LWAHLG_1995,
    LWAHLG_1999,
    LWAHLG_2006,
    LWAHLG_2025,
)

__all__ = [
    "LAWS",
    "LWAHLG_1990",
    "LWAHLG_1995",
    "LWAHLG_1999",
    "LWAHLG_2006",
    "LWAHLG_2025",
]

LAWS = LawRegistry([LWAHLG_1990, LWAHLG_1995, LWAHLG_1999, LWAHLG_2006, LWAHLG_2025])
"""Every law of Berlin on record."""
