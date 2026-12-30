"""Bundeswahlgesetz (BWahlG): the Deutscher Bundestag since 1957.

The pages of this law, provision by provision, are ``docs/laws/de/bund/bwahlg.1956.md``,
``bwahlg.1964.md``, ``bwahlg.1985.md``, ``bwahlg.1990.md``, ``bwahlg.1993.md``,
``bwahlg.1998.md``, ``bwahlg.2008.md``, ``bwahlg.2013.md``, ``bwahlg.2020.md`` and
``bwahlg.2024.md``.

From 1956 to 2008 the law has one shape: the seats are divided among the parties in the
whole country, the Landeslisten of a party count as one list (Sec. 7), each list then gets
its part, and the Wahlkreis seats of the Land are taken off it. A list with more Wahlkreis
seats than its part keeps them, and the Bundestag grows by them. Where the versions differ:

- The size without the members of Berlin: 494 seats from 1957, 496 from 1964, and with
  Berlin 656 from 1990 and 598 from 1998.
- The method: d'Hondt until 1985, then the largest remainders, and since 2008 a divisor
  with standard rounding.
- The threshold: 5 % of the valid Zweitstimmen of the whole country or three Wahlkreis
  seats. In 1990 the 5 % counted in the western or in the eastern part of the country.

The law of 2013 ended the seats beyond the size without a balance. The 598 seats go to the
Länder by their German population first, and each Land divides its own among the lists.
What a party gets there, or its Wahlkreis seats where these are more, it has a claim to;
the Bundestag is then raised until the division by the Zweitstimmen of the whole country
gives every party that much. The law of 2020 made the claim smaller (a list is sure of the
mean of its Wahlkreis seats and its seats by votes, rounded up) and lets three seats
stand without a balance.

The law of 2023 turned this round: the seats of a list go first to the winners of its
Wahlkreise, in the order of their share of the Erststimmen, and a winner whom the list
cannot cover gets no seat. The Bundestag has 630 seats and does not grow. The object of
2024 is that law with the reading the Bundesverfassungsgericht gave the threshold on
30 July 2024.

No object stands for the version of 2011, which the Bundesverfassungsgericht struck down
before an election was held under it.

Not modelled in any version: the Zweitstimmen of voters whose Erststimme elected a
candidate without a Landesliste (Sec. 6 (1) S. 2, since 2023 Sec. 4 (2) S. 2 Nr. 1), which
the tally cannot express; the further seat for a party with more than half of the votes
and not more than half of the seats (Sec. 6 (3) from 1985, Sec. 6 (7) from 2013, since 2023
Sec. 4 (4)), which
has never applied; a list with fewer names than seats, which needs the nominations.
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
    ApplyThresholdPerPart,
    ApportionSeats,
    ApportionSeatsPerUnit,
    ApportionSeatsToUnits,
    ApportionToLists,
    CoverUnitSeatsPerList,
    DeductUnitSeatsPerList,
    ElectOnePerUnit,
    FormChamber,
    Method,
    RaiseUntilLeastSeats,
    SetChamberSize,
    SetLeastSeatsPerList,
    SetSeatsToApportion,
    SumVotes,
)
from wahlwerk.systems.de.bund.wahlg import MINORITIES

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
]

TITLE = "Bundeswahlgesetz"
BODY = "de.bund.bundestag"
GAZETTE = "https://media.offenegesetze.de/bgbl1"

VERSION_1956 = (
    "Bundeswahlgesetz vom 7. Mai 1956 (BGBl. I S. 383), geändert durch § 14 des Gesetzes "
    "über die Eingliederung des Saarlandes vom 23. Dezember 1956 (BGBl. I S. 1011)"
)
VERSION_1964 = (
    "Bundeswahlgesetz vom 7. Mai 1956 (BGBl. I S. 383), geändert durch das Gesetz vom "
    "14. Februar 1964 (BGBl. I S. 61); seit dem 3. Juli 1975 in der Fassung der "
    "Bekanntmachung vom 1. September 1975 (BGBl. I S. 2325)"
)
VERSION_1985 = (
    "Bundeswahlgesetz in der Fassung der Bekanntmachung vom 1. September 1975 "
    "(BGBl. I S. 2325), geändert durch das Siebte Gesetz zur Änderung des "
    "Bundeswahlgesetzes vom 8. März 1985 (BGBl. I S. 521)"
)
VERSION_1990 = (
    "Bundeswahlgesetz in der für die Wahl zum 12. Deutschen Bundestag geltenden Fassung "
    "der Bekanntmachung vom 21. September 1990 (BGBl. I S. 2059), geändert durch das "
    "Zehnte Gesetz zur Änderung des Bundeswahlgesetzes vom 8. Oktober 1990 "
    "(BGBl. I S. 2141)"
)
VERSION_1993 = (
    "Bundeswahlgesetz in der Fassung der Bekanntmachung vom 23. Juli 1993 (BGBl. I S. 1288, 1594)"
)
VERSION_1998 = (
    "Bundeswahlgesetz in der Fassung der Bekanntmachung vom 23. Juli 1993 "
    "(BGBl. I S. 1288, 1594), geändert durch Artikel 1 Nr. 1 des Dreizehnten Gesetzes zur "
    "Änderung des Bundeswahlgesetzes vom 15. November 1996 (BGBl. I S. 1712), in Kraft "
    "seit dem 26. Oktober 1998 (BGBl. I S. 3431)"
)
VERSION_2008 = (
    "Bundeswahlgesetz in der Fassung der Bekanntmachung vom 23. Juli 1993 "
    "(BGBl. I S. 1288, 1594), geändert durch Artikel 1 des Gesetzes zur Änderung des Wahl- "
    "und Abgeordnetenrechts vom 17. März 2008 (BGBl. I S. 394)"
)
VERSION_2013 = (
    "Bundeswahlgesetz in der Fassung der Bekanntmachung vom 23. Juli 1993 "
    "(BGBl. I S. 1288, 1594), geändert durch das Zweiundzwanzigste Gesetz zur Änderung des "
    "Bundeswahlgesetzes vom 3. Mai 2013 (BGBl. I S. 1082)"
)
VERSION_2020 = (
    "Bundeswahlgesetz in der Fassung der Bekanntmachung vom 23. Juli 1993 "
    "(BGBl. I S. 1288, 1594), geändert durch das Fünfundzwanzigste Gesetz zur Änderung des "
    "Bundeswahlgesetzes vom 14. November 2020 (BGBl. I S. 2395)"
)
VERSION_2024 = (
    "Bundeswahlgesetz in der Fassung der Bekanntmachung vom 23. Juli 1993 "
    "(BGBl. I S. 1288, 1594), zuletzt geändert durch Artikel 1 des Gesetzes vom "
    "7. März 2024 (BGBl. 2024 I Nr. 91); § 4 Absatz 2 Satz 2 Nummer 2 mit der Maßgabe des "
    "Urteils des Bundesverfassungsgerichts vom 30. Juli 2024 (2 BvF 1/23 u. a.)"
)

COUNT_FIRST = SumVotes(section="erststimme", level="wahlkreis", by="option", provision="Sec. 5")
COUNT_SECOND = SumVotes(
    section="zweitstimme", level="land", by="party", provision="Sec. 6 (1) S. 1"
)
ELECT = ElectOnePerUnit(section="erststimme", level="wahlkreis", provision="Sec. 5")


def _qualify(provision: str) -> Phase:
    """Give the phase that finds the winners and asks 5 % or three Wahlkreis seats.

    Parameters
    ----------
    provision : str
        Where the version has the threshold.

    Returns
    -------
    Phase
        The phase ``qualify``.
    """
    return Phase(
        "qualify",
        (
            ELECT,
            ApplyThreshold(
                share=Fraction(5, 100),
                section="zweitstimme",
                level="land",
                number_unit_seats=3,
                exempt=MINORITIES,
                provision=provision,
            ),
        ),
    )


def _allocate(method: Method, apportion: str, deduct: str) -> Phase:
    """Give the phase that divides the seats as the law did from 1956 to 2008.

    Parameters
    ----------
    method : callable
        The formula of the division, among the parties and among the lists of one.
    apportion : str
        Where the version has the division among the parties.
    deduct : str
        Where the version takes the Wahlkreis seats off a list and lets it keep the rest.

    Returns
    -------
    Phase
        The phase ``allocate``.
    """
    return Phase(
        "allocate",
        (
            # winners without a list in the division stand outside it
            SetSeatsToApportion(section="zweitstimme", level="land", provision="Sec. 6 (1) S. 3"),
            # the lists of a party count as one list
            ApportionSeats(
                method=method,
                section="zweitstimme",
                level="land",
                provision=f"{apportion}; Sec. 7 (2)",
            ),
            # and share what it gets by the same formula
            ApportionToLists(
                method=method,
                section="zweitstimme",
                level="land",
                keeps_held=False,
                provision="Sec. 7 (3) S. 1",
            ),
            DeductUnitSeatsPerList(level="land", provision=f"{deduct}; Sec. 7 (3) S. 2"),
        ),
    )


COUNT = Phase("count", (COUNT_FIRST, COUNT_SECOND))
# No provision of its own: it assembles what Sec. 5 to 7 have decided.
FORM = Phase("form", (FormChamber(provision="Sec. 5 to 7"),))

BWAHLG_1956 = Law(
    id="de.bund.bwahlg.1956",
    title=TITLE,
    body=BODY,
    matter=ELECTION,
    version=VERSION_1956,
    source=f"{GAZETTE}/1956/bgbl1_1956_21.pdf",
    in_force_from=date(1957, 1, 1),
    in_force_until=date(1964, 2, 21),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        Phase("frame", (SetChamberSize(seats=494, provision="Sec. 1 (1), Sec. 54 Nr. 1"),)),
        COUNT,
        _qualify("Sec. 6 (4)"),
        _allocate(calc.compute_d_hondt, "Sec. 6 (1) S. 4", "Sec. 6 (2), (3)"),
        FORM,
    ),
)
"""The BWahlG with the Saarland: 494 seats, d'Hondt. The elections of 1957 and 1961."""

