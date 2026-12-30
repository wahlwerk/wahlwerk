"""Wahlgesetz des Landes Sachsen-Anhalt (LWG): the Landtag of Sachsen-Anhalt.

The page of this law, provision by provision, is ``docs/laws/de.st.lwg.2021.md``.

Not modelled: Sec. 32 S. 2 (the Zweitstimmen of voters whose Erststimme elected an
Einzelbewerber are not counted), which the tally cannot express.
"""

from __future__ import annotations

from fractions import Fraction

from wahlwerk import calc
from wahlwerk.engine import Phase, Step
from wahlwerk.law import Law
from wahlwerk.rules import (
    ELECTION,
    ELECTION_INPUTS,
    ApplyThreshold,
    ApportionSeats,
    DeductUnitSeats,
    ElectOnePerUnit,
    FormChamber,
    RaiseByOverhang,
    RaiseChamberSize,
    SetCaucusSizeFromAllVotes,
    SetChamberSize,
    SetSeatsToApportion,
    SumVotes,
)

__all__ = ["LWG_2021"]

FIVE_PERCENT = Fraction(5, 100)

# Sec. 35 (4) to (7): the seats of one chamber size, which Sec. 35 (8) repeats.
ALLOCATE: tuple[Step, ...] = (
    SetSeatsToApportion(section="zweitstimme", level="land", provision="Sec. 35 (4)"),
    ApportionSeats(
        method=calc.compute_majority_first,
        section="zweitstimme",
        level="land",
        provision="Sec. 35 (5), (6)",
    ),
    DeductUnitSeats(provision="Sec. 35 (7)"),
)

# Sec. 35 (8a): the seats needed for a Fraktion, measured after each division.
CAUCUS = SetCaucusSizeFromAllVotes(
    share=FIVE_PERCENT, section="zweitstimme", level="land", provision="Sec. 35 (8a)"
)

LWG_2021 = Law(
    id="de.st.lwg.2021",
    title="Wahlgesetz des Landes Sachsen-Anhalt (LWG)",
    matter=ELECTION,
    body="de.st.landtag",
    version=(
        "LWG in der Fassung der Bekanntmachung vom 18. Februar 2010 (GVBl. LSA S. 80), "
        "zuletzt geändert durch Artikel 2 des Gesetzes vom 19. März 2021 (GVBl. LSA S. 98)"
    ),
    source=(
        "https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/"
        "Gesetze_8.WP/2021_Wahlgesetz_LWG.pdf"
    ),
    # The day it first applied is not on record, so in_force_from stays open.
    inputs=ELECTION_INPUTS,
    protocol=(
        Phase("frame", (SetChamberSize(seats=83, provision="Sec. 1 (1)"),)),
        Phase(
            "count",
            (
                SumVotes(
                    section="erststimme", level="wahlkreis", by="option", provision="Sec. 31, 32"
                ),
                SumVotes(section="zweitstimme", level="land", by="party", provision="Sec. 35 (2)"),
            ),
        ),
        Phase(
            "qualify",
            (
                ElectOnePerUnit(section="erststimme", level="wahlkreis", provision="Sec. 33"),
                ApplyThreshold(
                    share=FIVE_PERCENT, section="zweitstimme", level="land", provision="Sec. 35 (3)"
                ),
            ),
        ),
        Phase(
            "allocate",
            (
                *ALLOCATE,
                CAUCUS,
                RaiseByOverhang(
                    block=(
                        RaiseChamberSize(factor=2, provision="Sec. 35 (8)"),
                        *ALLOCATE,
                        CAUCUS,
                    ),
                    number_rounds_full=2,
                    provision="Sec. 35 (8), (8a)",
                ),
            ),
        ),
        # No provision of its own: it assembles what Sec. 33 and 35 have decided.
        Phase("form", (FormChamber(provision="Sec. 33, 35"),)),
    ),
)
"""The LWG as it governed the Landtag elections of 2021 and 2026."""
