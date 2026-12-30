"""The Wahlgesetze of 1949 and 1953: the first two elections to the Bundestag.

The pages of these laws, provision by provision, are ``docs/laws/de/bund/wahlg.1949.md`` and
``wahlg.1953.md``.

Each law held for one election. Both name the members every Land elects and divide the seats
in each Land by itself. In 1949 a voter had one vote, which counted for the candidate of the
Wahlkreis and for the party in the Land, and a party took part in a Land with 5 % of the
valid votes of that Land or with one Wahlkreis seat there. The Länder are those of 1949:
three of them became Baden-Württemberg in 1952, and the vote has a tree of its own for them.

The law of 1953 gave the voter two votes. What it has and the Bundeswahlgesetz of 1956 has
not: every Land elects a number of members that the law sets, and the Zweitstimmen are
divided in each Land by itself. A party takes part everywhere with 5 % of the valid
Zweitstimmen of the whole country or with one Wahlkreis seat.

Not modelled: Sec. 9 (1) S. 2 (the Zweitstimmen of voters whose Erststimme elected a
candidate of no party are not counted), which the tally cannot express, and Sec. 9 (2) S. 4
(a list with fewer names than seats), which needs the nominations. The 22 members of Berlin
(Sec. 6 (3), Sec. 55) were sent by the Abgeordnetenhaus and are no part of the election.
"""

from __future__ import annotations

from datetime import date
from fractions import Fraction

from wahlwerk import calc
from wahlwerk.engine import Phase
from wahlwerk.law import Law
from wahlwerk.rules import (
    ELECTION,
    ELECTION_INPUTS,
    LISTS,
    ApplyThreshold,
    ApplyThresholdPerUnit,
    ApportionSeatsPerUnit,
    DeductUnitSeatsPerList,
    ElectOnePerUnit,
    FormChamber,
    SetChamberSizePerUnit,
    SumVotes,
)

__all__ = ["MINORITIES", "WAHLG_1949", "WAHLG_1953"]

VERSION_1949 = (
    "Wahlgesetz zum ersten Bundestag und zur ersten Bundesversammlung der Bundesrepublik "
    "Deutschland vom 15. Juni 1949 (BGBl. S. 21), geändert durch das Gesetz vom "
    "5. August 1949 (BGBl. S. 25)"
)
SOURCE_1949 = "https://media.offenegesetze.de/bgbl1/1949/bgbl1_1949_2.pdf"
# The tree of the vote of 1949 that has the Länder of that day.
LAENDER_1949 = "laender_1949"

# Sec. 8 (1): the members each Land elects, 400 in all.
SEATS_PER_LAND_1949 = (
    ("de.bd", 11),  # Baden
    ("de.by", 78),
    ("de.hb", 4),
    ("de.hh", 13),
    ("de.he", 36),
    ("de.ni", 58),
    ("de.nw", 109),
    ("de.rp", 25),
    ("de.sh", 23),
    ("de.wb", 33),  # Württemberg-Baden
    ("de.wh", 10),  # Württemberg-Hohenzollern
)

VERSION_1953 = (
    "Wahlgesetz zum zweiten Bundestag und zur Bundesversammlung vom 8. Juli 1953 (BGBl. I S. 470)"
)
SOURCE_1953 = "https://media.offenegesetze.de/bgbl1/1953/bgbl1_1953_32.pdf"

# Sec. 6 (2): the members each Land elects, 484 in all.
SEATS_PER_LAND_1953 = (
    ("de.bw", 67),
    ("de.by", 91),
    ("de.hb", 6),
    ("de.hh", 17),
    ("de.he", 44),
    ("de.ni", 66),
    ("de.nw", 138),
    ("de.rp", 31),
    ("de.sh", 24),
)

# Sec. 9 (5): the lists of national minorities. The Südschleswigscher Wählerverband is the
# one party that has stood as such.
MINORITIES = ("ssw",)