BWAHLG_1964 = Law(
    id="de.bund.bwahlg.1964",
    title=TITLE,
    body=BODY,
    matter=ELECTION,
    version=VERSION_1964,
    source=f"{GAZETTE}/1964/bgbl1_1964_7.pdf",
    in_force_from=date(1964, 2, 22),
    in_force_until=date(1985, 3, 15),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        Phase("frame", (SetChamberSize(seats=496, provision="Sec. 1 (1), Sec. 54 Nr. 1"),)),
        COUNT,
        _qualify("Sec. 6 (4)"),
        _allocate(calc.compute_d_hondt, "Sec. 6 (1) S. 4", "Sec. 6 (2), (3)"),
        FORM,
    ),
)
"""The BWahlG with 496 seats, d'Hondt. The six elections from 1965 to 1983."""

BWAHLG_1985 = Law(
    id="de.bund.bwahlg.1985",
    title=TITLE,
    body=BODY,
    matter=ELECTION,
    version=VERSION_1985,
    source=f"{GAZETTE}/1985/bgbl1_1985_15.pdf",
    in_force_from=date(1985, 3, 16),
    in_force_until=date(1990, 9, 1),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        Phase("frame", (SetChamberSize(seats=496, provision="Sec. 1 (1), Sec. 53 Nr. 1"),)),
        COUNT,
        _qualify("Sec. 6 (6)"),
        _allocate(calc.compute_largest_remainder, "Sec. 6 (2)", "Sec. 6 (4), (5)"),
        FORM,
    ),
)
"""The BWahlG with the largest remainders, 496 seats. The election of 1987."""

