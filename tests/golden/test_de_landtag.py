"""Golden tests: six Landtag elections, run under the law in force on election day,
must equal the published seats exactly: per party, split into constituency and list
seats, and constituency by constituency where the publisher gives that.

The bundles and the published results are read from the archive, wahlwerk-data, which
is expected beside this repository. A golden test never skips: without the archive it
fails and says so.
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import pytest

from wahlwerk.io import get_folder, read_bundle
from wahlwerk.model import Chamber
from wahlwerk.rules import ELECTION, get_election_inputs
from wahlwerk.systems.de import LAWS
from wahlwerk.trace import Trace

ARCHIVE = Path(__file__).parents[3] / "wahlwerk-data" / "elections"

# election -> (law expected, seats of the chamber, rounds of the loop that were kept)
ELECTIONS = {
    ("de.st.landtag", date(2021, 6, 6)): ("de.st.lwg.2021", 97, 2),
    ("de.st.landtag", date(2026, 9, 6)): ("de.st.lwg.2021", 83, 0),
    ("de.mv.landtag", date(2011, 9, 4)): ("de.mv.lkwg.2011", 71, 1),
    ("de.mv.landtag", date(2016, 9, 4)): ("de.mv.lkwg.2011", 71, 1),
    ("de.mv.landtag", date(2021, 9, 26)): ("de.mv.lkwg.2011", 79, 9),
    ("de.mv.landtag", date(2026, 9, 20)): ("de.mv.lkwg.2011", 71, 1),
}

# party names in the published files -> party in the bundles
PARTIES = {
    "CDU": "cdu", "AfD": "afd", "DIE LINKE": "linke", "Die Linke": "linke", "SPD": "spd",
    "GRÜNE": "gruene", "BSW": "bsw", "FDP": "fdp", "NPD": "npd",
}  # fmt: skip

Seats = dict[str, tuple[int, int]]  # party -> (constituency seats, list seats)


def folder(body: str, day: date) -> Path:
    path = ARCHIVE / get_folder(body) / day.isoformat()
    assert path.is_dir(), f"the archive is missing: {path} (clone wahlwerk-data beside wahlwerk)"
    return path


def published_st(path: Path) -> tuple[Seats, dict[str, str]]:
    """Sachsen-Anhalt: one row per party with total, constituency and list seats."""
    with (path / "official" / "sitzverteilung.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f, delimiter=";"))[1:]
    seats: Seats = {}
    for _, name, total, direct, from_list in rows:
        assert int(total) == int(direct) + int(from_list), name
        if name != "Insgesamt" and int(total):
            seats[PARTIES[name]] = (int(direct), int(from_list))
    return seats, {}


def published_mv(path: Path) -> tuple[Seats, dict[str, str]]:
    """Mecklenburg-Vorpommern: seats per Wahlkreis and for the Land (Wahlkreis 99)."""
    # the file is kept under the name it was archived with
    (file,) = [p for p in (path / "official").iterdir() if p.name.endswith("mandate.csv")]
    with file.open(encoding="latin-1", newline="") as f:
        rows = [row for row in csv.reader(f, delimiter=";") if row]
    head = next(i for i, row in enumerate(rows) if "Mandatstyp" in row)
    names = rows[head]
    wahlkreis, kind = names.index("Wahlkreis"), names.index("Mandatstyp")
    table: dict[tuple[str, str], dict[str, int]] = {}
    for row in rows[head + 1 :]:
        table[row[wahlkreis], row[kind]] = {
            names[i]: int(row[i])
            for i in range(kind + 1, len(names))
            if names[i] and row[i] not in ("x", "")
        }
    direct, from_list = table["99", "Direktmandate"], table["99", "Mandate nach Landesliste"]
    seats = {
        PARTIES[name]: (direct[name], from_list[name])
        for name in direct
        if direct[name] + from_list[name]
    }
    winners = {}
    for (number, what), counts in table.items():
        if what == "Direktmandate" and number != "99":
            (winner,) = [name for name, count in counts.items() if count]
            winners[f"de.mv.wk.{int(number):03d}"] = PARTIES[winner]
    return seats, winners


def published(body: str, path: Path) -> tuple[Seats, dict[str, str]]:
    return published_st(path) if body == "de.st.landtag" else published_mv(path)


@pytest.fixture(scope="module", params=sorted(ELECTIONS), ids=lambda e: f"{e[0]}-{e[1]}")
def election(request: pytest.FixtureRequest) -> tuple[str, date]:
    return request.param  # type: ignore[no-any-return]


@pytest.fixture(scope="module")
def trace(election: tuple[str, date]) -> Trace:
    body, day = election
    law = LAWS.get_in_force(body, day, matter=ELECTION)
    assert law.id == ELECTIONS[election][0]
    return law.run(get_election_inputs(read_bundle(folder(body, day))))


def test_seats_per_party_equal_the_published_result(
    election: tuple[str, date], trace: Trace
) -> None:
    chamber = trace.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    seats, _ = published(election[0], folder(*election))
    ours = {
        party: (
            sum(1 for m in chamber.mandates if m.party == party and m.won_in),
            sum(1 for m in chamber.mandates if m.party == party and not m.won_in),
        )
        for party in chamber.get_seats_by_party()
    }
    assert ours == seats
    assert chamber.size == ELECTIONS[election][1] == sum(a + b for a, b in seats.values())


def test_each_constituency_winner_equals_the_published_result(
    election: tuple[str, date], trace: Trace
) -> None:
    chamber = trace.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    _, winners = published(election[0], folder(*election))
    ours = {m.won_in: m.party for m in chamber.mandates if m.won_in}
    assert len(ours) == {"de.st.landtag": 41, "de.mv.landtag": 36}[election[0]]
    if winners:
        assert ours == winners


def test_every_entry_names_its_phase_and_provision(trace: Trace) -> None:
    order = ["frame", "count", "qualify", "allocate", "form"]
    assert all(entry.provision and entry.phase for entry in trace.entries)
    places = [order.index(entry.phase or "") for entry in trace.entries]
    assert sorted(set(places)) == [0, 1, 2, 3, 4]
    assert places == sorted(places)  # no phase is entered twice


def test_the_loop_ran_as_often_as_the_election_needed(
    election: tuple[str, date], trace: Trace
) -> None:
    rounds = {entry.round for entry in trace.entries if entry.within and not entry.skipped_because}
    assert len(rounds) == ELECTIONS[election][2]
    assert trace.get_fact("overhang") == {}


def test_a_seat_leads_back_to_the_counts(trace: Trace) -> None:
    """From the chamber back: the step that formed it, the facts it read, and from
    there the steps that wrote those, down to the tally."""
    formed = trace.entries[-1]
    assert formed.step == "FormChamber"
    seen, waiting = set(), list(formed.reads)
    while waiting:
        name = waiting.pop()
        if name in seen:
            continue
        seen.add(name)
        for entry, _ in trace.get_history(name):
            if entry is not None:
                waiting.extend(entry.reads)
    assert {"tally", "options", "hierarchies", "entitlement"} <= seen
