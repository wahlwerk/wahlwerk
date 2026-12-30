"""Mecklenburg-Vorpommern: its laws on record."""

from wahlwerk.law import LawRegistry
from wahlwerk.systems.de.mv.lkwg import LKWG_2011

__all__ = [
    "LAWS",
    "LKWG_2011",
]

LAWS = LawRegistry([LKWG_2011])
"""Every law of Mecklenburg-Vorpommern on record."""