WAHLG_1949 = Law(
    id="de.bund.wahlg.1949",
    title=(
        "Wahlgesetz zum ersten Bundestag und zur ersten Bundesversammlung der "
        "Bundesrepublik Deutschland"
    ),
    body="de.bund.bundestag",
    matter=ELECTION,
    version=VERSION_1949,
    source=SOURCE_1949,
    in_force_from=date(1949, 8, 5),
    in_force_until=date(1953, 7, 10),
    inputs=ELECTION_INPUTS,
    protocol=(
        Phase(
            "frame",
            (SetChamberSizePerUnit(seats=SEATS_PER_LAND_1949, provision="Sec. 8 (1)"),),
        ),
        Phase(
            "count",
            (
                # the one vote counts twice: for the candidate, and for the party in the Land
                SumVotes(section="stimme", level="wahlkreis", by="option", provision="Sec. 9"),
                SumVotes(
                    section="stimme",
                    level="land",
                    by="party",
                    hierarchy=LAENDER_1949,
                    provision="Sec. 10 (1)",
                ),
            ),
        ),
        Phase(
            "qualify",
            (
                ElectOnePerUnit(section="stimme", level="wahlkreis", provision="Sec. 9"),
                # 5 % in the Land, or one Wahlkreis of the Land
                ApplyThresholdPerUnit(
                    share=Fraction(5, 100),
                    section="stimme",
                    level="land",
                    number_unit_seats=1,
                    hierarchy=LAENDER_1949,
                    provision="Sec. 10 (4), (5)",
                ),
            ),
        ),
        Phase(
            "allocate",
            (
                ApportionSeatsPerUnit(
                    method=calc.compute_d_hondt,
                    section="stimme",
                    level="land",
                    hierarchy=LAENDER_1949,
                    provision="Sec. 10 (1)",
                ),
                DeductUnitSeatsPerList(
                    level="land", hierarchy=LAENDER_1949, provision="Sec. 10 (2), (3)"
                ),
            ),
        ),
        # No provision of its own: it assembles what Sec. 9 and 10 have decided.
        Phase("form", (FormChamber(provision="Sec. 9, 10"),)),
    ),
)
"""The Wahlgesetz of 1949 as changed on 5 August 1949: the election of 14 August 1949."""

WAHLG_1953 = Law(
    id="de.bund.wahlg.1953",
    title="Wahlgesetz zum zweiten Bundestag und zur Bundesversammlung",
    body="de.bund.bundestag",
    matter=ELECTION,
    version=VERSION_1953,
    source=SOURCE_1953,
    in_force_from=date(1953, 7, 11),
    in_force_until=date(1956, 5, 22),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        Phase(
            "frame",
            (SetChamberSizePerUnit(seats=SEATS_PER_LAND_1953, provision="Sec. 6 (1), (2)"),),
        ),
        Phase(
            "count",
            (
                SumVotes(section="erststimme", level="wahlkreis", by="option", provision="Sec. 8"),
                SumVotes(
                    section="zweitstimme", level="land", by="party", provision="Sec. 9 (1) S. 1"
                ),
            ),
        ),
        Phase(
            "qualify",
            (
                ElectOnePerUnit(section="erststimme", level="wahlkreis", provision="Sec. 8"),
                # 5 % in the whole country, or one Wahlkreis
                ApplyThreshold(
                    share=Fraction(5, 100),
                    section="zweitstimme",
                    level="land",
                    number_unit_seats=1,
                    exempt=MINORITIES,
                    provision="Sec. 9 (4), (5)",
                ),
            ),
        ),
        Phase(
            "allocate",
            (
                # each Land divides its own seats
                ApportionSeatsPerUnit(
                    method=calc.compute_d_hondt,
                    section="zweitstimme",
                    level="land",
                    provision="Sec. 9 (1) S. 3, 4",
                ),
                DeductUnitSeatsPerList(level="land", provision="Sec. 9 (2), (3)"),
            ),
        ),
        # No provision of its own: it assembles what Sec. 8 and 9 have decided.
        Phase("form", (FormChamber(provision="Sec. 8, 9"),)),
    ),
)
"""The Wahlgesetz of 1953, which governed the election of 6 September 1953."""
