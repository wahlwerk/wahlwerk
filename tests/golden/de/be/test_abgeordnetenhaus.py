"""Golden tests: ten elections to the Abgeordnetenhaus von Berlin, run under the law in
force on election day, must equal the published seats exactly.

The seats per party, the Überhangmandate and the Ausgleichsmandate are compared for all of
them. The final reports from 1990 to 2023 also print, for every party with Bezirkslisten,
the seats of each Bezirk. They are typed in here in the order of the Bezirke: 1 (Mitte) to
23 (Hellersdorf) until 1999, 1 (Mitte) to 12 (Reinickendorf) since 2001.

Two elections need a word. The file of 1990 has no Erststimmen, so the winners of the
Wahlkreise are typed in from the report, and the two steps that would find them are left
out. In 2001 the seats of the CDU per Bezirk are those the Verfassungsgerichtshof set in 2003,
not those of the report.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import cast

import pytest

from wahlwerk.engine import Phase, run_protocol
from wahlwerk.facts import Fact
from wahlwerk.io import get_folder, read_bundle
from wahlwerk.law import Law
from wahlwerk.model import Chamber, UnitResult
from wahlwerk.rules import ELECTION, MANDATES_UNIT, get_election_inputs
from wahlwerk.systems.de import LAWS
from wahlwerk.trace import Trace

BODY = "de.be.abgeordnetenhaus"
ARCHIVE = Path(__file__).parents[5] / "wahlwerk-data" / "elections"

Lists = dict[str, tuple[int, ...]]


@dataclass(frozen=True)
class Published:
    """The published result of one election."""

    law: str
    seats: dict[str, int]
    overhang: dict[str, int]
    levelling: dict[str, int]
    first: Lists  # Grundmandate per Bezirk, Tab. 4.3; empty where not at hand
    final: Lists  # all seats per Bezirk, Tab. 4.3, 4.6 and 4.7
    number_units: int = 78  # Wahlkreise


# Tab. 3.5.1 of the report on 1990: the Wahlkreise each party won, per Bezirk. The PDS had one
# Landesliste, so it has no row there. Its twelve are the Wahlkreise that are left.
WON_1990: Lists = {
    "cdu": (0, 2, 5, 0, 0, 3, 5, 8, 5, 4, 5, 7, 7, 10, 0, 0, 0, 0, 0, 9, 1, 0, 0),
    "spd": (1, 0, 0, 6, 3, 1, 0, 0, 0, 0, 0, 0, 0, 0, 4, 4, 4, 2, 4, 0, 2, 3, 3),
    "pds": (2, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 4, 2, 1),
}

PUBLISHED = {
    # Tab. 3.5.1 and 3.5.2
    date(1990, 12, 2): Published(
        law="de.be.lwahlg.1990",
        seats={
            "cdu": 101,
            "spd": 76,
            "pds": 23,
            "fdp": 18,
            "gruene-al": 12,
            "buendnis-90-gruene": 11,
        },
        overhang={"spd": 13, "cdu": 4},
        levelling={"cdu": 13, "pds": 4, "gruene-al": 2, "buendnis-90-gruene": 2, "fdp": 3},
        first={
            "spd": (1, 1, 3, 3, 2, 2, 4, 5, 3, 2, 3, 4, 3, 5, 2, 3, 3, 1, 2, 5, 2, 2, 2),
            "cdu": (1, 2, 4, 2, 2, 2, 5, 7, 5, 4, 4, 7, 7, 10, 2, 2, 2, 1, 2, 9, 2, 1, 1),
            "fdp": (0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 2, 1, 0, 0),
        },
        final={
            "spd": (1, 1, 3, 6, 3, 2, 4, 5, 3, 2, 3, 4, 3, 5, 4, 4, 4, 2, 4, 5, 2, 3, 3),
            "cdu": (1, 2, 5, 2, 2, 3, 6, 8, 6, 4, 5, 8, 9, 12, 2, 2, 3, 1, 2, 11, 3, 2, 2),
            "fdp": (0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 0, 1, 2, 1, 0, 0),
        },
        number_units=120,
    ),
    # Tab. 1.8.1 to 1.8.4
    date(1995, 10, 22): Published(
        law="de.be.lwahlg.1995",
        seats={"cdu": 87, "spd": 55, "pds": 34, "gruene": 30},
        overhang={"cdu": 3, "pds": 9},
        levelling={"cdu": 21, "spd": 15, "gruene": 8},
        first={
            "cdu": (1, 2, 2, 1, 1, 1, 4, 5, 4, 3, 3, 5, 6, 7, 1, 2, 2, 1, 1, 7, 2, 1, 1),
            "spd": (1, 1, 2, 1, 1, 1, 2, 3, 2, 1, 2, 3, 3, 4, 1, 1, 2, 1, 1, 4, 1, 1, 1),
        },
        final={
            "cdu": (1, 2, 3, 2, 2, 2, 5, 7, 5, 4, 4, 7, 8, 9, 2, 2, 3, 1, 2, 10, 2, 2, 2),
            "spd": (1, 1, 3, 2, 1, 2, 3, 4, 3, 2, 2, 4, 4, 5, 2, 2, 2, 1, 2, 5, 2, 1, 1),
        },
        number_units=90,
    ),
    # Tab. 4.2 to 4.6
    date(1999, 10, 10): Published(
        law="de.be.lwahlg.1999",
        seats={"cdu": 76, "spd": 42, "pds": 33, "gruene": 18},
        overhang={"cdu": 4, "pds": 8},
        levelling={"cdu": 13, "spd": 10, "gruene": 4},
        first={
            "cdu": (1, 1, 2, 1, 1, 1, 3, 5, 3, 3, 2, 5, 5, 6, 2, 2, 2, 1, 2, 7, 2, 1, 1),
            "spd": (0, 1, 1, 1, 1, 1, 2, 3, 2, 1, 1, 2, 2, 3, 1, 1, 1, 1, 1, 3, 1, 1, 1),
            "pds": (1, 0, 0, 2, 2, 1, 0, 0, 0, 0, 0, 0, 0, 1, 2, 2, 3, 1, 2, 1, 3, 2, 2),
        },
        final={
            "cdu": (1, 2, 3, 1, 1, 1, 5, 6, 4, 4, 3, 6, 7, 8, 2, 2, 2, 1, 2, 9, 2, 2, 2),
            "spd": (1, 1, 2, 1, 1, 1, 3, 3, 2, 1, 2, 3, 3, 4, 1, 2, 2, 1, 1, 4, 1, 1, 1),
            "pds": (2, 0, 0, 3, 2, 1, 0, 0, 0, 0, 0, 0, 0, 1, 3, 3, 4, 1, 3, 1, 4, 3, 2),
        },
    ),
    # Tab. 4.2 to 4.6. The report gives the CDU (2, 1, 2, 4, 3, 5, 5, 4, 1, 1, 1, 6). VerfGH
    # 175/01 of 21 March 2003 moved one seat from Tempelhof-Schöneberg to Treptow-Köpenick.
    date(2001, 10, 21): Published(
        law="de.be.lwahlg.1999",
        seats={"spd": 44, "cdu": 35, "pds": 33, "fdp": 15, "gruene": 14},
        overhang={"cdu": 2, "spd": 3, "pds": 1},
        levelling={"cdu": 1, "pds": 1, "gruene": 2, "fdp": 1},
        first={
            "cdu": (2, 1, 2, 4, 3, 4, 4, 4, 2, 1, 1, 4),
            "spd": (3, 2, 4, 5, 3, 4, 5, 4, 3, 2, 2, 4),
            "fdp": (1, 0, 1, 2, 1, 2, 2, 1, 1, 1, 0, 2),
        },
        final={
            "cdu": (2, 1, 2, 4, 3, 5, 4, 4, 2, 1, 1, 6),
            "spd": (5, 2, 4, 5, 4, 4, 5, 4, 3, 2, 2, 4),
            "fdp": (1, 0, 1, 2, 1, 3, 2, 1, 1, 1, 0, 2),
        },
    ),
    date(2006, 9, 17): Published(
        law="de.be.lwahlg.2006",
        seats={"spd": 53, "cdu": 37, "gruene": 23, "linkspartei-pds": 23, "fdp": 13},
        overhang={"spd": 7, "cdu": 1},
        levelling={"cdu": 4, "linkspartei-pds": 3, "gruene": 3, "fdp": 1},
        first={
            "spd": (4, 3, 5, 5, 3, 4, 5, 3, 4, 3, 3, 4),
            "cdu": (2, 1, 2, 4, 3, 5, 4, 3, 2, 1, 1, 4),
            "fdp": (1, 0, 1, 2, 1, 2, 1, 1, 1, 1, 0, 1),
        },
        final={
            "spd": (5, 3, 7, 6, 4, 4, 5, 3, 6, 3, 3, 4),
            "cdu": (2, 1, 2, 4, 3, 6, 5, 4, 2, 2, 1, 5),
            "fdp": (1, 0, 1, 2, 1, 2, 2, 1, 1, 1, 0, 1),
        },
    ),
    date(2011, 9, 18): Published(
        law="de.be.lwahlg.2006",
        seats={"spd": 47, "cdu": 39, "gruene": 29, "linke": 19, "piraten": 15},
        overhang={"spd": 6, "cdu": 3},
        levelling={"cdu": 2, "gruene": 4, "linke": 2, "piraten": 2},
        first={
            "spd": (3, 3, 5, 4, 3, 4, 4, 3, 3, 3, 3, 3),
            "cdu": (2, 1, 2, 4, 3, 6, 4, 3, 2, 2, 1, 4),
        },
        final={
            "spd": (4, 3, 7, 4, 3, 4, 4, 3, 6, 3, 3, 3),
            "cdu": (2, 1, 3, 4, 3, 7, 5, 3, 2, 2, 1, 6),
        },
    ),
    date(2016, 9, 18): Published(
        law="de.be.lwahlg.2006",
        seats={"spd": 38, "cdu": 31, "gruene": 27, "linke": 27, "afd": 25, "fdp": 12},
        overhang={"spd": 7, "cdu": 4},
        levelling={"cdu": 2, "gruene": 5, "linke": 5, "fdp": 2, "afd": 5},
        first={
            "spd": (2, 2, 4, 3, 2, 3, 4, 3, 2, 2, 2, 2),
            "cdu": (1, 1, 2, 3, 2, 4, 3, 2, 1, 2, 1, 3),
            "fdp": (1, 0, 1, 2, 1, 2, 1, 1, 0, 0, 0, 1),
        },
        final={
            "spd": (4, 2, 5, 5, 3, 3, 4, 3, 3, 2, 2, 2),
            "cdu": (2, 1, 2, 3, 2, 5, 3, 2, 2, 2, 1, 6),
            "fdp": (1, 1, 1, 2, 1, 2, 1, 1, 1, 0, 0, 1),
        },
    ),
    date(2021, 9, 26): Published(
        law="de.be.lwahlg.2006",
        seats={"spd": 36, "gruene": 32, "cdu": 30, "linke": 24, "afd": 13, "fdp": 12},
        overhang={"spd": 4, "cdu": 3},
        levelling={"gruene": 4, "linke": 3, "afd": 1, "fdp": 2},
        first={
            "spd": (2, 2, 3, 3, 2, 3, 3, 3, 3, 2, 3, 3),
            "cdu": (1, 1, 2, 3, 2, 4, 3, 2, 2, 2, 2, 3),
            "fdp": (1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1),
        },
        final={
            "spd": (2, 2, 3, 3, 3, 3, 3, 4, 5, 2, 3, 3),
            "cdu": (1, 1, 2, 3, 2, 5, 3, 2, 2, 3, 2, 4),
            "fdp": (1, 0, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1),
        },
    ),
    date(2023, 2, 12): Published(
        law="de.be.lwahlg.2006",
        seats={"cdu": 52, "spd": 34, "gruene": 34, "linke": 22, "afd": 17},
        overhang={"cdu": 10},
        levelling={"spd": 6, "gruene": 6, "linke": 4, "afd": 3},
        first={
            "spd": (2, 2, 3, 3, 2, 3, 3, 2, 2, 2, 2, 2),
            "cdu": (2, 2, 4, 4, 3, 5, 5, 3, 3, 4, 3, 4),
        },
        final={
            "spd": (2, 2, 4, 3, 2, 4, 4, 3, 3, 2, 2, 3),
            "cdu": (2, 2, 4, 6, 5, 7, 5, 3, 4, 4, 4, 6),
        },
    ),
    # https://www.wahlrecht.de/news/2026/abgeordnetenhauswahl-berlin-2026.html, read on
    # 2026-12-30: the seats the Landeswahlausschuss determined on 12 October 2026
    date(2026, 9, 20): Published(
        law="de.be.lwahlg.2025",
        seats={"linke": 45, "cdu": 33, "afd": 29, "gruene": 25, "spd": 21},
        overhang={},
        levelling={},
        first={},
        final={},
    ),
}


@pytest.fixture(scope="module", params=sorted(PUBLISHED), ids=str)
def day(request: pytest.FixtureRequest) -> date:
    return cast(date, request.param)


@pytest.fixture(scope="module")
def trace(day: date) -> Trace:
    path = ARCHIVE / get_folder(BODY) / day.isoformat()
    assert path.is_dir(), f"the archive is missing: {path} (clone wahlwerk-data beside wahlwerk)"
    law = LAWS.get_in_force(BODY, day, matter=ELECTION)
    assert law.id == PUBLISHED[day].law
    given = get_election_inputs(read_bundle(path), law.inputs)
    return run_with_winners(law, given, WON_1990) if day.year == 1990 else law.run(given)


def run_with_winners(law: Law, given: dict[Fact, object], won: Lists) -> Trace:
    """Run a law with the winners of the Wahlkreise as typed in, not from Erststimmen.

    Within a Bezirk the winners stand in the order of the parties. Which Wahlkreis it was
    changes nothing in the seats.
    """
    winners = []
    for number in range(1, 24):
        units = [party for party, wins in won.items() for _ in range(wins[number - 1])]
        winners += [
            UnitResult(f"de.be.bez.{number:02d}.wk.{place:03d}", party, party, 1)
            for place, party in enumerate(units, start=1)
        ]
    protocol = []
    for phase in law.protocol:
        assert isinstance(phase, Phase)
        steps = tuple(s for s in phase.steps if getattr(s, "section", None) != "erststimme")
        protocol.append(Phase(phase.name, steps))
    return run_protocol(protocol, {**given, MANDATES_UNIT: tuple(winners)})


def get_values(trace: Trace, fact: str) -> list[dict[str, int]]:
    """Every value a fact with seats per party had, oldest first."""
    return [cast("dict[str, int]", value) for _, value in trace.get_history(fact)]


def test_the_seats_per_party_equal_the_published_result(day: date, trace: Trace) -> None:
    chamber = trace.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    assert chamber.get_seats_by_party() == PUBLISHED[day].seats
    assert sum(1 for mandate in chamber.mandates if mandate.won_in) == PUBLISHED[day].number_units


def test_overhang_and_levelling_equal_the_published_result(day: date, trace: Trace) -> None:
    published = PUBLISHED[day]
    if not published.overhang:
        pytest.skip("the split of the seats of 2026 was not at hand")
    overhang = get_values(trace, "overhang")
    assert overhang == [published.overhang, {}]  # the second division leaves none
    first, last = get_values(trace, "entitlement")
    more = {party: last[party] - first[party] - overhang[0].get(party, 0) for party in last}
    assert {party: seats for party, seats in more.items() if seats} == published.levelling


def test_the_seats_per_district_equal_the_published_result(day: date, trace: Trace) -> None:
    published = PUBLISHED[day]
    if not published.final:
        pytest.skip("the seats of 2026 per Bezirk were not at hand")
    for fact, position, expected in (
        ("entitlement_per_list", 0, published.first),
        ("held_per_list", -1, published.final),
    ):
        _, value = trace.get_history(fact)[position]
        lists = cast("dict[str, dict[str | None, int]]", value)
        ours = {
            party: tuple(seats[unit] for unit in sorted(unit for unit in seats if unit))
            for party, seats in lists.items()
            if None not in seats
        }
        assert ours == expected


def test_every_entry_names_its_phase_and_provision(trace: Trace) -> None:
    assert all(entry.provision and entry.phase for entry in trace.entries)
