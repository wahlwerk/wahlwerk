"""Germany: the laws on record, and the registry that finds one by body and day.

Each Land has a folder with its own laws and its own ``LAWS``. Here they stand together.
"""

from wahlwerk.law import LawRegistry
from wahlwerk.systems.de import mv, st
from wahlwerk.systems.de.mv import LKWG_2011
from wahlwerk.systems.de.parties import PARTY_COLORS
from wahlwerk.systems.de.st import (
    LWG_2021,
    LWG_2021_SEC_40,
    LWG_2021_SEC_43,
    LWG_2025_SEC_40,
    VERF_2020_ART_43,
    VERF_2020_ART_47,
    VERF_2020_ART_51,
    VERF_2020_ART_65,
    VERF_2020_ART_78,
)

__all__ = [
    "LAWS",
    "LKWG_2011",
    "LWG_2021",
    "LWG_2021_SEC_40",
    "LWG_2021_SEC_43",
    "LWG_2025_SEC_40",
    "PARTY_COLORS",
    "VERF_2020_ART_43",
    "VERF_2020_ART_47",
    "VERF_2020_ART_51",
    "VERF_2020_ART_65",
    "VERF_2020_ART_78",
]

LAWS = LawRegistry([*st.LAWS, *mv.LAWS])
"""Every German law on record."""
