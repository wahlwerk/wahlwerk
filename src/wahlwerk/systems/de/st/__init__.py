"""Sachsen-Anhalt: its laws on record."""

from wahlwerk.law import LawRegistry
from wahlwerk.systems.de.st.lwg import (
    LWG_2021,
    LWG_2021_SEC_40,
    LWG_2021_SEC_43,
    LWG_2025_SEC_40,
)
from wahlwerk.systems.de.st.verf import (
    VERF_2020_ART_43,
    VERF_2020_ART_47,
    VERF_2020_ART_51,
    VERF_2020_ART_65,
    VERF_2020_ART_78,
)

__all__ = [
    "LAWS",
    "LWG_2021",
    "LWG_2021_SEC_40",
    "LWG_2021_SEC_43",
    "LWG_2025_SEC_40",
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
        VERF_2020_ART_43,
        VERF_2020_ART_47,
        VERF_2020_ART_51,
        VERF_2020_ART_65,
        VERF_2020_ART_78,
    ]
)
"""Every law of Sachsen-Anhalt on record."""
