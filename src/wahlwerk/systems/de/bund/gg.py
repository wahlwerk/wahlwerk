"""Grundgesetz für die Bundesrepublik Deutschland: how the Bundestag elects a Bundeskanzler.

The rules of it that are built are each a law object of its own, because each governs
another matter. Every one has its page in ``docs/laws/de/bund/``:

- Art. 63, the election of the Bundeskanzler: a first ballot on the proposal of the
  Bundespräsident, then further ballots, each decided by the majority of the members.
- Art. 67, the constructive vote of no confidence: the Bundestag elects a successor by
  the majority of its members.

Art. 121 says what that majority is taken of: the number of members the law sets.

Not modelled: the last ballot of Art. 63 (4), in which the most votes are enough. The
record of a vote does not say whether the fourteen days of Art. 63 (3) are over, and no
election of a Bundeskanzler has reached that ballot.
"""

from __future__ import annotations

from datetime import date
from fractions import Fraction

from wahlwerk.engine import Phase
from wahlwerk.law import Law
from wahlwerk.rules import CHAMBER, DIVISION, CountBallot, DecideByMajority, RepeatBallots

__all__ = ["GG_1949_ART_63", "GG_1949_ART_67"]

VERSION_1949 = (
    "Grundgesetz für die Bundesrepublik Deutschland vom 23. Mai 1949 (BGBl. S. 1); die "
    "Artikel 63, 67 und 121 sind seit dem 24. Mai 1949 unverändert"
)
SOURCE = "https://www.gesetze-im-internet.de/gg/"
IN_FORCE_FROM = date(1949, 5, 24)

GG_1949_ART_63 = Law(
    id="de.bund.gg.1949.art63",
    title="Grundgesetz für die Bundesrepublik Deutschland, Artikel 63: Wahl des Bundeskanzlers",
    body="de.bund.bundestag",
    matter="election-of-head-of-government",
    version=VERSION_1949,
    source=SOURCE,
    in_force_from=IN_FORCE_FROM,
    inputs=(CHAMBER, DIVISION),
    protocol=(
        Phase(
            "ballot",
            (
                # the ballot on the person the Bundespräsident proposed
                RepeatBallots(
                    block=(
                        CountBallot(provision="Art. 63 (1)"),
                        DecideByMajority(
                            of="members",
                            share=Fraction(1, 2),
                            provision="Art. 63 (2) S. 1; Art. 121",
                        ),
                    ),
                    number_ballots=1,
                    is_last_rule=False,
                    provision="Art. 63 (1)",
                ),
                # the ballots of the fourteen days after it; the text sets no number
                RepeatBallots(
                    block=(
                        CountBallot(provision="Art. 63 (3)"),
                        DecideByMajority(
                            of="members", share=Fraction(1, 2), provision="Art. 63 (3); Art. 121"
                        ),
                    ),
                    number_first=2,
                    number_ballots=None,
                    provision="Art. 63 (3)",
                ),
            ),
        ),
    ),
)
"""Art. 63 (1) to (3): every ballot is decided by the majority of the members."""

GG_1949_ART_67 = Law(
    id="de.bund.gg.1949.art67",
    title="Grundgesetz für die Bundesrepublik Deutschland, Artikel 67: Mißtrauensvotum",
    body="de.bund.bundestag",
    matter="constructive-vote-of-no-confidence",
    version=VERSION_1949,
    source=SOURCE,
    in_force_from=IN_FORCE_FROM,
    inputs=(CHAMBER, DIVISION),
    protocol=(
        Phase(
            "ballot",
            (
                RepeatBallots(
                    block=(
                        CountBallot(provision="Art. 67 (1) S. 1"),
                        DecideByMajority(
                            of="members",
                            share=Fraction(1, 2),
                            provision="Art. 67 (1) S. 1; Art. 121",
                        ),
                    ),
                    number_ballots=1,
                    provision="Art. 67 (1) S. 1",
                ),
            ),
        ),
    ),
)
"""Art. 67 (1): the Bundeskanzler is removed only by the election of a successor."""