BWAHLG_1990 = Law(
    id="de.bund.bwahlg.1990",
    title=TITLE,
    body=BODY,
    matter=ELECTION,
    version=VERSION_1990,
    source=f"{GAZETTE}/1990/bgbl1_1990_56.pdf",
    in_force_from=date(1990, 10, 11),
    in_force_until=date(1993, 7, 27),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        Phase("frame", (SetChamberSize(seats=656, provision="Sec. 1 (1)"),)),
        Phase(
            "count",
            (
                COUNT_FIRST,
                COUNT_SECOND,
                # the Zweitstimmen of the western and of the eastern part
                SumVotes(
                    section="zweitstimme",
                    level="wahlgebiet",
                    by="party",
                    hierarchy="wahlgebiet",
                    provision="Sec. 53 (1)",
                ),
            ),
        ),
        Phase(
            "qualify",
            (
                ELECT,
                # 5 % of the valid votes of one of the two parts, or three Wahlkreise
                ApplyThresholdPerPart(
                    share=Fraction(5, 100),
                    section="zweitstimme",
                    level="land",
                    part="wahlgebiet",
                    number_unit_seats=3,
                    counts_invalid=False,
                    provision="Sec. 6 (6), Sec. 53 (1)",
                ),
            ),
        ),
        _allocate(calc.compute_largest_remainder, "Sec. 6 (2)", "Sec. 6 (4), (5)"),
        FORM,
    ),
)
"""The BWahlG for the election of 2 December 1990: 656 seats, the threshold in two parts."""

