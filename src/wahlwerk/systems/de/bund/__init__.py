"""The Bund: its laws on record."""

from wahlwerk.law import LawRegistry
from wahlwerk.systems.de.bund.gg import GG_1949_ART_63, GG_1949_ART_67

__all__ = ["GG_1949_ART_63", "GG_1949_ART_67", "LAWS"]

LAWS = LawRegistry([GG_1949_ART_63, GG_1949_ART_67])
"""Every law of the Bund on record."""
