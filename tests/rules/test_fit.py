"""Votes that are fitted to another law, and rules that are left out."""

from __future__ import annotations

from typing import Any, cast

import pytest

from wahlwerk import calc, run_protocol
from wahlwerk.engine import Phase
from wahlwerk.errors import InputError, SeatsOutsideError
from wahlwerk.facts import Fact
from wahlwerk.model import INVALID, VOTES, Chamber, Hierarchy, Tally, TallyRow
from wahlwerk.rules import (
    HIERARCHIES,
    LISTS,
    LOTS,
    OPTIONS,
    TALLY,
    AdmitEveryParty,
    ApplyThreshold,
    ApplyThresholdPerPart,
    ApportionToLists,
    Assumption,
    Ballot,
    ElectNobodyPerUnit,
    ElectOnePerUnit,
    FormChamber,
    RaiseToSeatsOutside,
    SetChamberSize,
    SetChamberSizeByUnits,
    SetSeatsToApportion,
    SumCastVotes,
    SumVotes,
    fit_inputs,
    fit_protocol,
    get_ballot,
)

ONE_VOTE = (
    SetChamberSizeByUnits(level="seat"),
    SumVotes(section="paper", level="seat", by="option"),
    ElectOnePerUnit(section="paper", level="seat"),
    FormChamber(has_list_seats=False),
)
TWO_VOTES = (
    SumVotes(section="person", level="ward", by="option"),
    SumVotes(section="party", level="district", by="party"),
    SumCastVotes(section="party"),
    ElectOnePerUnit(section="person", level="ward"),
)


def get_inputs(
    level: str, votes: dict[str, dict[str, int]], *, invalid: int = 0
) -> dict[Fact, object]:
    """An election with two units: per section, the votes of each party in each of them."""
    units = {"one": 1, "two": 2}
    rows = [
        TallyRow(unit, VOTES, section, None, party, count * factor)
        for section, parties in votes.items()
        for party, count in parties.items()
        for unit, factor in units.items()
    ]
    if invalid:
        rows += [TallyRow("one", INVALID, section, None, None, invalid) for section in votes]
    tree: dict[str, tuple[str, str | None]] = {"all": ("whole", None)}
    tree |= {unit: (level, "all") for unit in units}
    return {
        TALLY: Tally(rows),
        OPTIONS: {"red": "red", "blue": "blue"},
        HIERARCHIES: {"electoral": Hierarchy("electoral", tree)},
        LOTS: (),
        LISTS: (),
    }


PERSONS = {"person": {"red": 6, "blue": 4}, "party": {"red": 3, "blue": 7}}


def test_the_ballot_is_read_from_the_steps() -> None:
    assert get_ballot(ONE_VOTE) == Ballot("paper", "seat", "paper")
    assert get_ballot(TWO_VOTES) == Ballot("person", "ward", "party")
    with pytest.raises(InputError):
        get_ballot((SetChamberSize(seats=5),))


def test_a_law_that_finds_all_gets_the_votes_as_they_are() -> None:
    inputs = get_inputs("seat", {"paper": {"red": 6, "blue": 4}})
    fitted, assumed = fit_inputs(inputs, get_ballot(ONE_VOTE), ONE_VOTE)
    assert fitted == inputs and assumed == ()


def test_the_vote_for_a_person_stands_in_for_the_only_vote() -> None:
    inputs = get_inputs("ward", PERSONS)
    fitted, assumed = fit_inputs(inputs, get_ballot(TWO_VOTES), ONE_VOTE)
    assert assumed == (Assumption("vote", "paper", "person"), Assumption("unit", "seat", "ward"))
    chamber = cast(Chamber, run_protocol(ONE_VOTE, fitted).get_fact("chamber"))
    # blue has more votes as a party, red in every ward
    assert chamber.get_seats_by_party() == {"red": 2}


