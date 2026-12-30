"""Golden tests: five general elections to the House of Commons, run under the law in force
on election day, must equal the published result: the constituencies won per party, and the
winner of every constituency.

The bundles and the published results are read from the archive, wahlwerk-data, which is
expected beside this repository. A golden test never skips: without the archive it fails
and says so.
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from wahlwerk.io import Bundle, get_folder, read_bundle
from wahlwerk.model import Chamber
from wahlwerk.rules import ELECTION, get_election_inputs
from wahlwerk.systems.uk import LAWS
from wahlwerk.trace import Trace

ARCHIVE = Path(__file__).parents[4] / "wahlwerk-data" / "elections"
BODY = "uk.union.commons"

# day -> the members elected for no party: independents and the Speaker
ELECTIONS = {
    date(2010, 5, 6): 2,
    date(2015, 5, 7): 2,
    date(2017, 6, 8): 2,
    date(2019, 12, 12): 1,
    date(2024, 7, 4): 7,
}


def folder(day: date) -> Path:
    path = ARCHIVE / get_folder(BODY) / day.isoformat()
    assert path.is_dir(), f"the archive is missing: {path} (clone wahlwerk-data beside wahlwerk)"
    return path


def slug(name: str) -> str:
    """The party slug of the archive for a published party name."""
    plain = name.replace("é", "e")
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


def published_seats(day: date) -> dict[str, int]:
    """The constituencies won per party, for the parties that won one."""
    path = folder(day) / "official" / "political-parties.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    return {
        slug(row["Party name"]): int(row["Constituencies won"])
        for row in rows
        if int(row["Constituencies won"])
    }


def published_winners(day: date) -> dict[str, str]:
    """Per constituency, who the publisher places first: a party, a person or the Speaker."""
    path = folder(day) / "as_found" / "candidacies.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = [row for row in csv.DictReader(f) if row["Candidate result position"] == "1"]
    winners = {}
    for row in rows:
        person = slug(f"{row['Candidate family name']} {row['Candidate given name']}")
        if row["Candidate is standing as Commons Speaker"] == "true":
            person = "speaker"
        unit = f"uk.pcon.{row['Constituency geographic code']}"
        winners[unit] = slug(row["Main party name"]) or person
    return winners


@pytest.fixture(scope="module", params=sorted(ELECTIONS), ids=str)
def day(request: pytest.FixtureRequest) -> date:
    return request.param  # type: ignore[no-any-return]


@pytest.fixture(scope="module")
def bundle(day: date) -> Bundle:
    return read_bundle(folder(day))


@pytest.fixture(scope="module")
def trace(day: date, bundle: Bundle) -> Trace:
    law = LAWS.get_in_force(BODY, day, matter=ELECTION)
    assert law.id == "uk.union.rpa.2010"
    return law.run(get_election_inputs(bundle))


def test_seats_per_party_equal_the_published_result(day: date, trace: Trace) -> None:
    chamber = trace.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    seats = Counter(mandate.party for mandate in chamber.mandates)
    without_party = seats.pop(None)
    assert dict(seats) == published_seats(day)
    assert without_party == ELECTIONS[day]
    assert chamber.size == 650
    assert all(mandate.won_in for mandate in chamber.mandates)


def test_each_constituency_winner_equals_the_published_result(day: date, trace: Trace) -> None:
    winners = trace.get_fact("mandates_unit")
    assert isinstance(winners, tuple)
    # a member without a party is told by the end of the option
    ours = {w.unit: w.party or w.option.rsplit(".", 1)[1] for w in winners}
    assert len(ours) == 650
    assert ours == published_winners(day)
    assert list(ours.values()).count("speaker") == 1
    assert not any(w.lot for w in winners)


def test_every_entry_names_its_phase_and_provision(trace: Trace) -> None:
    assert [entry.phase for entry in trace.entries] == ["frame", "count", "qualify", "form"]
    assert all(entry.provision for entry in trace.entries)
    assert trace.entries[-1].step == "FormChamber"
    assert "seats_list" not in trace.entries[-1].reads
