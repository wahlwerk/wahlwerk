"""Landeswahlgesetz (LWahlG) of Berlin: the Abgeordnetenhaus von Berlin.

The pages of this law, provision by provision, are ``docs/laws/de/be/lwahlg.1990.md``,
``lwahlg.1995.md``, ``lwahlg.1999.md``, ``lwahlg.2006.md`` and ``lwahlg.2025.md``.

The steps stand in the same order and form as in ``st/lwg.py`` and ``mv/lkwg.py``, so that
the three can be read side by side. What only Berlin has: a party stands with one
Landesliste or with a Bezirksliste in each Bezirk, one Wahlkreis seat does in place of 5 %,
and the chamber is raised once, to a size worked out from the Zweitstimmen, where the other
two raise it round by round.

Where the five versions differ:

- The size: 200 seats in 1990, 150 in 1995, 130 since 1999.
- The threshold: in 1990 the 5 % counted in the western or in the eastern Bezirke, since 1995
  in Berlin as a whole. Until 29 April 2025 they were those of all Zweitstimmen cast, invalid
  ones included, and since then those of the valid ones.
- The lists of a party in the raised chamber: in 1990 divided again with the Wahlkreis seats
  as the least number, in 1995 to 2001 the seats gained go to the lists by the votes left
  after the Wahlkreis seats, and since 2006 divided again so that no list loses a seat.

How the chamber is raised stood in Sec. 73 of the Landeswahlordnung (LWO) until 2025. The new
LWO has no such rule, and the Landeswahlleitung went on using the old one in 2026.

The texts of 1990 to 2001 were read in part only. What was read, and what was taken from the
final reports and from VerfGH 175/01, stands on the page of each version.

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
    ApplyThresholdPerPart,
    ApportionSeats,
    ApportionToLists,
    DeductUnitSeatsPerList,
    ElectOnePerUnit,
    FormChamber,
    RaiseInProportion,
    RaiseListsByVotesLeft,
    RaiseListsFromUnitSeats,
    SetChamberSize,
    SetSeatsToApportion,
    SumCastVotes,
    SumCastVotesPerUnit,
    SumVotes,
)

__all__ = ["LWAHLG_1990", "LWAHLG_1995", "LWAHLG_1999", "LWAHLG_2006", "LWAHLG_2025"]

VERSION_1990 = (
    "LWahlG vom 25. September 1987 (GVBl. S. 2370), geändert durch die Gesetze vom "
    "3. September 1990 (GVBl. S. 1881) und vom 6. Oktober 1990 (GVBl. S. 2140), mit der LWO in "
    "der Fassung vom 25. September 1990 (GVBl. S. 2079)"
)
VERSION_1995 = (
    "LWahlG vom 25. September 1987 (GVBl. S. 2370) in der bei der Wahl vom 22. Oktober 1995 "
    "geltenden Fassung, mit der LWO in der Fassung vom 25. September 1990 (GVBl. S. 2079)"
)
VERSION_1999 = (
    "LWahlG vom 25. September 1987 (GVBl. S. 2370) in der bei den Wahlen von 1999 und 2001 "
    "geltenden Fassung, mit der LWO, geändert durch die Sechste Verordnung vom "
    "1. Februar 1999 (GVBl. S. 64)"
)

VERSION_2006 = (
    "LWahlG vom 25. September 1987 (GVBl. S. 2370) in der bis zum 29. April 2025 geltenden "
    "Fassung, mit der LWO in der Fassung vom 9. März 2006 (GVBl. S. 224)"
)
VERSION_2025 = (
    "LWahlG vom 25. September 1987 (GVBl. S. 2370), zuletzt geändert durch Artikel 1 des "
    "Gesetzes vom 17. April 2025 (GVBl. S. 210)"
)
SOURCE_1990 = "https://pardok.parlament-berlin.de/starweb/adis/citat/VT/11/DruckSachen/d11-1226.pdf"
SOURCE_1999 = "https://www.wahlrecht.de/wahlpruefung/20030321.htm"
SOURCE_2006 = (
    "https://www.berlin.de/wahlen/wahlen/berliner-wahlen-2023/allgemeine-informationen/"
    "rechtsgrundlagen_2023_final.pdf"
)
SOURCE_2025 = "https://gesetze.berlin.de/perma?d=jlr-NNLBE000049D9"

# Each phase of each version has a name, so that a protocol below is five names and two versions
# differ where the names do.

# The least number of members.
FRAME_200 = Phase("frame", (SetChamberSize(seats=200, provision="Art. 25 (2) VvB"),))
FRAME_150 = Phase("frame", (SetChamberSize(seats=150, provision="Art. 25 (2) VvB"),))
FRAME_130 = Phase("frame", (SetChamberSize(seats=130, provision="Sec. 7 (2)"),))

COUNT_FIRST = SumVotes(section="erststimme", level="wahlkreis", by="option", provision="Sec. 16")
COUNT_SECOND = SumVotes(
    section="zweitstimme", level="bezirk", by="party", provision="Sec. 17 (1) S. 1"
)
ELECT = ElectOnePerUnit(section="erststimme", level="wahlkreis", provision="Sec. 16")

# The votes, and what the 5 % are taken of: those cast in each half of the city, those cast in
# Berlin, or the valid ones, which are counted already.
COUNT_CAST_PER_HALF = Phase(
    "count",
    (
        COUNT_FIRST,
        COUNT_SECOND,
        SumVotes(
            section="zweitstimme",
            level="stadthaelfte",
            by="party",
            hierarchy="stadthaelfte",
            provision="Sec. 32a (3)",
        ),
        SumCastVotesPerUnit(
            section="zweitstimme",
            level="stadthaelfte",
            hierarchy="stadthaelfte",
            provision="Sec. 32a (3)",
        ),
    ),
)
COUNT_CAST = Phase(
    "count",
    (COUNT_FIRST, COUNT_SECOND, SumCastVotes(section="zweitstimme", provision="Sec. 18")),
)
COUNT_VALID = Phase("count", (COUNT_FIRST, COUNT_SECOND))

# 5 % of them, or one Wahlkreis.
QUALIFY_PER_HALF = Phase(
    "qualify",
    (
        ELECT,
        ApplyThresholdPerPart(
            share=Fraction(5, 100),
            section="zweitstimme",
            level="bezirk",
            part="stadthaelfte",
            number_unit_seats=1,
            provision="Sec. 32a (3)",
        ),
    ),
)
QUALIFY_BY_CAST = Phase(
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
)
QUALIFY_BY_VALID = Phase(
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
)


def _get_division(to_lists: Step) -> tuple[Step, ...]:
    """Sec. 17 (1) S. 2 to (4): the seats of one chamber size, down to each list."""
    return (
        SetSeatsToApportion(section="zweitstimme", level="bezirk", provision="Sec. 17 (1) S. 2"),
        ApportionSeats(
            method=calc.compute_largest_remainder,
            section="zweitstimme",
            level="bezirk",
            provision="Sec. 17 (2)",
        ),
        to_lists,
        DeductUnitSeatsPerList(level="bezirk", provision="Sec. 17 (4), 19 (1)"),
    )


def _get_allocation(raised_to_lists: Step) -> Phase:
    """The first division, and the one of the raised chamber with its own way to the lists."""
    first_to_lists = ApportionToLists(
        method=calc.compute_largest_remainder,
        section="zweitstimme",
        level="bezirk",
        keeps_held=False,
        provision="Sec. 17 (3)",
    )
    return Phase(
        "allocate",
        (
            *_get_division(first_to_lists),
            RaiseInProportion(
                block=_get_division(raised_to_lists),
                section="zweitstimme",
                level="bezirk",
                provision="Sec. 19 (2)",
            ),
        ),
    )


# In the raised chamber the seats of a party are divided among its lists again, with their
# Wahlkreis seats as the least number.
ALLOCATE_FROM_UNIT_SEATS = _get_allocation(
    RaiseListsFromUnitSeats(section="zweitstimme", level="bezirk", provision="Sec. 73 LWO")
)
# Or only the seats it gains go to its lists, by the votes left after the Wahlkreis seats.
ALLOCATE_BY_VOTES_LEFT = _get_allocation(
    RaiseListsByVotesLeft(section="zweitstimme", level="bezirk", provision="Sec. 73 (6) LWO")
)
# Or they are divided again so that no list loses a seat.
ALLOCATE_KEEPING_SEATS = _get_allocation(
    ApportionToLists(
        method=calc.compute_largest_remainder,
        section="zweitstimme",
        level="bezirk",
        keeps_held=True,
        provision="Sec. 17 (3), 19 (1)",
    )
)

# No provision of its own: it assembles what Sec. 16 to 19 have decided.
FORM = Phase("form", (FormChamber(provision="Sec. 16 to 19"),))

TITLE = (
    "Gesetz über die Wahlen zum Abgeordnetenhaus und zu den "
    "Bezirksverordnetenversammlungen (Landeswahlgesetz)"
)

LWAHLG_1990 = Law(
    id="de.be.lwahlg.1990",
    title=TITLE,
    body="de.be.abgeordnetenhaus",
    matter=ELECTION,
    version=VERSION_1990,
    source=SOURCE_1990,
    in_force_from=date(1990, 10, 9),
    in_force_until=date(1995, 7, 2),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(FRAME_200, COUNT_CAST_PER_HALF, QUALIFY_PER_HALF, ALLOCATE_FROM_UNIT_SEATS, FORM),
)
"""The Landeswahlgesetz as it governed the first election in all of Berlin, in 1990."""

LWAHLG_1995 = Law(
    id="de.be.lwahlg.1995",
    title=TITLE,
    body="de.be.abgeordnetenhaus",
    matter=ELECTION,
    version=VERSION_1995,
    source=SOURCE_1999,
    in_force_from=date(1995, 7, 3),
    in_force_until=date(1999, 1, 31),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(FRAME_150, COUNT_CAST, QUALIFY_BY_CAST, ALLOCATE_BY_VOTES_LEFT, FORM),
)
"""The Landeswahlgesetz as it governed the election of 1995."""

LWAHLG_1999 = Law(
    id="de.be.lwahlg.1999",
    title=TITLE,
    body="de.be.abgeordnetenhaus",
    matter=ELECTION,
    version=VERSION_1999,
    source=SOURCE_1999,
    in_force_from=date(1999, 2, 1),
    in_force_until=date(2006, 3, 8),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(FRAME_130, COUNT_CAST, QUALIFY_BY_CAST, ALLOCATE_BY_VOTES_LEFT, FORM),
)
"""The Landeswahlgesetz as it governed the elections of 1999 and 2001."""

LWAHLG_2006 = Law(
    id="de.be.lwahlg.2006",
    title=TITLE,
    body="de.be.abgeordnetenhaus",
    matter=ELECTION,
    version=VERSION_2006,
    source=SOURCE_2006,
    in_force_from=date(2006, 3, 9),
    in_force_until=date(2025, 4, 29),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(FRAME_130, COUNT_CAST, QUALIFY_BY_CAST, ALLOCATE_KEEPING_SEATS, FORM),
)
"""The Landeswahlgesetz as it governed the elections from 2006 to 2023."""

LWAHLG_2025 = Law(
    id="de.be.lwahlg.2025",
    title=TITLE,
    body="de.be.abgeordnetenhaus",
    matter=ELECTION,
    version=VERSION_2025,
    source=SOURCE_2025,
    in_force_from=date(2025, 4, 30),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(FRAME_130, COUNT_VALID, QUALIFY_BY_VALID, ALLOCATE_KEEPING_SEATS, FORM),
)
"""The Landeswahlgesetz since 30 April 2025, applied for the first time in 2026."""
