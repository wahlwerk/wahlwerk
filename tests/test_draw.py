"""A chamber is drawn with one circle per seat, and a drawing decides nothing."""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from itertools import pairwise
from pathlib import Path

import pytest

from wahlwerk.draw import compute_seat_layout, draw_chamber, draw_chamber_card
from wahlwerk.errors import InputError
from wahlwerk.model import Chamber, Mandate
from wahlwerk.systems.de import PARTY_COLORS

SEATS: dict[str | None, int] = {"b": 30, "a": 20, "c": 1, None: 2, "d": 0}
COLORS: dict[str, str | tuple[str, str]] = {"a": ("#111111", "#eeeeee"), "b": "#222222"}


@pytest.mark.parametrize("seats", [0, 1, 2, 5, 31, 83, 97, 630])
def test_the_layout_places_every_seat_once_and_none_on_another(seats: int) -> None:
    centres, radius = compute_seat_layout(seats)
    assert len(set(centres)) == seats
    assert all(y >= -1e-9 and math.hypot(x, y) <= 1 + 1e-9 for x, y in centres)
    angles = [math.atan2(y, x) for x, y in centres]
    assert all(a >= b - 1e-9 for a, b in pairwise(angles))  # from left to right
    gaps = [math.dist(a, b) for i, a in enumerate(centres) for b in centres[i + 1 :]]
    assert not gaps or min(gaps) >= 2 * radius


def test_the_parties_come_in_the_order_of_the_colours() -> None:
    svg = draw_chamber(SEATS, colors=COLORS)
    assert svg.count("<circle") == 53
    places = [svg.index(f"<title>{party}: ") for party in ("a", "b", "c", "no party")]
    assert places == sorted(places)
    assert "<title>d: " not in svg  # no seat, not drawn
    assert "#111111" in svg and "#eeeeee" in svg and "#222222" in svg


def test_a_chamber_is_drawn_as_its_seats_per_party() -> None:
    chamber = Chamber((Mandate("u1", "a", "u1"), Mandate("u2", None, "u2")))
    assert draw_chamber(chamber) == draw_chamber({"a": 1, None: 1})


def test_a_majority_is_marked_only_when_asked_for() -> None:
    assert "majority" not in draw_chamber(SEATS)
    assert ">majority 27</text>" in draw_chamber(SEATS, majority=27)
    with pytest.raises(InputError, match="between 1 and 52 of 53 seats, got 60"):
        draw_chamber(SEATS, majority=60)


def test_a_saved_drawing_carries_plain_colours(tmp_path: Path) -> None:
    path = draw_chamber(SEATS, colors=COLORS).save(tmp_path, "chamber")
    text = path.read_text(encoding="utf-8")
    ET.fromstring(text.split("\n", 1)[1])
    assert "var(" not in text and "#eeeeee" not in text


def test_a_card_has_a_title_and_a_legend() -> None:
    card = draw_chamber_card(SEATS, title="A <council>", colors=COLORS)
    assert "A &lt;council&gt;" in card and card.count("<tr>") == 4
    assert card.count("<style>") == 1


def test_seats_are_whole_numbers() -> None:
    with pytest.raises(InputError, match="the seats of 'a'"):
        draw_chamber({"a": -1})


def test_every_german_colour_is_a_pair() -> None:
    assert all(len(pair) == 2 for pair in PARTY_COLORS.values())
