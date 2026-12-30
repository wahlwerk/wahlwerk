"""Representation of the People Act 1983 (RPA 1983): the House of Commons.

The page of this law, provision by provision, is ``docs/laws/uk/union/rpa.2010.md``.

Every seat is the seat of a constituency, and the candidate with the most votes there wins
it. There is no threshold, no list and nothing to divide among parties, so the law has no
phase ``allocate``. How the votes are counted and who is elected stands in the Parliamentary
Elections Rules, Schedule 1 of the Act. That there is one member for each constituency stands
in the Parliamentary Constituencies Act 1986 (PCA 1986).

The three rules have had the same wording on the day of every general election since 2010.
The constituencies changed once in that time, for the election of 2024, and their number
stayed 650.

Not modelled: rule 50 (2) on a constituency with one candidate, where nobody votes, and the
vote that rule 49 adds to the count of the candidate the lot falls on.
"""

from __future__ import annotations

from datetime import date

from wahlwerk.engine import Phase
from wahlwerk.law import Law
from wahlwerk.rules import (
    ELECTION,
    ELECTION_INPUTS,
    ElectOnePerUnit,
    FormChamber,
    SetChamberSizeByUnits,
    SumVotes,
)

__all__ = ["RPA_2010"]

VERSION_2010 = (
    "Representation of the People Act 1983 (c. 2), Schedule 1, with section 1 of the "
    "Parliamentary Constituencies Act 1986 (c. 56), as in force on the days of the general "
    "elections from 6 May 2010 to 4 July 2024"
)
SOURCE_2010 = "https://www.legislation.gov.uk/ukpga/1983/2/schedule/1"

# One member for each constituency. The Act names no number: the constituencies are
# described in Orders in Council, and the votes say which there are.
FRAME = Phase(
    "frame", (SetChamberSizeByUnits(level="constituency", provision="s. 1 (1) PCA 1986"),)
)

COUNT = Phase(
    "count",
    (SumVotes(section="vote", level="constituency", by="option", provision="Sch. 1 r. 18"),),
)

# The most votes win the seat, and a lot decides between candidates with the same number.
QUALIFY = Phase(
    "qualify",
    (ElectOnePerUnit(section="vote", level="constituency", provision="Sch. 1 r. 18, 49, 50 (1)"),),
)

# No provision of its own: the members returned are the House.
FORM = Phase("form", (FormChamber(has_list_seats=False, provision="s. 1 (1) PCA 1986"),))

RPA_2010 = Law(
    id="uk.union.rpa.2010",
    title="Representation of the People Act 1983",
    body="uk.union.commons",
    matter=ELECTION,
    version=VERSION_2010,
    source=SOURCE_2010,
    in_force_from=date(2010, 4, 13),
    inputs=ELECTION_INPUTS,
    protocol=(FRAME, COUNT, QUALIFY, FORM),
)
"""The rules a general election has been held under since the constituencies of 2010."""