BWAHLG_1993 = Law(
    id="de.bund.bwahlg.1993",
    title=TITLE,
    body=BODY,
    matter=ELECTION,
    version=VERSION_1993,
    source=f"{GAZETTE}/1993/bgbl1_1993_39.pdf",
    in_force_from=date(1993, 7, 28),
    in_force_until=date(1998, 10, 25),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        Phase("frame", (SetChamberSize(seats=656, provision="Sec. 1 (1)"),)),
        COUNT,
        _qualify("Sec. 6 (6)"),
        _allocate(calc.compute_largest_remainder, "Sec. 6 (2)", "Sec. 6 (4), (5)"),
        FORM,
    ),
)
"""The BWahlG as published anew in 1993: 656 seats. The elections of 1994 and 1998."""

BWAHLG_1998 = Law(
    id="de.bund.bwahlg.1998",
    title=TITLE,
    body=BODY,
    matter=ELECTION,
    version=VERSION_1998,
    source=f"{GAZETTE}/1996/bgbl1_1996_58.pdf",
    in_force_from=date(1998, 10, 26),
    in_force_until=date(2008, 3, 20),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        Phase("frame", (SetChamberSize(seats=598, provision="Sec. 1 (1)"),)),
        COUNT,
        _qualify("Sec. 6 (6)"),
        _allocate(calc.compute_largest_remainder, "Sec. 6 (2)", "Sec. 6 (4), (5)"),
        FORM,
    ),
)
"""The BWahlG with 598 seats. The elections of 2002 and 2005."""

BWAHLG_2008 = Law(
    id="de.bund.bwahlg.2008",
    title=TITLE,
    body=BODY,
    matter=ELECTION,
    version=VERSION_2008,
    source=f"{GAZETTE}/2008/bgbl1_2008_10.pdf",
    in_force_from=date(2008, 3, 21),
    in_force_until=date(2011, 12, 2),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        Phase("frame", (SetChamberSize(seats=598, provision="Sec. 1 (1)"),)),
        COUNT,
        _qualify("Sec. 6 (6)"),
        _allocate(calc.compute_sainte_lague, "Sec. 6 (2) S. 2 to 7", "Sec. 6 (4), (5)"),
        FORM,
    ),
)
"""The BWahlG with a divisor and standard rounding, 598 seats. The election of 2009."""


def _allocate_in_two_rounds(least: SetLeastSeatsPerList, number_ignored: int) -> Phase:
    """Give the phase that divides the seats as the law did from 2013 to 2021.

    Parameters
    ----------
    least : SetLeastSeatsPerList
        The step that says what a list and a party are sure of after the first division.
    number_ignored : int
        The Wahlkreis seats beyond the seats by votes that the Bundestag is not raised for.

    Returns
    -------
    Phase
        The phase ``allocate``.
    """
    method = calc.compute_sainte_lague
    return Phase(
        "allocate",
        (
            # first division: the seats of the Bundestag to the Länder by their population
            ApportionSeatsToUnits(
                method=method, kind="population", level="land", provision="Sec. 6 (2) S. 1"
            ),
            # and in each Land its seats to the lists, by the Zweitstimmen there
            ApportionSeatsPerUnit(
                method=method,
                section="zweitstimme",
                level="land",
                provision="Sec. 6 (1) S. 3, (2)",
            ),
            least,
            # second division: more seats until every party has what it is sure of
            RaiseUntilLeastSeats(
                method=method,
                section="zweitstimme",
                level="land",
                number_ignored=number_ignored,
                provision="Sec. 6 (5), (6) S. 1",
            ),
            ApportionToLists(
                method=method,
                section="zweitstimme",
                level="land",
                keeps_held=True,
                allows_short=number_ignored > 0,
                provision="Sec. 6 (6) S. 2",
            ),
            DeductUnitSeatsPerList(level="land", provision="Sec. 6 (6) S. 3 to 5"),
        ),
    )


