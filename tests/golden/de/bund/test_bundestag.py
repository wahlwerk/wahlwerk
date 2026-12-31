"""Golden tests: every election to the Deutscher Bundestag since 1949, run under the law in
force on election day, must equal the published seats exactly.

The published seats are those of ``official/seats.csv`` of each bundle: for every Land and
party the seats, and how many of them were won in a Wahlkreis. Nothing is typed in here but
the law each election ran under.

One election needs a word. In 1957 the CSU stood in the Saarland too, and its list there got
two seats. The publisher's file books them under the CDU in the Saarland. The run gives them
to the CSU, and the test moves them before it compares.

In 1949 the south-west was three Länder, and the law divided the seats in each. The publisher
gives them as one, Baden-Württemberg, so the run is added up to that before it is compared.

The election of 2021 is here twice: as held, and as it stood after the repeat in parts of
Berlin on 11 February 2024. The seats after the repeat were worked out by the law of the
election, which was no longer in force on the day of the repeat.
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from typing import cast

import pytest

from wahlwerk.io import get_folder, read_bundle
from wahlwerk.model import Chamber, Hierarchy
from wahlwerk.rules import ELECTION, get_election_inputs
from wahlwerk.systems.de import LAWS
from wahlwerk.trace import Trace

BODY = "de.bund.bundestag"
ARCHIVE = Path(__file__).parents[5] / "wahlwerk-data" / "elections"

LAW_BY_DAY = {
    date(1949, 8, 14): "de.bund.wahlg.1949",
    date(1953, 9, 6): "de.bund.wahlg.1953",
    date(1957, 9, 15): "de.bund.bwahlg.1956",
    date(1961, 9, 17): "de.bund.bwahlg.1956",
    date(1965, 9, 19): "de.bund.bwahlg.1964",
    date(1969, 9, 28): "de.bund.bwahlg.1964",
    date(1972, 11, 19): "de.bund.bwahlg.1964",
    date(1976, 10, 3): "de.bund.bwahlg.1964",
    date(1980, 10, 5): "de.bund.bwahlg.1964",
    date(1983, 3, 6): "de.bund.bwahlg.1964",
    date(1987, 1, 25): "de.bund.bwahlg.1985",
    date(1990, 12, 2): "de.bund.bwahlg.1990",
    date(1994, 10, 16): "de.bund.bwahlg.1993",
    date(1998, 9, 27): "de.bund.bwahlg.1993",
    date(2002, 9, 22): "de.bund.bwahlg.1998",
    date(2005, 9, 18): "de.bund.bwahlg.1998",
    date(2009, 9, 27): "de.bund.bwahlg.2008",
    date(2013, 9, 22): "de.bund.bwahlg.2013",
    date(2017, 9, 24): "de.bund.bwahlg.2013",
    date(2021, 9, 26): "de.bund.bwahlg.2020",
    date(2024, 2, 11): "de.bund.bwahlg.2020",
    date(2025, 2, 23): "de.bund.bwahlg.2024",
}
# The day whose law decides, where it is not the day of the vote.
LAW_OF_DAY = {date(2024, 2, 11): date(2021, 9, 26)}
# The Länder of 1949 that the publisher gives as one.
LAND_PUBLISHED = {"de.wb": "de.bw", "de.bd": "de.bw", "de.wh": "de.bw"}
# The option the publisher books the winners of no party under.
OTHERS = "andere-kreiswahlvorschlaege"

# Seats the publisher books under another party than the list that won them, and how many.
BOOKED_UNDER = {date(1957, 9, 15): {("de.sl", "csu"): ("cdu", 2)}}

# (Land, party) -> (seats, of them won in a Wahlkreis)
Seats = dict[tuple[str, str | None], tuple[int, int]]


@pytest.fixture(scope="module", params=sorted(LAW_BY_DAY), ids=str)
def day(request: pytest.FixtureRequest) -> date:
    return cast(date, request.param)


@pytest.fixture(scope="module")
def path(day: date) -> Path:
    path = ARCHIVE / get_folder(BODY) / day.isoformat()
    assert path.is_dir(), f"the archive is missing: {path} (clone wahlwerk-data beside wahlwerk)"
    return path


@pytest.fixture(scope="module")
def trace(day: date, path: Path) -> Trace:
    law = LAWS.get_in_force(BODY, LAW_OF_DAY[day] if day in LAW_OF_DAY else day, matter=ELECTION)
    assert law.id == LAW_BY_DAY[day]
    return law.run(get_election_inputs(read_bundle(path), law.inputs))


def read_published(path: Path) -> Seats:
    """The published seats of a bundle per Land and party."""
    with (path / "official" / "seats.csv").open(encoding="utf-8", newline="") as file:
        return {
            (row["unit"], row["option"]): (int(row["seats"]), int(row["seats_wahlkreis"]))
            for row in csv.DictReader(file)
        }


def get_seats(trace: Trace, tree: Hierarchy) -> Seats:
    """The seats of a run per Land and party: those won in a Wahlkreis and those of the list."""
    chamber = trace.get_fact("chamber")
    lists = trace.get_fact("seats_per_list")
    assert isinstance(chamber, Chamber)
    assert isinstance(lists, dict)
    won: dict[tuple[str, str | None], int] = {}
    for mandate in chamber.mandates:
        if mandate.won_in:
            key = (tree.get_ancestor(mandate.won_in, "land"), mandate.party or OTHERS)
            won[key] = won[key] + 1 if key in won else 1
    from_list: dict[tuple[str, str | None], int] = {}
    for party, per_land in lists.items():
        for land, number in per_land.items():
            key = (LAND_PUBLISHED[land] if land in LAND_PUBLISHED else land, party)
            if number:
                from_list[key] = from_list[key] + number if key in from_list else number
    return {
        key: (
            (won[key] if key in won else 0) + (from_list[key] if key in from_list else 0),
            won[key] if key in won else 0,
        )
        for key in {*won, *from_list}
    }


def test_the_seats_per_land_and_party_equal_the_published_result(
    day: date, path: Path, trace: Trace
) -> None:
    seats = get_seats(trace, read_bundle(path).hierarchies["electoral"])
    if day in BOOKED_UNDER:
        for (land, party), (other, number) in BOOKED_UNDER[day].items():
            moved, kept = seats.pop((land, party)), seats[(land, other)]
            assert moved[0] == number
            seats[(land, other)] = (kept[0] + moved[0], kept[1] + moved[1])
    assert seats == read_published(path)


def test_the_chamber_has_the_published_number_of_seats(day: date, path: Path, trace: Trace) -> None:
    chamber = trace.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    assert chamber.size == sum(seats for seats, _ in read_published(path).values())


def test_a_winner_without_cover_has_no_seat_in_2025() -> None:
    day = date(2025, 2, 23)
    path = ARCHIVE / get_folder(BODY) / day.isoformat()
    law = LAWS.get_in_force(BODY, day, matter=ELECTION)
    trace = law.run(get_election_inputs(read_bundle(path), law.inputs))
    without = trace.get_fact("winners_without_seat")
    assert isinstance(without, tuple)
    seated = sum(won for _, won in read_published(path).values())
    assert len(without) == 299 - seated == 23


def test_the_law_of_2020_leaves_a_list_of_several_short_on_the_votes_of_2017() -> None:
    # no published result: the law was not in force. It shows the rule for a party with
    # several lists, which 2021 did not need.
    path = ARCHIVE / get_folder(BODY) / "2017-09-24"
    law = LAWS["de.bund.bwahlg.2020"]
    trace = law.run(get_election_inputs(read_bundle(path), law.inputs))
    assert trace.get_fact("overhang") == {"cdu": 1, "csu": 2}
    owed = cast("dict[str, dict[str, int]]", trace.get_fact("entitlement_per_list"))
    held = cast("dict[str, dict[str, int]]", trace.get_fact("held_per_list"))
    short = {unit: held["cdu"][unit] - seats for unit, seats in owed["cdu"].items()}
    assert {unit for unit, number in short.items() if number} == {"de.st"}
    chamber = trace.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    assert chamber.size == 686


def test_every_entry_names_its_phase_and_provision(trace: Trace) -> None:
    assert all(entry.provision and entry.phase for entry in trace.entries)
