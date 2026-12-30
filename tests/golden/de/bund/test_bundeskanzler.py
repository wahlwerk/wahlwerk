"""Golden test: every election of a Bundeskanzler from 1949 to 2025 under Art. 63 GG, and
the two votes under Art. 67 GG, as the Datenhandbuch of the Bundestag gives them.

The chamber of each vote is the one the election before it gives when it is run under the
law of its day: the members the voters elected, without those for Berlin, who had no vote
until 1990. The number of seats typed in below is the one the Bundeswahlleiterin publishes
for that election, and the run must give it. The run is that of the election as held: the
vote of 2021 was taken in the chamber of 736, before the repeat in parts of Berlin. The
votes needed are those the Datenhandbuch names as "Mehrheit der Mitglieder".

Seats that fell vacant in a term are not looked at. The majority is that of the members
the law sets (Art. 121 GG), and the Datenhandbuch names the same number for every vote.
"""

from __future__ import annotations

from datetime import date
from functools import cache
from pathlib import Path

import pytest

from wahlwerk.io import get_folder, read_bundle, read_division
from wahlwerk.model import Chamber, Decision
from wahlwerk.rules import CHAMBER, DIVISION, ELECTION, get_election_inputs
from wahlwerk.systems.de import LAWS

ARCHIVE = Path(__file__).parents[5] / "wahlwerk-data"
BODY = "de.bund.bundestag"
FOLDER = ARCHIVE / "divisions" / get_folder(BODY)
ELECTIONS = ARCHIVE / "elections" / get_folder(BODY)
# the election of 2021 as it stood after the repeat in parts of Berlin; no vote followed it
REPEAT = date(2024, 2, 11)

# the record, the seats of the election before it, the votes needed, and the yes votes of each
# ballot
VOTES = (
    ("1949-09-15-bundeskanzler", 402, 202, (202,)),
    ("1953-10-09-bundeskanzler", 487, 244, (305,)),
    ("1957-10-22-bundeskanzler", 497, 249, (274,)),
    ("1961-11-07-bundeskanzler", 499, 250, (258,)),
    ("1963-10-16-bundeskanzler", 499, 250, (279,)),
    ("1965-10-20-bundeskanzler", 496, 249, (272,)),
    ("1966-12-01-bundeskanzler", 496, 249, (340,)),
    ("1969-10-21-bundeskanzler", 496, 249, (251,)),
    ("1972-04-27-misstrauensvotum", 496, 249, (247,)),
    ("1972-12-14-bundeskanzler", 496, 249, (269,)),
    ("1974-05-16-bundeskanzler", 496, 249, (267,)),
    ("1976-12-15-bundeskanzler", 496, 249, (250,)),
    ("1980-11-05-bundeskanzler", 497, 249, (266,)),
    ("1982-10-01-misstrauensvotum", 497, 249, (256,)),
    ("1983-03-29-bundeskanzler", 498, 250, (271,)),
    ("1987-03-11-bundeskanzler", 497, 249, (253,)),
    ("1991-01-17-bundeskanzler", 662, 332, (378,)),
    ("1994-11-15-bundeskanzler", 672, 337, (338,)),
    ("1998-10-27-bundeskanzler", 669, 335, (351,)),
    ("2002-10-22-bundeskanzler", 603, 302, (305,)),
    ("2005-11-22-bundeskanzler", 614, 308, (397,)),
    ("2009-10-28-bundeskanzler", 622, 312, (323,)),
    ("2013-12-17-bundeskanzler", 631, 316, (462,)),
    ("2018-03-14-bundeskanzler", 709, 355, (364,)),
    ("2021-12-08-bundeskanzler", 736, 369, (395,)),
    ("2025-05-06-bundeskanzler", 630, 316, (310, 325)),
)
# the one vote on record that elected nobody
FAILED = "1972-04-27-misstrauensvotum"


@cache
def run_election(day: date) -> Chamber:
    """The chamber the election of ``day`` gives under the law in force on that day."""
    law = LAWS.get_in_force(BODY, day, matter=ELECTION)
    trace = law.run(get_election_inputs(read_bundle(ELECTIONS / day.isoformat()), law.inputs))
    chamber = trace.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    return chamber


def get_chamber(day: date) -> Chamber:
    """The chamber that votes on ``day``: that of the last election before it."""
    days = [date.fromisoformat(folder.name) for folder in ELECTIONS.iterdir()]
    return run_election(max(d for d in days if d <= day and d != REPEAT))


def test_every_record_of_the_archive_is_tested() -> None:
    assert FOLDER.is_dir(), f"the archive is missing: {FOLDER}"
    assert sorted(folder.name for folder in FOLDER.iterdir()) == [name for name, *_ in VOTES]


@pytest.mark.parametrize(("name", "seats", "needed", "yes"), VOTES, ids=[v[0] for v in VOTES])
def test_the_ballots_are_decided_as_published(
    name: str, seats: int, needed: int, yes: tuple[int, ...]
) -> None:
    division = read_division(FOLDER / name)
    law = LAWS.get_in_force(BODY, division.day, matter=division.matter)
    is_vote_of_no_confidence = name.endswith("misstrauensvotum")
    assert law.id == f"de.bund.gg.1949.art{67 if is_vote_of_no_confidence else 63}"
    chamber = get_chamber(division.day)
    assert chamber.size == seats
    trace = law.run({CHAMBER: chamber, DIVISION: division})
    decisions = [decision for _, decision in trace.get_history("decision")]
    # only the last ballot elects, and in 1972 not even that one
    elected = [number == len(yes) and name != FAILED for number in range(1, len(yes) + 1)]
    assert decisions == [
        Decision(
            is_reached=is_elected,
            chosen="yes" if is_elected else None,
            votes=votes,
            votes_needed=needed,
            base="members",
            number_ballot=number,
        )
        for number, (votes, is_elected) in enumerate(zip(yes, elected, strict=True), start=1)
    ]


def test_the_second_ballot_of_2025_falls_under_the_rule_for_further_ballots() -> None:
    division = read_division(FOLDER / "2025-05-06-bundeskanzler")
    law = LAWS.get_in_force(BODY, division.day, matter=division.matter)
    trace = law.run({CHAMBER: get_chamber(division.day), DIVISION: division})
    provisions = [entry.provision for entry in trace.entries if "decision" in entry.writes]
    assert provisions == ["Art. 63 (2) S. 1; Art. 121", "Art. 63 (3); Art. 121"]
