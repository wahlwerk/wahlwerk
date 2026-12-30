"""Germany: the laws on record, and the registry that finds one by body and day.

Each Land has a folder with its own laws and its own ``LAWS``, and so has the Bund. Here they
stand together.
"""

from wahlwerk.law import LawRegistry
from wahlwerk.systems.de import be, bund, mv, st
from wahlwerk.systems.de.be import LWAHLG_1990, LWAHLG_1995, LWAHLG_1999, LWAHLG_2006, LWAHLG_2025
from wahlwerk.systems.de.bund import (
    BWAHLG_1956,
    BWAHLG_1964,
    BWAHLG_1985,
    BWAHLG_1990,
    BWAHLG_1993,
    BWAHLG_1998,
    BWAHLG_2008,
    BWAHLG_2013,
    BWAHLG_2020,
    BWAHLG_2024,
    GG_1949_ART_63,
    GG_1949_ART_67,
    WAHLG_1949,
    WAHLG_1953,
)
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
    "BWAHLG_1956",
    "BWAHLG_1964",
    "BWAHLG_1985",
    "BWAHLG_1990",
    "BWAHLG_1993",
    "BWAHLG_1998",
    "BWAHLG_2008",
    "BWAHLG_2013",
    "BWAHLG_2020",
    "BWAHLG_2024",
    "GG_1949_ART_63",
    "GG_1949_ART_67",
    "LAWS",
    "LKWG_2011",
    "LWAHLG_1990",
    "LWAHLG_1995",
    "LWAHLG_1999",
    "LWAHLG_2006",
    "LWAHLG_2025",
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
    "WAHLG_1949",
    "WAHLG_1953",
]

LAWS = LawRegistry([*be.LAWS, *bund.LAWS, *mv.LAWS, *st.LAWS])
"""Every German law on record."""
