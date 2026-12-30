"""Landeswahlgesetz (LWahlG) of Berlin: the Abgeordnetenhaus von Berlin.

The pages of this law, provision by provision, are ``docs/laws/de/be/lwahlg.2006.md`` and
``docs/laws/de/be/lwahlg.2025.md``.

The steps stand in the same order and form as in ``st/lwg.py`` and ``mv/lkwg.py``, so that
the three can be read side by side. What only Berlin has: a party stands with one
Landesliste or with a Bezirksliste in each Bezirk, one Wahlkreis seat does in place of 5 %,
and the chamber is raised once, to a size worked out from the Zweitstimmen, where the other
two raise it round by round.

The two versions differ in the threshold: until 29 April 2025 the 5 % were those of all
Zweitstimmen cast, invalid ones included, and since then those of the valid ones. How the
chamber is raised stood in Sec. 73 (6) of the Landeswahlordnung (LWO) until 2025. The new LWO
has no such rule, and the Landeswahlleitung went on using the old one in 2026.

Not modelled: Sec. 17 (4) on a list with fewer names than seats, which needs the
nominations.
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
    LISTS,
    ApplyThreshold,
    ApportionSeats,
    ApportionToLists,
    DeductUnitSeatsPerList,
    ElectOnePerUnit,
    FormChamber,
    RaiseInProportion,
    SetChamberSize,
    SetSeatsToApportion,
    SumCastVotes,
    SumVotes,
)

__all__ = ["LWAHLG_2006", "LWAHLG_2025"]

VERSION_2006 = (
    "LWahlG vom 25. September 1987 (GVBl. S. 2370) in der bis zum 29. April 2025 geltenden "
    "Fassung, mit der LWO in der Fassung vom 9. März 2006 (GVBl. S. 224)"
)
VERSION_2025 = (
    "LWahlG vom 25. September 1987 (GVBl. S. 2370), zuletzt geändert durch Artikel 1 des "
    "Gesetzes vom 17. April 2025 (GVBl. S. 210)"
)
SOURCE_2006 = (
    "https://www.berlin.de/wahlen/wahlen/berliner-wahlen-2023/allgemeine-informationen/"
    "rechtsgrundlagen_2023_final.pdf"
)
SOURCE_2025 = "https://gesetze.berlin.de/perma?d=jlr-NNLBE000049D9"

FRAME = Phase("frame", (SetChamberSize(seats=130, provision="Sec. 7 (2)"),))

COUNT_FIRST = SumVotes(section="erststimme", level="wahlkreis", by="option", provision="Sec. 16")
COUNT_SECOND = SumVotes(
    section="zweitstimme", level="bezirk", by="party", provision="Sec. 17 (1) S. 1"
)
ELECT = ElectOnePerUnit(section="erststimme", level="wahlkreis", provision="Sec. 16")


def _get_division(*, keeps_held: bool, provision: str) -> tuple[Step, ...]:
    """Sec. 17 (1) S. 2 to (4): the seats of one chamber size, down to each list."""
    return (
        SetSeatsToApportion(section="zweitstimme", level="bezirk", provision="Sec. 17 (1) S. 2"),
        ApportionSeats(
            method=calc.compute_largest_remainder,
            section="zweitstimme",
            level="bezirk",
            provision="Sec. 17 (2)",
        ),
        ApportionToLists(
            method=calc.compute_largest_remainder,
            section="zweitstimme",
            level="bezirk",
            keeps_held=keeps_held,
            provision=provision,
        ),
        DeductUnitSeatsPerList(level="bezirk", provision="Sec. 17 (4), 19 (1)"),
    )


# The first division, and the one of the raised chamber, in which no list loses a seat.
ALLOCATE = Phase(
    "allocate",
    (
        *_get_division(keeps_held=False, provision="Sec. 17 (3)"),
        RaiseInProportion(
            block=_get_division(keeps_held=True, provision="Sec. 17 (3), 19 (1)"),
            section="zweitstimme",
            level="bezirk",
            provision="Sec. 19 (2)",
        ),
    ),
)

# No provision of its own: it assembles what Sec. 16 to 19 have decided.
FORM = Phase("form", (FormChamber(provision="Sec. 16 to 19"),))

LWAHLG_2006 = Law(
    id="de.be.lwahlg.2006",
    title=(
        "Gesetz über die Wahlen zum Abgeordnetenhaus und zu den "
        "Bezirksverordnetenversammlungen (Landeswahlgesetz)"
    ),
    body="de.be.abgeordnetenhaus",
    matter=ELECTION,
    version=VERSION_2006,
    source=SOURCE_2006,
    in_force_from=date(2006, 3, 9),
    in_force_until=date(2025, 4, 29),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        FRAME,
        Phase(
            "count",
            (
                COUNT_FIRST,
                COUNT_SECOND,
                SumCastVotes(section="zweitstimme", provision="Sec. 18"),
            ),
        ),
        Phase(
            "qualify",
            (
                ELECT,
                ApplyThreshold(
                    share=Fraction(5, 100),
                    section="zweitstimme",
                    level="bezirk",
                    counts_invalid=True,
                    number_unit_seats=1,
                    provision="Sec. 18",
                ),
            ),
        ),
        ALLOCATE,
        FORM,
    ),
)
"""The Landeswahlgesetz as it governed the elections from 2006 to 2023."""

LWAHLG_2025 = Law(
    id="de.be.lwahlg.2025",
    title=LWAHLG_2006.title,
    body="de.be.abgeordnetenhaus",
    matter=ELECTION,
    version=VERSION_2025,
    source=SOURCE_2025,
    in_force_from=date(2025, 4, 30),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        FRAME,
        Phase("count", (COUNT_FIRST, COUNT_SECOND)),
        Phase(
            "qualify",
            (
                ELECT,
                ApplyThreshold(
                    share=Fraction(5, 100),
                    section="zweitstimme",
                    level="bezirk",
                    number_unit_seats=1,
                    provision="Sec. 18",
                ),
            ),
        ),
        ALLOCATE,
        FORM,
    ),
)
"""The Landeswahlgesetz since 30 April 2025, applied for the first time in 2026."""