BWAHLG_2013 = Law(
    id="de.bund.bwahlg.2013",
    title=TITLE,
    body=BODY,
    matter=ELECTION,
    version=VERSION_2013,
    source=f"{GAZETTE}/2013/bgbl1_2013_22.pdf",
    in_force_from=date(2013, 5, 9),
    in_force_until=date(2020, 11, 18),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        Phase("frame", (SetChamberSize(seats=598, provision="Sec. 1 (1)"),)),
        COUNT,
        _qualify("Sec. 6 (3)"),
        _allocate_in_two_rounds(
            SetLeastSeatsPerList(level="land", provision="Sec. 6 (4), (5) S. 1"), 0
        ),
        FORM,
    ),
)
"""The BWahlG with seats per Land and a balance for every Überhang. 2013 and 2017."""

BWAHLG_2020 = Law(
    id="de.bund.bwahlg.2020",
    title=TITLE,
    body=BODY,
    matter=ELECTION,
    version=VERSION_2020,
    source=f"{GAZETTE}/2020/bgbl1_2020_52.pdf",
    in_force_from=date(2020, 11, 19),
    in_force_until=date(2023, 6, 13),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        Phase("frame", (SetChamberSize(seats=598, provision="Sec. 1 (1)"),)),
        COUNT,
        _qualify("Sec. 6 (3)"),
        _allocate_in_two_rounds(
            SetLeastSeatsPerList(level="land", takes_mean=True, provision="Sec. 6 (5) S. 2, 3"),
            3,
        ),
        FORM,
    ),
)
"""The BWahlG with a smaller balance and three seats without one. The election of 2021."""

BWAHLG_2024 = Law(
    id="de.bund.bwahlg.2024",
    title=TITLE,
    body=BODY,
    matter=ELECTION,
    version=VERSION_2024,
    source="https://www.recht.bund.de/bgbl/1/2023/147/VO.html",
    in_force_from=date(2024, 7, 30),
    inputs=(*ELECTION_INPUTS, LISTS),
    protocol=(
        Phase("frame", (SetChamberSize(seats=630, provision="Sec. 1 (1)"),)),
        Phase(
            "count",
            (
                SumVotes(
                    section="erststimme",
                    level="wahlkreis",
                    by="option",
                    provision="Sec. 6 (1) S. 1, (2)",
                ),
                SumVotes(
                    section="zweitstimme", level="land", by="party", provision="Sec. 4 (2) S. 1"
                ),
            ),
        ),
        Phase(
            "qualify",
            (
                # who has the most Erststimmen; whether that is a seat is decided below
                ElectOnePerUnit(
                    section="erststimme", level="wahlkreis", provision="Sec. 6 (1) S. 1, (2)"
                ),
                # 5 %, or the most Erststimmen in three Wahlkreise (the court's reading)
                ApplyThreshold(
                    share=Fraction(5, 100),
                    section="zweitstimme",
                    level="land",
                    number_unit_seats=3,
                    exempt=MINORITIES,
                    provision="Sec. 4 (2) S. 2 Nr. 2, S. 3",
                ),
            ),
        ),
        Phase(
            "allocate",
            (
                # only winners of no party stand outside the division
                SetSeatsToApportion(
                    section="zweitstimme",
                    level="land",
                    keeps_party_seats=False,
                    provision="Sec. 4 (1) S. 2",
                ),
                ApportionSeats(
                    method=calc.compute_sainte_lague,
                    section="zweitstimme",
                    level="land",
                    provision="Sec. 4 (2) S. 1, Sec. 5",
                ),
                ApportionToLists(
                    method=calc.compute_sainte_lague,
                    section="zweitstimme",
                    level="land",
                    keeps_held=False,
                    provision="Sec. 4 (3), Sec. 5",
                ),
                # the seats of a list go to its winners first, by their share of the votes
                CoverUnitSeatsPerList(
                    section="erststimme",
                    level_unit="wahlkreis",
                    level="land",
                    provision="Sec. 6 (1) S. 2 to 4, (4)",
                ),
            ),
        ),
        # No provision of its own: it assembles what Sec. 4 to 6 have decided.
        Phase("form", (FormChamber(provision="Sec. 4 to 6"),)),
    ),
)
"""The BWahlG since the law of 2023: 630 seats, no seat without cover. The election of 2025."""
