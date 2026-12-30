"""Verfassung des Landes Sachsen-Anhalt: how the Landtag decides.

The rules of it that are built are each a law object of its own, because each governs
another matter. Every one has its page in ``docs/laws/de/st/``:

- Art. 43, when the term of a Landtag ends.
- Art. 47, the Fraktionen: who may form one, and who may join.
- Art. 51, a motion: a quorum, and the majority of the votes cast.
- Art. 65, the election of the Ministerpräsident: two ballots by the majority of the
  members; then the Landtag votes on ending the term early, and if it does not end it, a
  third ballot is decided by the majority of the votes cast.
- Art. 78, a change of the Verfassung: two thirds of the members.
"""

from __future__ import annotations

from fractions import Fraction

from wahlwerk.engine import Phase
from wahlwerk.law import Law
from wahlwerk.rules import (
    CAUCUS_MATTER,
    CHAMBER,
    CHANGE_OF_CAUCUS,
    DIVISION,
    DIVISION_END_OF_TERM,
    NEXT_CHAMBER_MEETS,
    SIZE_CAUCUS,
    TERM_MATTER,
    CheckQuorum,
    CountBallot,
    DecideByMajority,
    DecideEndOfTerm,
    EndTerm,
    MoveToCaucus,
    RepeatBallots,
    get_counts_fact,
)

__all__ = [
    "VERF_2020_ART_43",
    "VERF_2020_ART_47",
    "VERF_2020_ART_51",
    "VERF_2020_ART_65",
    "VERF_2020_ART_78",
]

VERSION_2020 = (
    "Verfassung des Landes Sachsen-Anhalt vom 16. Juli 1992 (GVBl. LSA S. 600), zuletzt "
    "geändert durch Artikel 1 des Gesetzes vom 20. März 2020 (GVBl. LSA S. 64)"
)
SOURCE_2020 = (
    "https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/"
    "Gesetze_8.WP/2022_07_Landesverfassung_LV.pdf"
)

VERF_2020_ART_43 = Law(
    id="de.st.verf.2020.art43",
    title="Verfassung des Landes Sachsen-Anhalt, Artikel 43: Wahlperiode",
    body="de.st.landtag",
    matter=TERM_MATTER,
    version=VERSION_2020,
    source=SOURCE_2020,
    inputs=(CHAMBER, NEXT_CHAMBER_MEETS),
    protocol=(Phase("term", (EndTerm(provision="Art. 43 S. 2"),)),),
)
"""Art. 43: a Landtag is in office until the next one meets."""

VERF_2020_ART_47 = Law(
    id="de.st.verf.2020.art47",
    title="Verfassung des Landes Sachsen-Anhalt, Artikel 47: Fraktionen",
    body="de.st.landtag",
    matter=CAUCUS_MATTER,
    version=VERSION_2020,
    source=SOURCE_2020,
    inputs=(
        CHAMBER,
        CHANGE_OF_CAUCUS,
        get_counts_fact("zweitstimme", "land", "eligible party"),
        SIZE_CAUCUS,
    ),
    protocol=(
        Phase(
            "caucus",
            (
                MoveToCaucus(
                    section="zweitstimme",
                    level="land",
                    provision="Art. 47 (1) S. 1; Sec. 2 (1), (3) GO.LT; Sec. 35 (8a) LWG",
                ),
            ),
        ),
    ),
)
"""Art. 47 (1), with the rules of procedure and the size the LWG measures."""

# Art. 51 (2): more than half of the members, presumed until the lack is established.
QUORUM = CheckQuorum(share=Fraction(1, 2), is_presumed=True, provision="Art. 51 (2)")

VERF_2020_ART_51 = Law(
    id="de.st.verf.2020.art51",
    title="Verfassung des Landes Sachsen-Anhalt, Artikel 51: Abstimmungen",
    body="de.st.landtag",
    matter="motion",
    version=VERSION_2020,
    source=SOURCE_2020,
    inputs=(CHAMBER, DIVISION),
    protocol=(
        Phase(
            "ballot",
            (
                RepeatBallots(
                    block=(
                        CountBallot(provision="Art. 51 (1) S. 1"),
                        QUORUM,
                        DecideByMajority(
                            of="votes_without_abstentions",
                            share=Fraction(1, 2),
                            needs_quorum=True,
                            provision="Art. 51 (1) S. 1, 2",
                        ),
                    ),
                    number_ballots=1,
                    provision="Art. 51 (1) S. 1",
                ),
            ),
        ),
    ),
)
"""Art. 51: what holds for a decision of the Landtag unless another rule says otherwise."""

VERF_2020_ART_65 = Law(
    id="de.st.verf.2020.art65",
    title="Verfassung des Landes Sachsen-Anhalt, Artikel 65: Bildung der Landesregierung",
    body="de.st.landtag",
    matter="election-of-head-of-government",
    version=VERSION_2020,
    source=SOURCE_2020,
    inputs=(CHAMBER, DIVISION, DIVISION_END_OF_TERM),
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
                    is_last_rule=False,
                    provision="Art. 65 (2) S. 1, 2",
                ),
                DecideEndOfTerm(after=2, share=Fraction(1, 2), provision="Art. 65 (2) S. 3, 4"),
                RepeatBallots(
                    block=(
                        CountBallot(provision="Art. 65 (1)"),
                        QUORUM,
                        DecideByMajority(
                            of="votes_without_abstentions",
                            share=Fraction(1, 2),
                            needs_quorum=True,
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

VERF_2020_ART_78 = Law(
    id="de.st.verf.2020.art78",
    title="Verfassung des Landes Sachsen-Anhalt, Artikel 78: Verfassungsänderungen",
    body="de.st.landtag",
    matter="amendment-of-constitution",
    version=VERSION_2020,
    source=SOURCE_2020,
    inputs=(CHAMBER, DIVISION),
    protocol=(
        Phase(
            "ballot",
            (
                RepeatBallots(
                    block=(
                        CountBallot(provision="Art. 78 (2)"),
                        QUORUM,
                        DecideByMajority(
                            of="members",
                            share=Fraction(2, 3),
                            is_share_enough=True,
                            needs_quorum=True,
                            provision="Art. 78 (2)",
                        ),
                    ),
                    number_ballots=1,
                    provision="Art. 78 (2)",
                ),
            ),
        ),
    ),
)
"""Art. 78 (2): a law that changes the Verfassung needs two thirds of the members."""
