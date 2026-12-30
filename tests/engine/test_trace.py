"""The trace keeps every state and refuses what would otherwise pass unnoticed."""

import pytest

from wahlwerk import MissingFactError, StepError, Trace


def election_trace() -> Trace:
    """A toy election: three votes tables in, a chamber size raised once."""
    trace = Trace({"tally": {"a": 60, "b": 40}})
    trace.record("SetChamberSize", reads=[], writes={"size_chamber": 5}, provision="Sec. 1")
    trace.record("SumVotes", reads=["tally"], writes={"votes": {"a": 60, "b": 40}})
    trace.record("RaiseChamberSize", reads=["size_chamber"], writes={"size_chamber": 7})
    return trace


def test_every_state_can_be_rebuilt() -> None:
    trace = election_trace()
    assert trace.get_state(-1) == {"tally": {"a": 60, "b": 40}}
    assert trace.get_state(0)["size_chamber"] == 5
    assert trace.get_fact("size_chamber") == 7


def test_a_fact_leads_back_to_the_steps_that_wrote_it() -> None:
    history = election_trace().get_history("size_chamber")
    steps = [(entry.step if entry else None, value) for entry, value in history]
    assert steps == [("SetChamberSize", 5), ("RaiseChamberSize", 7)]


def test_reading_an_unwritten_fact_raises() -> None:
    trace = Trace({"tally": {}})
    with pytest.raises(MissingFactError, match="entitlement"):
        trace.record("DeductUnitSeats", reads=["entitlement"], writes={"seats_list": {}})


def test_a_step_that_writes_nothing_says_why() -> None:
    trace = election_trace()
    with pytest.raises(StepError, match="wrote nothing"):
        trace.record("RaiseByOverhang", reads=["size_chamber"], writes={})
    entry = trace.record(
        "RaiseByOverhang", reads=["size_chamber"], writes={}, skipped_because="no overhang"
    )
    assert entry.skipped_because == "no overhang"


def test_a_decision_leads_back_to_the_election() -> None:
    election = election_trace()
    election.record("FormChamber", reads=["votes", "size_chamber"], writes={"chamber": "c"})
    division = Trace(
        {"chamber": election.get_fact("chamber"), "motion": "m"}, origins={"chamber": election}
    )
    division.record("DecideByMajority", reads=["chamber", "motion"], writes={"decision": "adopted"})
    assert division.get_origin("chamber") is election
    assert division.get_origin("motion") is None


def test_written_facts_cannot_be_changed_afterwards() -> None:
    entry = election_trace().entries[0]
    with pytest.raises(TypeError):
        entry.writes["size_chamber"] = 99  # type: ignore[index]
