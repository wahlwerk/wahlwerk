"""The United Kingdom as a whole: its laws on record."""

from wahlwerk.law import LawRegistry
from wahlwerk.systems.uk.union.rpa import RPA_2010

__all__ = ["LAWS", "RPA_2010"]

LAWS = LawRegistry([RPA_2010])
"""Every law of the Union on record."""
