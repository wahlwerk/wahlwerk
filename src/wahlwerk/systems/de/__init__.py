"""Germany: the laws on record, and the registry that finds one by body and day."""

from wahlwerk.law import LawRegistry
from wahlwerk.systems.de.mv import LKWG_2011
from wahlwerk.systems.de.st import LWG_2021

__all__ = ["LAWS", "LKWG_2011", "LWG_2021"]

LAWS = LawRegistry([LWG_2021, LKWG_2011])
"""Every German law on record."""
