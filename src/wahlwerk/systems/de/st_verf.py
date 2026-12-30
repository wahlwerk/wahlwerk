"""Verfassung des Landes Sachsen-Anhalt, Artikel 65: the election of the Ministerpräsident.

The page of this rule, provision by provision, is ``docs/laws/de.st.verf.2020.art65.md``.

Two ballots are decided by the majority of the members of the Landtag. If neither gives
a result, the Landtag votes on ending the term early, and if it does not end it, a third
ballot is decided by the majority of the votes cast.
"""

from __future__ import annotations

from fractions import Fraction

from wahlwerk.engine import Phase
from wahlwerk.law import Law
from wahlwerk.rules import (
    CHAMBER,
    DIVISION,
    DIVISION_END_OF_TERM,
    CountBallot,
    DecideByMajority,
    DecideEndOfTerm,
    RepeatBallots,
)

__all__ = ["VERF_2020_ART_65"]

HALF = Fraction(1, 2)

VERF_2020_ART_65 = Law(
    id="de.st.verf.2020.art65",
    title="Verfassung des Landes Sachsen-Anhalt, Artikel 65: Bildung der Landesregierung",
    body="de.st.landtag",
    matter="election-of-head-of-government",
    version=(
        "Verfassung des Landes Sachsen-Anhalt vom 16. Juli 1992 (GVBl. LSA S. 600), zuletzt "
        "geändert durch Artikel 1 des Gesetzes vom 20. März 2020 (GVBl. LSA S. 64)"
    ),
    source=(
        "https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/"
        "Gesetze_8.WP/2022_07_Landesverfassung_LV.pdf"
    ),
    inputs=(CHAMBER, DIVISION, DIVISION_END_OF_TERM),
    protocol=(
        Phase(
            "ballot",
            (
                RepeatBallots(
                    block=(
                        CountBallot(provision="Art. 65 (1)"),
                        DecideByMajority(of="members", share=HALF, provision="Art. 65 (2) S. 1, 3"),
                    ),
                    number_ballots=2,
                    is_last_rule=False,
                    provision="Art. 65 (2) S. 1, 2",
                ),
                DecideEndOfTerm(after=2, share=HALF, provision="Art. 65 (2) S. 3, 4"),
                RepeatBallots(
                    block=(
                        CountBallot(provision="Art. 65 (1)"),
                        DecideByMajority(
                            of="votes_without_abstentions",
                            share=HALF,
                            provision="Art. 65 (2) S. 5; Art. 51 (1) S. 2, (1a)",
                        ),
                    ),
                    number_first=3,
                    number_ballots=1,
                    provision="Art. 65 (2) S. 4",
                ),
            ),
        ),
    ),
)
"""Art. 65 as changed in 2020; the day it came into force is not on record."""
