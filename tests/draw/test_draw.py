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
from wahlwerk.draw.seating import Point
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


def _get_distance(point: Point, start: Point, end: Point) -> float:
    """From a point to a straight piece of a line."""
    (x, y), (ax, ay), (bx, by) = point, start, end
    length = math.dist(start, end) ** 2
    if not length:
        return math.dist(point, start)
    part = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / length
    part = max(0.0, min(1.0, part))
    return math.dist(point, (ax + part * (bx - ax), ay + part * (by - ay)))


def _is_crossed(a: Point, b: Point, c: Point, d: Point) -> bool:
    """Whether the way from a to b crosses that from c to d."""

    def turn(p: Point, q: Point, r: Point) -> bool:
        return (q[0] - p[0]) * (r[1] - p[1]) > (q[1] - p[1]) * (r[0] - p[0])

    return turn(a, b, c) != turn(a, b, d) and turn(c, d, a) != turn(c, d, b)


@pytest.mark.parametrize("plan", ["semicircle", "horseshoe", "circle"])
@pytest.mark.parametrize("seats", [2, 3, 5, 12, 31, 83, 97, 130, 159, 360, 650])
def test_the_line_of_a_majority_touches_no_seat_and_parts_each_ring(plan: str, seats: int) -> None:
    layout = compute_seat_layout(seats, plan)
    centres, radius = layout.centres, layout.seat_radius
    # the height at which the arc of a horseshoe begins
    floor = layout.guides[0][1][1] if plan == "horseshoe" else 0.0
    rings: dict[float, list[int]] = {}
    for place, (x, y) in enumerate(centres):
        # the seats in the legs of a horseshoe stand in the ring that they lead to
        away = math.hypot(x, max(y - floor, 0.0) if plan == "horseshoe" else y)
        rings.setdefault(round(away, 6), []).append(place)

    def follow(one: Point, other: Point) -> list[Point]:
        """The way from a seat to the next one along their ring, with the clock."""
        way = [one]
        ends = []
        for x, y in (one, other):
            # a leg goes straight up to where its ring begins to bend
            is_leg = plan == "horseshoe" and y < floor - 1e-9
            ends.append((x, floor) if is_leg else (x, y))
        turns = [(-math.pi / 2 - math.atan2(y - floor, x)) % (2 * math.pi) for x, y in ends]
        away = math.dist(ends[0], (0.0, floor))
        parts = max(1, math.ceil(abs(turns[1] - turns[0]) / 0.06))
        for part in range(parts + 1):
            at = turns[0] + (turns[1] - turns[0]) * part / parts
            way.append((-away * math.sin(at), floor - away * math.cos(at)))
        return [*way, other]

    numbers = range(1, seats) if seats < 40 else (1, 2, seats // 4, seats // 2 + 1, seats - 1)
    for number in numbers:
        pieces = list(pairwise(layout.cut(number).points))
        for centre in centres:
            nearest = min(_get_distance(centre, *piece) for piece in pieces)
            assert nearest > radius, (number, centre)
        for ring in rings.values():
            for one, other in pairwise(ring):
                way = list(pairwise(follow(centres[one], centres[other])))
                crossed = sum(_is_crossed(*step, *its) for step in way for its in pieces)
                assert crossed % 2 == (one < number <= other), (number, one, other)


SIZES: list[dict[str | None, int]] = [
    {"a": 4, "b": 3},
    {"a": 50, "b": 33},
    {"a": 98, "b": 61},
    {"a": 411, "b": 239},
]


def _get_fixed(svg: str) -> tuple[str, ...]:
    """What must stay where it is: the size of a drawing, its floor, and its number."""
    box = re.search(r'viewBox="([^"]+)"', svg)
    # a circle has no floor
    floor = re.search(r'<line class="structure"[^>]*>|</svg>', svg)
    number = re.search(r"<text[^>]*total[^>]*>", svg)
    assert box and floor and number
    return box[1], floor[0], number[0]


@pytest.mark.parametrize("plan", SEATING_PLANS)
def test_only_the_seats_change_from_one_drawing_to_the_next(plan: str) -> None:
    drawings = [
        str(draw_chamber(seats, plan=plan, side_left=left, majority=majority, has_words=False))
        for seats in SIZES
        for left in ((), ("a",), ("b",))
        for majority in (None, 1 + sum(seats.values()) // 2)
    ]
    assert len({_get_fixed(svg) for svg in drawings}) == 1


@pytest.mark.parametrize("plan", SEATING_PLANS)
def test_a_drawing_of_another_width_lies_exactly_on_the_first(plan: str) -> None:
    def measure(width: int) -> list[float]:
        svg = str(draw_chamber({"a": 60, "b": 40}, plan=plan, width=width, has_words=False))
        box = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg)
        total = re.search(r'total" x="([\d.]+)" y="([\d.]+)".*?font-size:([\d.]+)px', svg)
        assert box and total
        return [float(number) / width for number in (*box.groups(), *total.groups())]

    assert measure(440) == pytest.approx(measure(640), abs=1e-4)


def test_a_semicircle_and_opposing_benches_stand_on_one_floor() -> None:
    drawings = [
        str(draw_chamber({"a": 60, "b": 40}, plan=plan, has_words=False))
        for plan in ("semicircle", "opposing_benches")
    ]
    assert len({_get_fixed(svg) for svg in drawings}) == 1


@pytest.mark.parametrize("plan", ["semicircle", "horseshoe", "circle"])
@pytest.mark.parametrize("seats", [7, 83, 97, 147, 159, 204, 650])
def test_the_line_of_a_majority_follows_the_midlines_between_seats(plan: str, seats: int) -> None:
    layout = compute_seat_layout(seats, plan)
    number, radius = seats // 2 + 1, layout.seat_radius
    points = layout.cut(number).points
    # two midlines that are almost the same are drawn as one
    slack = radius / 2
    if plan == "circle":  # it goes on around the floor, and out again at the bottom
        inner = min(math.hypot(*seat) for seat in layout.centres)
        points = points[: next(n for n, at in enumerate(points) if math.hypot(*at) < inner)]
    for start, end in pairwise(points):
        middle = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
        before = min(math.dist(middle, seat) for seat in layout.centres[:number])
        after = min(math.dist(middle, seat) for seat in layout.centres[number:])
        assert before == pytest.approx(after, abs=slack)
    # at most into the midline and out of it again on every ring
    assert len(points) - 2 <= 2 * len(layout.guides)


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
    assert svg.count("<circle") == 53 and svg.count('class="dimension"') == 1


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
    assert "<circle" not in svg and svg.count('class="dimension"') == 1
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


def test_the_line_of_a_majority_is_longer_than_its_ends_and_round_at_its_corners() -> None:
    from wahlwerk.draw.chamber import _get_mark_path

    path = _get_mark_path([(0.0, 0.0), (10.0, 0.0), (10.0, 10.0)], reach=2.0, bend=3.0)
    assert path == "M-2 0 L7 0 Q10 0 10 3 L10 12"
    # a corner between short pieces is rounded by half the shorter one
    short = _get_mark_path([(0.0, 0.0), (2.0, 0.0), (2.0, 10.0)], reach=0.0, bend=3.0)
    assert short == "M0 0 L1 0 Q2 0 2 1 L2 10"
    with pytest.raises(InputError, match="two points"):
        _get_mark_path([(1.0, 1.0), (1.0, 1.0)], reach=1.0, bend=1.0)
