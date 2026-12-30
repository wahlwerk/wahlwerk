"""Wahlgesetz des Landes Sachsen-Anhalt (LWG): the Landtag of Sachsen-Anhalt.

The page of this law, provision by provision, is ``docs/laws/de.st.lwg.2021.md``.

The steps stand in the same order and form as in ``mv_lkwg.py``, so that the two can be
read side by side.

Two rules of it are built: the election (Sec. 31 to 35), and who follows a member who
leaves (Sec. 40), of which two versions differ in one setting.

Not modelled: Sec. 32 S. 2 (the Zweitstimmen of voters whose Erststimme elected an
Einzelbewerber are not counted), which the tally cannot express.
"""

from __future__ import annotations

from datetime import date
from fractions import Fraction

from wahlwerk import calc
from wahlwerk.engine import Phase, Step
from wahlwerk.law import Law
from wahlwerk.rules import (
    BY_ELECTION,
    BY_ELECTION_MATTER,
    BY_ELECTIONS_DUE,
    CHAMBER,
    DAY_FIRST_MET,
    ELECTION,
    ELECTION_INPUTS,
    EVENT,
    RESERVES,
    SUCCESSION_MATTER,
    ApplyThreshold,
    ApportionSeats,
    CallByElection,
    DeductUnitSeats,
    ElectOnePerUnit,
    FillByElection,
    FillFromReserve,
    FormChamber,
    RaiseByOverhang,
    RaiseChamberSize,
    SetCaucusSizeFromAllVotes,
    SetChamberSize,
    SetSeatsToApportion,
    SumVotes,
    VacateSeat,
)

__all__ = ["LWG_2021", "LWG_2021_SEC_40", "LWG_2021_SEC_43", "LWG_2025_SEC_40"]

VERSION_2021 = (
    "LWG in der Fassung der Bekanntmachung vom 18. Februar 2010 (GVBl. LSA S. 80), "
    "zuletzt geändert durch Artikel 2 des Gesetzes vom 19. März 2021 (GVBl. LSA S. 98)"
)
VERSION_2025 = (
    "LWG in der Fassung der Bekanntmachung vom 18. Februar 2010 (GVBl. LSA S. 80), "
    "zuletzt geändert durch Gesetz vom 7. Februar 2025 (GVBl. LSA S. 316)"
)
SOURCE_2021 = (
    "https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/"
    "Gesetze_8.WP/2021_Wahlgesetz_LWG.pdf"
)

# Sec. 35 (4) to (7): the seats of one chamber size, which Sec. 35 (8) repeats. After
# each division Sec. 35 (8a) measures the seats needed for a Fraktion.
ALLOCATE: tuple[Step, ...] = (
    SetSeatsToApportion(section="zweitstimme", level="land", provision="Sec. 35 (4)"),
    ApportionSeats(
        method=calc.compute_majority_first,
        section="zweitstimme",
        level="land",
        provision="Sec. 35 (5), (6)",
    ),
    DeductUnitSeats(provision="Sec. 35 (7)"),
    SetCaucusSizeFromAllVotes(
        share=Fraction(5, 100), section="zweitstimme", level="land", provision="Sec. 35 (8a)"
    ),
)

LWG_2021 = Law(
    id="de.st.lwg.2021",
    title="Wahlgesetz des Landes Sachsen-Anhalt (LWG)",
    body="de.st.landtag",
    matter=ELECTION,
    version=VERSION_2021,
    source=SOURCE_2021,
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
                    share=Fraction(5, 100),
                    section="zweitstimme",
                    level="land",
                    provision="Sec. 35 (3)",
                ),
            ),
        ),
        Phase(
            "allocate",
            (
                *ALLOCATE,
                RaiseByOverhang(
                    block=(RaiseChamberSize(factor=2, provision="Sec. 35 (8)"), *ALLOCATE),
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

# Sec. 40 (1): a member dies or leaves under the law. Of Sec. 7 (1), the cases that a
# successor from the list follows without more.
VACATE = VacateSeat(
    reasons=("death", "resignation", "loss-of-eligibility", "loss-of-capacity-for-office"),
    provision="Sec. 40 (1), (2); Sec. 7 (1) Nr. 2, 4, 5",
)

# Sec. 43 (1): two thirds of a term of five years (Art. 43 S. 1 Verf.) are 40 months.
CALL_BY_ELECTION = CallByElection(months=40, provision="Sec. 43 (1)")

LWG_2021_SEC_40 = Law(
    id="de.st.lwg.2021.sec40",
    title="Wahlgesetz des Landes Sachsen-Anhalt (LWG), Sec. 40: Übergang des Sitzes",
    body="de.st.landtag",
    matter=SUCCESSION_MATTER,
    version=VERSION_2021,
    source=SOURCE_2021,
    in_force_until=date(2025, 2, 20),
    inputs=(CHAMBER, EVENT, RESERVES, DAY_FIRST_MET, BY_ELECTIONS_DUE),
    protocol=(
        Phase(
            "succession",
            (
                VACATE,
                FillFromReserve(
                    left_party_since="election", provision="Sec. 40 (1) to (4); Sec. 47 (1), (4)"
                ),
                CALL_BY_ELECTION,
            ),
        ),
    ),
)
"""Sec. 40 LWG until 20 February 2025: leaving the party counts after the election."""

LWG_2025_SEC_40 = Law(
    id="de.st.lwg.2025.sec40",
    title="Wahlgesetz des Landes Sachsen-Anhalt (LWG), Sec. 40: Übergang des Sitzes",
    body="de.st.landtag",
    matter=SUCCESSION_MATTER,
    version=VERSION_2025,
    in_force_from=date(2025, 2, 21),
    inputs=(CHAMBER, EVENT, RESERVES, DAY_FIRST_MET, BY_ELECTIONS_DUE),
    protocol=(
        Phase(
            "succession",
            (
                VACATE,
                FillFromReserve(
                    left_party_since="nomination", provision="Sec. 40 (1) to (4); Sec. 47 (1), (4)"
                ),
                CALL_BY_ELECTION,
            ),
        ),
    ),
)
"""Sec. 40 LWG since 21 February 2025: leaving the party counts after the nomination."""

LWG_2021_SEC_43 = Law(
    id="de.st.lwg.2021.sec43",
    title="Wahlgesetz des Landes Sachsen-Anhalt (LWG), Sec. 43: Ersatzwahlen",
    body="de.st.landtag",
    matter=BY_ELECTION_MATTER,
    version=VERSION_2021,
    source=SOURCE_2021,
    inputs=(CHAMBER, BY_ELECTION, BY_ELECTIONS_DUE, *ELECTION_INPUTS),
    protocol=(
        Phase(
            "count",
            (
                SumVotes(
                    section="erststimme",
                    level="wahlkreis",
                    by="option",
                    provision="Sec. 45 (2); Sec. 31, 32",
                ),
            ),
        ),
        Phase(
            "qualify",
            (ElectOnePerUnit(section="erststimme", level="wahlkreis", provision="Sec. 43 (2)"),),
        ),
        Phase("succession", (FillByElection(provision="Sec. 43 (1), (3)"),)),
    ),
)
"""Sec. 43 (2), (3) LWG, the same in the versions of 2021 and 2025."""
