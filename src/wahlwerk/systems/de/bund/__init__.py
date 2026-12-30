"""The Bund: its laws on record."""

from wahlwerk.law import LawRegistry
from wahlwerk.systems.de.bund.bwahlg import (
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
)
from wahlwerk.systems.de.bund.gg import GG_1949_ART_63, GG_1949_ART_67
from wahlwerk.systems.de.bund.wahlg import WAHLG_1949, WAHLG_1953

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
    "WAHLG_1949",
    "WAHLG_1953",
]

LAWS = LawRegistry(
    [
        WAHLG_1949,
        WAHLG_1953,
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
    ]
)
"""Every law of the Bund on record."""
