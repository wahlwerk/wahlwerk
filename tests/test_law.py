"""A law is checked when it is created, found by what it produces, and revised."""

from __future__ import annotations

import runpy
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from wahlwerk import Law, LawError, LawRegistry, MissingFactError, Trace, UnresolvedTieError

TOY: dict[str, Any] = runpy.run_path(str(Path(__file__).parents[1] / "examples" / "toy_law.py"))
TOY_LAW: Law = TOY["TOY_LAW"]


def test_the_toy_law_runs_and_shows_every_state(capsys: pytest.CaptureFixture[str]) -> None:
    trace: Trace = TOY["main"]()
    assert trace.get_fact("seats") == {"a": 4, "b": 3, "c": 3}
    assert sum(trace.get_fact("seats").values()) == 10  # type: ignore[attr-defined]
    printed = capsys.readouterr().out
    for line in ("SumVotes [Sec. 1]", "eligible_votes =", "seats ="):
        assert line in printed


def test_a_law_in_the_wrong_order_is_refused_when_created() -> None:
    with pytest.raises(MissingFactError, match="example.toy.wrong"):
        TOY_LAW.with_changes(id="example.toy.wrong", protocol=tuple(reversed(TOY_LAW.protocol)))


def test_an_enacted_law_cites_every_step() -> None:
    uncited = (TOY["SumVotes"](), *TOY_LAW.protocol[1:])
    with pytest.raises(LawError, match="SumVotes"):
        Law(
            id="example.toy.2027",
            title="Toy law",
            body="example.council",
            matter="election",
            version="As written.",
            inputs=TOY_LAW.inputs,
            protocol=uncited,
        )


def test_a_reform_is_the_law_with_one_step_changed() -> None:
    reform = TOY_LAW.with_changes(
        id="example.toy.2026.eight",
        protocol=(*TOY_LAW.protocol[:2], TOY["ApportionByLargestRemainder"](seats=8)),
    )
    assert reform.based_on == TOY_LAW.id
    assert reform.protocol[:2] == TOY_LAW.protocol[:2]
    assert sum(reform.run({TOY["TALLY"]: TOY["TOY_TALLY"]}).get_fact("seats").values()) == 8  # type: ignore[attr-defined]


def test_a_tie_for_the_last_seat_stops_the_run() -> None:
    tied = {"all": {"a": 50, "b": 50}}
    odd = TOY_LAW.with_changes(
        id="example.toy.2026.one",
        protocol=(*TOY_LAW.protocol[:2], TOY["ApportionByLargestRemainder"](seats=1)),
    )
    with pytest.raises(UnresolvedTieError, match="by lot"):
        odd.run({TOY["TALLY"]: tied})


def test_the_registry_finds_the_law_by_body_day_and_matter() -> None:
    early = TOY_LAW.with_changes(
        id="example.toy.2020",
        based_on=None,
        in_force_from=date(2020, 1, 1),
        in_force_until=date(2025, 12, 31),
    )
    late = TOY_LAW.with_changes(
        id="example.toy.2026.dated", based_on=None, in_force_from=date(2026, 1, 1)
    )
    registry = LawRegistry([early, late])
    assert registry.get_in_force("example.council", date(2024, 5, 1), matter="election") is early
    assert registry.get_in_force("example.council", date(2026, 5, 1), matter="election") is late
    with pytest.raises(LawError, match="no law on record for 'election'"):
        registry.get_in_force("example.council", date(2019, 1, 1), matter="election")
    with pytest.raises(LawError, match="several laws"):
        LawRegistry([early, TOY_LAW]).get_in_force(
            "example.council", date(2024, 5, 1), matter="election"
        )


def test_a_counterfactual_is_never_in_force() -> None:
    reform = TOY_LAW.with_changes(id="example.toy.2026.b", protocol=TOY_LAW.protocol)
    assert not reform.is_in_force(date(2026, 6, 1))


def test_ids_are_dotted_lower_case_keys() -> None:
    with pytest.raises(LawError, match="dotted lower-case key"):
        TOY_LAW.with_changes(id="Toy Law 2026")
