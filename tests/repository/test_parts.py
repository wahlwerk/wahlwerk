"""Every part of the engine works by itself: ``examples/parts.py`` runs and is right."""

from __future__ import annotations

import runpy
from datetime import date
from pathlib import Path
from typing import Any

import pytest


@pytest.fixture(scope="module")
def parts() -> dict[str, Any]:
    return runpy.run_path(str(Path(__file__).parents[2] / "examples" / "parts.py"))


def test_seats_a_vote_and_a_successor_without_a_law(parts: dict[str, Any]) -> None:
    assert parts["SEATS"] == {"red": 5, "blue": 4, "green": 1}
    # four yes and three no: a majority of the votes cast, not of the ten members
    reached = {of: decision.is_reached for of, decision in parts["DECISIONS"].items()}
    assert reached == {"votes_without_abstentions": True, "members": False}
    chamber = parts["TIMELINE"].get_state(date(2026, 3, 9)).chamber
    assert chamber.get_mandate("blue-2").holder == "Zoe"
