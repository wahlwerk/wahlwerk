"""Germany: the laws on record, and the registry that finds one by body and day."""

from wahlwerk.law import LawRegistry
from wahlwerk.systems.de.mv_lkwg import LKWG_2011
from wahlwerk.systems.de.parties import PARTY_COLORS
from wahlwerk.systems.de.st_lwg import (
    LWG_2021,
    LWG_2021_SEC_40,
    LWG_2021_SEC_43,
    LWG_2025_SEC_40,
)
from wahlwerk.systems.de.st_verf import (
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

LAWS = LawRegistry(
    [
        LWG_2021,
        LWG_2021_SEC_40,
        LWG_2021_SEC_43,
        LWG_2025_SEC_40,
        LKWG_2011,
        VERF_2020_ART_43,
        VERF_2020_ART_47,
        VERF_2020_ART_51,
        VERF_2020_ART_65,
        VERF_2020_ART_78,
    ]
)
"""Every German law on record."""