def test_the_only_vote_does_for_both() -> None:
    inputs = get_inputs("seat", {"paper": {"red": 6, "blue": 4}})
    fitted, assumed = fit_inputs(inputs, get_ballot(ONE_VOTE), TWO_VOTES)
    assert {(its.kind, its.asked, its.used) for its in assumed} == {
        ("vote", "person", "paper"),
        ("vote", "party", "paper"),
        ("invalid", "party", None),
        ("unit", "ward", "seat"),
        ("whole", "district", None),
    }
    trace = run_protocol(TWO_VOTES, fitted)
    counts = cast(Any, trace.get_fact("party per district and party"))
    assert list(counts.rows.values()) == [{"red": 18, "blue": 12}]
    assert trace.get_fact("party cast") == 30
    # nobody had a list for a part of what is one unit now
    lists = cast(Any, fitted[LISTS])
    assert [(its.level, its.parties) for its in lists] == [("district", frozenset())]
    # the election itself is not touched
    assert {row.section for row in cast(Tally, inputs[TALLY]).rows} == {"paper"}


def test_a_level_with_one_unit_has_one_list_per_party() -> None:
    def divide(level: str) -> ApportionToLists:
        return ApportionToLists(
            method=calc.compute_sainte_lague, section="party", level=level, keeps_held=False
        )

    inputs = get_inputs("ward", PERSONS, invalid=5)
    # the whole is one unit: a list there is the one list of a party
    protocol = (*TWO_VOTES, divide("whole"))
    fitted, assumed = fit_inputs(inputs, get_ballot(TWO_VOTES), protocol)
    assert assumed[-1] == Assumption("lists", "whole")
    lists = cast(Any, fitted[LISTS])
    assert [(its.level, its.parties) for its in lists][-1] == ("whole", frozenset())
    # there are two wards: which party had a list in each of them is not to be guessed
    protocol = (*TWO_VOTES, divide("ward"))
    _, assumed = fit_inputs(inputs, get_ballot(TWO_VOTES), protocol)
    assert "lists" not in {its.kind for its in assumed}


def test_invalid_votes_on_record_are_counted() -> None:
    inputs = get_inputs("ward", PERSONS, invalid=5)
    fitted, assumed = fit_inputs(inputs, get_ballot(TWO_VOTES), TWO_VOTES)
    assert [its.kind for its in assumed] == ["whole"]
    assert run_protocol(TWO_VOTES, fitted).get_fact("party cast") == 35


def test_a_rule_that_is_left_out_says_what_runs_in_its_place() -> None:
    threshold = ApplyThreshold(share=cast(Any, 0), section="party", level="whole")
    per_part = ApplyThresholdPerPart(
        share=cast(Any, 0), section="party", level="whole", part="ward", number_unit_seats=1
    )
    every = AdmitEveryParty(section="party", level="whole")
    assert threshold.get_stand_in() == per_part.get_stand_in() == every
    assert every.get_writes() == threshold.get_writes()
    elect = ElectOnePerUnit(section="person", level="ward")
    assert elect.get_stand_in() == ElectNobodyPerUnit()
    assert SetChamberSize(seats=5).get_stand_in() is None


def test_every_party_with_a_vote_is_admitted() -> None:
    votes = {"party": {"red": 9, "blue": 1, "green": 0}}
    inputs = get_inputs("ward", votes) | {OPTIONS: {its: its for its in votes["party"]}}
    count = SumVotes(section="party", level="whole", by="party")
    trace = run_protocol((count, AdmitEveryParty(section="party", level="whole")), inputs)
    counts = cast(Any, trace.get_fact("party per whole and eligible party"))
    assert counts.rows == {"all": {"red": 27, "blue": 3}}


def test_a_chamber_begins_with_the_seats_won_outside_the_division() -> None:
    share = SetSeatsToApportion(section="paper", level="land")
    protocol = (SetChamberSize(seats=2), Phase("allocate", (share,)))
    error = SeatsOutsideError("too many", outside=5, size=2)
    fitted, assumed = fit_protocol(protocol, error)
    assert assumed == Assumption("size", "2", "5")
    assert fitted == (
        SetChamberSize(seats=2),
        Phase("allocate", (RaiseToSeatsOutside(section="paper", level="land"), share)),
    )
    with pytest.raises(InputError, match="no step of the protocol sets the seats to divide"):
        fit_protocol((SetChamberSize(seats=2),), error)
