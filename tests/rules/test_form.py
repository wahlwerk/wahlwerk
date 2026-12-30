"""Forming a chamber, with and without seats from lists. The winners are invented."""

from __future__ import annotations

import pytest

from wahlwerk.engine import check_protocol, run_protocol
from wahlwerk.errors import MissingFactError
from wahlwerk.model import Chamber, UnitResult
from wahlwerk.rules import MANDATES_UNIT, SEATS_LIST, SIZE_MINIMUM, FormChamber

WINNERS = (
    UnitResult("north", "ann", "red", 40),
    UnitResult("south", "bob", None, 35),
)


def test_a_chamber_of_unit_seats_alone_needs_no_list_seats() -> None:
    step = FormChamber(has_list_seats=False)
    trace = run_protocol([step], {MANDATES_UNIT: WINNERS, SIZE_MINIMUM: 2})
    chamber = trace.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    assert [(m.id, m.party, m.won_in) for m in chamber.mandates] == [
        ("north", "red", "north"),
        ("south", None, "south"),
    ]


def test_list_seats_stand_behind_the_unit_seats() -> None:
    given = {MANDATES_UNIT: WINNERS, SEATS_LIST: {"red": 1}, SIZE_MINIMUM: 3}
    chamber = run_protocol([FormChamber()], given).get_fact("chamber")
    assert isinstance(chamber, Chamber)
    assert [m.id for m in chamber.mandates] == ["north", "south", "list.red.001"]


def test_with_list_seats_the_step_is_refused_where_none_were_worked_out() -> None:
    with pytest.raises(MissingFactError, match="seats_list"):
        check_protocol([FormChamber()], [MANDATES_UNIT, SIZE_MINIMUM])
