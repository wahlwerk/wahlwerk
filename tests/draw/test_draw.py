"""A chamber is drawn with one circle per seat, and a drawing decides nothing."""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from dataclasses import replace
from itertools import pairwise
from pathlib import Path

import pytest

from wahlwerk.draw import (
    SEATING_PLANS,
    SeatLayout,
    compute_seat_layout,
    draw_chamber,
    draw_chamber_card,
)
from wahlwerk.draw.bands import compute_stretches
from wahlwerk.errors import InputError
from wahlwerk.model import Chamber, Mandate
from wahlwerk.systems.de import PARTY_COLORS

SEATS: dict[str | None, int] = {"b": 30, "a": 20, "c": 1, None: 2, "d": 0}
COLORS: dict[str, str | tuple[str, str]] = {"a": ("#111111", "#eeeeee"), "b": "#222222"}


NUMBERS = [0, 1, 2, 3, 5, 12, 31, 83, 97, 159, 360, 650]


@pytest.mark.parametrize("plan", SEATING_PLANS)
@pytest.mark.parametrize("seats", NUMBERS)
def test_a_plan_places_every_seat_once_and_none_on_another(plan: str, seats: int) -> None:
    layout = compute_seat_layout(seats, plan)
    centres, radius = layout.centres, layout.seat_radius
    assert len(set(centres)) == seats
    assert all(abs(x) <= 1 + 1e-9 for x, _ in centres)
    gaps = [math.dist(a, b) for i, a in enumerate(centres) for b in centres[i + 1 :]]
    assert not gaps or min(gaps) >= 2 * radius - 1e-9
    # the free floor is free
    room = layout.hub_radius - radius
    assert all(math.dist(layout.hub, its) >= room - 1e-9 for its in centres)


def test_a_semicircle_goes_from_left_to_right() -> None:
    angles = [math.atan2(y, x) for x, y in compute_seat_layout(97).centres]
    assert all(a >= b - 1e-9 for a, b in pairwise(angles))


@pytest.mark.parametrize("plan", ["opposing_benches", "classroom"])
@pytest.mark.parametrize("seats", [2, 12, 83, 97, 159])
def test_the_line_of_a_majority_parts_the_seats(plan: str, seats: int) -> None:
    layout = compute_seat_layout(seats, plan)
    along, across = (1, 0) if plan == "opposing_benches" else (0, 1)
    for number in range(1, seats):
        points = layout.cut(number).points
        for place, centre in enumerate(layout.centres, start=1):
            low, high = sorted((points[0][across], points[-1][across]))
            if not low <= centre[across] <= high:
                continue  # on the other side of the aisle, where the line does not run
            here = next(
                a[along]
                for a, b in pairwise(points)
                if a[along] == b[along]
                and min(a[across], b[across]) <= centre[across] <= max(a[across], b[across])
            )
            is_down = plan == "opposing_benches" and centre[0] > 0
            assert ((centre[along] < here) != is_down) == (place <= number)


def test_a_government_sits_opposite_the_others() -> None:
    svg = draw_chamber(SEATS, colors=COLORS, plan="opposing_benches", side_left=["b"])
    circles = re.findall(r'id="seat-(\w+)-\d+" cx="([\d.]+)"', svg)
    assert len(circles) == 53
    assert {party for party, x in circles if float(x) < 120} == {"b"}
    with pytest.raises(InputError, match="no seats for x"):
        draw_chamber(SEATS, plan="opposing_benches", side_left=["x"])


@pytest.mark.parametrize("plan", SEATING_PLANS)
def test_a_majority_sits_together_on_the_left(plan: str) -> None:
    svg = draw_chamber(SEATS, colors=COLORS, plan=plan, side_left=["b"], majority=27)
    parties = re.findall(r'<g id="party-(\w+)"', svg)
    assert parties == ["b", "a", "c", "unrecorded"]
    assert svg.count("<circle") == 53 and svg.count("<polyline") == 1


@pytest.mark.parametrize("plan", SEATING_PLANS)
@pytest.mark.parametrize("counts", [[1], [30, 20, 1, 2], [40, 1], [326, 324]])
def test_a_shape_gives_each_party_its_share_of_the_length(plan: str, counts: list[int]) -> None:
    layout = compute_seat_layout(sum(counts), plan)
    found = compute_stretches(layout.bands, layout.band_depth, counts)
    lengths = [sum(stretch.length for stretch in stretches) for stretches in found]
    assert lengths == pytest.approx([sum(lengths) * its / sum(counts) for its in counts])
    outlines = [stretch.outline for stretches in found for stretch in stretches]
    # it lies where the seats would be
    for x, y, _ in (point for outline in outlines for point in outline):
        assert abs(x) <= 1 + layout.seat_radius + 1e-9
        assert y <= max(at for _, at in layout.centres) + 2 * layout.seat_radius


@pytest.mark.parametrize("plan", SEATING_PLANS)
def test_a_shape_has_the_numbers_and_no_seats(plan: str) -> None:
    svg = draw_chamber(SEATS, colors=COLORS, plan=plan, has_seats=False, majority=27)
    assert "<circle" not in svg and svg.count("<polyline") == 1
    assert ">30</text>" in svg and ">20</text>" in svg
    assert ">1</text>" not in svg  # no room for it


def test_a_shape_needs_a_plan_with_bands() -> None:
    def compute_bare(seats: int) -> SeatLayout:
        return replace(compute_seat_layout(seats), bands=())

    with pytest.raises(InputError, match="no bands"):
        draw_chamber(SEATS, plan=compute_bare, has_seats=False)


def test_a_plan_of_ones_own_can_be_handed_in() -> None:
    def compute_row(seats: int) -> SeatLayout:
        layout = compute_seat_layout(seats)
        places = tuple((2 * seat / seats - 1, 0.5) for seat in range(seats))
        return replace(layout, centres=places, guides=())

    assert draw_chamber(SEATS, plan=compute_row).count("<circle") == 53
    with pytest.raises(InputError, match="1 places for 53 seats"):
        draw_chamber(SEATS, plan=lambda _: compute_row(1))
    with pytest.raises(InputError, match="no seating plan 'oval'; there are semicircle"):
        draw_chamber(SEATS, plan="oval")


def test_a_chair_is_drawn_where_there_is_a_front() -> None:
    assert draw_chamber(SEATS, has_chair=True).count("<rect") == 3
    assert "<rect" not in draw_chamber(SEATS, has_chair=True, plan="circle")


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
