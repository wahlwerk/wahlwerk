"""Verfassung des Landes Sachsen-Anhalt, Artikel 65: the election of the Ministerpräsident.

The page of this rule, provision by provision, is ``docs/laws/de.st.verf.2020.art65.md``.

Built are the first two ballots, each decided by the majority of the members of the
Landtag. Not built: the vote on ending the term early and the further ballot by the
majority of the votes cast (Art. 65 (2) S. 3 to 5).
"""

from __future__ import annotations

from fractions import Fraction

from wahlwerk.engine import Phase
from wahlwerk.law import Law
from wahlwerk.rules import CHAMBER, DIVISION, CountBallot, DecideByMajority, RepeatBallots

__all__ = ["VERF_2020_ART_65"]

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
    inputs=(CHAMBER, DIVISION),
    protocol=(
        Phase(
            "ballot",
            (
                RepeatBallots(
                    block=(
                        CountBallot(provision="Art. 65 (1)"),
                        DecideByMajority(
                            of="members", share=Fraction(1, 2), provision="Art. 65 (2) S. 1, 3"
                        ),
                    ),
                    number_ballots=2,
                    provision="Art. 65 (2) S. 1, 2",
                ),
            ),
        ),
    ),
)
"""Art. 65 as changed in 2020; the day it came into force is not on record."""
