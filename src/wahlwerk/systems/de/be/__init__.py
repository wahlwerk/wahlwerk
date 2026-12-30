"""Berlin: its laws on record."""

from wahlwerk.law import LawRegistry
from wahlwerk.systems.de.be.lwahlg import LWAHLG_2006, LWAHLG_2025

__all__ = [
    "LAWS",
    "LWAHLG_2006",
    "LWAHLG_2025",
]

LAWS = LawRegistry([LWAHLG_2006, LWAHLG_2025])
"""Every law of Berlin on record."""
