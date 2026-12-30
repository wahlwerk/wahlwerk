"""The United Kingdom: the laws on record, and the registry that finds one by body and day.

Each part of the country has a folder with its own laws and its own ``LAWS``; ``union`` is
the country as a whole. Here they stand together.
"""

from wahlwerk.law import LawRegistry
from wahlwerk.systems.uk import union
from wahlwerk.systems.uk.parties import PARTY_COLORS
from wahlwerk.systems.uk.union import RPA_2010

__all__ = ["LAWS", "PARTY_COLORS", "RPA_2010"]

LAWS = LawRegistry([*union.LAWS])
"""Every law of the United Kingdom on record."""
