"""Landes- und Kommunalwahlgesetz (LKWG M-V): the Landtag of Mecklenburg-Vorpommern.

The page of this law, provision by provision, is ``docs/laws/de.mv.lkwg.2011.md``.

Not modelled: Sec. 58 (2) S. 2 (the Zweitstimmen of voters whose Erststimme elected an
Einzelbewerber or a candidate of a party without a Landesliste are not counted), which
the tally cannot express, and Sec. 58 (5) S. 4 (a list with fewer names than seats),
which needs the nominations.
"""

from __future__ import annotations

from datetime import date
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
    RaiseUntilBalanced,
    SetChamberSize,
    SetSeatsToApportion,
    SumVotes,
)

__all__ = ["LKWG_2011"]

# Sec. 58 (2) S. 3 to (5): the seats of one chamber size, which Sec. 58 (6) repeats.
ALLOCATE: tuple[Step, ...] = (
    SetSeatsToApportion(section="zweitstimme", level="land", provision="Sec. 58 (2) S. 3"),
    ApportionSeats(
        method=calc.compute_majority_first,
        section="zweitstimme",
        level="land",
        provision="Sec. 58 (3), (4)",
    ),
    DeductUnitSeats(provision="Sec. 58 (5)"),
)

LKWG_2011 = Law(
    id="de.mv.lkwg.2011",
    title=(
        "Gesetz über die Wahlen im Land Mecklenburg-Vorpommern "
        "(Landes- und Kommunalwahlgesetz - LKWG M-V)"
    ),
    matter=ELECTION,
    body="de.mv.landtag",
    version=(
        "LKWG M-V vom 16. Dezember 2010 (GVOBl. M-V S. 690), Fassung gültig vom "
        "1. September 2026 bis 31. Dezember 2028, zuletzt geändert durch Artikel 12 des "
        "Gesetzes vom 8. Juli 2026 (GVOBl. M-V S. 719, 731)"
    ),
    source="https://www.landesrecht-mv.de/bsmv/document/jlr-LKWGMVrahmen",
    in_force_from=date(2011, 1, 1),
    inputs=ELECTION_INPUTS,
    protocol=(
        Phase("frame", (SetChamberSize(seats=71, provision="Art. 20 (2) Verf. M-V"),)),
        Phase(
            "count",
            (
                SumVotes(section="erststimme", level="wahlkreis", by="option", provision="Sec. 57"),
                SumVotes(
                    section="zweitstimme", level="land", by="party", provision="Sec. 58 (2) S. 1"
                ),
            ),
        ),
        Phase(
            "qualify",
            (
                ElectOnePerUnit(section="erststimme", level="wahlkreis", provision="Sec. 57"),
                ApplyThreshold(
                    share=Fraction(5, 100),
                    section="zweitstimme",
                    level="land",
                    provision="Sec. 58 (1)",
                ),
            ),
        ),
        Phase(
            "allocate",
            (
                RaiseUntilBalanced(
                    block=ALLOCATE, limit=2, has_odd_size=True, provision="Sec. 58 (6)"
                ),
            ),
        ),
        # No provision of its own: it assembles what Sec. 57 and 58 have decided.
        Phase("form", (FormChamber(provision="Sec. 57, 58"),)),
    ),
)
"""The LKWG as it has governed the Landtag elections since 2011."""
