"""Where the seats of a chamber stand: the five common seating plans, and any other one.

A plan is a function from a number of seats to a :class:`SeatLayout`. The five common
ones are in :data:`SEATING_PLANS`. Another one is handed to the drawing
as a function of the same kind; nothing else has to change.

Every plan puts the seats in one order, from the left of the chair to its right, so that the
parties stand beside each other. Geometry is in unit coordinates: the plan is 2 wide, ``x``
is 0 in the middle, ``y`` points up, and the chair is at the bottom.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from wahlwerk.errors import InputError

__all__ = [
    "SEATING_PLANS",
    "Frame",
    "Mark",
    "Point",
    "SeatLayout",
    "SeatingPlan",
    "compute_circle",
    "compute_classroom",
    "compute_horseshoe",
    "compute_opposing_benches",
    "compute_semicircle",
]

Point = tuple[float, float]
"""A place: ``x`` to the right, ``y`` up."""

Guide = tuple[tuple[float, float, float], ...]
"""A line behind the seats as ``(x, y, radius)``. A radius of 0 is a straight line to the point,
any other one an arc that turns with the clock."""

_INNER = 0.4
"""Radius of the innermost ring, as a fraction of the outer one."""

_SEAT = 0.8
"""Diameter of a seat, as a fraction of the distance to the next one."""

_LARGEST_SEAT = 0.25
"""The largest diameter of a seat, so that a council of three is not drawn as three plates."""

_LEG = 1.0
"""Length of the straight part of a horseshoe, in radii."""

_AISLE = 0.76
"""Width of the aisle between two benches, as a fraction of half the width of the chamber."""

_LARGEST_SIDE = 2, 3
"""Up to this share of all seats on one bench the seats of opposing benches keep their size."""

_COLUMNS_PER_ROW = 2
"""How much wider than deep a classroom is."""

_LANDSCAPE = 1.06
"""Height of a semicircle and of opposing benches, as a fraction of half the width. Both have
the same, so that chambers of different countries stand side by side on one floor."""


_ARC_STEPS = 48
"""Of how many straight pieces half a turn in a line of a majority is made."""


@dataclass(frozen=True)
class Mark:
    """A line between two seats that follow each other, and where its label stands."""

    points: tuple[Point, ...]
    label: Point


@dataclass(frozen=True)
class Frame:
    """The room a plan takes and where its number of seats stands, in the units of the plan.

    Measured by half the width all four are the same for every number of seats. So nothing but
    the seats changes from one drawing of a plan to the next.

    Attributes
    ----------
    half_width : float
        From the middle to the side.
    floor : float
        The lowest ``y``.
    height : float
        From the floor to the top.
    number_base : float
        How far above the floor the number of seats stands.
    number_size : float
        The size of its letters.
    """

    half_width: float
    floor: float
    height: float
    number_base: float
    number_size: float


def _make_frame(
    half_width: float, floor: float, *, height: float, base: float = 0.1, size: float = 0.24
) -> Frame:
    """A frame from shares of half the width."""
    return Frame(half_width, floor, height * half_width, base * half_width, size * half_width)


@dataclass(frozen=True)
class SeatLayout:
    """The places of all seats, and what a drawing needs to know around them.

    Attributes
    ----------
    centres : tuple of Point
        The seats in their order, from the left of the chair to its right.
    seat_radius : float
        The radius of a seat.
    guides : tuple of Guide
        The rows, as lines behind the seats.
    hub : Point
        The middle of the free floor, where the number of seats is written.
    hub_radius : float
        How much room there is around it.
    cut : callable
        ``cut(n)`` is the line between seat ``n`` and the next one, counted from 1.
    is_round : bool
        Whether the seats close a ring, so that there is no side for the chair.
    bands : tuple of Guide
        The middle line of all rows together, in the order of the seats, for a drawing without
        single seats. Each side of an aisle has one of its own.
    band_depth : float
        How deep all rows are together.
    frame : Frame, optional
        The room of the drawing. Without one it is as large as the seats need, and the number
        stands on the hub.
    """

    centres: tuple[Point, ...]
    seat_radius: float
    guides: tuple[Guide, ...]
    hub: Point
    hub_radius: float
    cut: Callable[[int], Mark]
    is_round: bool = False
    bands: tuple[Guide, ...] = ()
    band_depth: float = 0.0
    frame: Frame | None = None


SeatingPlan = Callable[[int], SeatLayout]
"""Places a number of seats."""


def _check_seats(seats: int) -> None:
    if type(seats) is not int or seats < 0:
        raise InputError(f"the seats must be a whole number, not negative, got {seats!r}")


# ===========================================================
# Rings: semicircle, horseshoe, circle
# ===========================================================
def _compute_radii(rings: int) -> list[float]:
    """Radii of the rings, the innermost first; the outermost is 1."""
    spacing = (1 - _INNER) / rings
    return [1 - (rings - 1 - ring) * spacing for ring in range(rings)]


def _compute_capacities(rings: int, turn: float) -> list[int]:
    """How many seats fit on each ring over an angle of ``turn``, one spacing apart."""
    spacing = (1 - _INNER) / rings
    is_open = turn < 2 * math.pi  # an open ring has a seat at both ends
    return [int(turn * radius / spacing) + is_open for radius in _compute_radii(rings)]


def _compute_band(radii: Sequence[float], radius: float) -> tuple[float, float]:
    """The middle of all rings, and how deep they are together."""
    return (radii[0] + radii[-1]) / 2, radii[-1] - radii[0] + 2 * radius


def _spread(capacities: Sequence[int], seats: int) -> list[int]:
    """Seats per ring in proportion to its capacity, by largest remainder.

    In whole numbers throughout, so that the layout is the same on every machine. Equal
    remainders go to the outer ring.
    """
    total = sum(capacities)
    counts = [room * seats // total for room in capacities]
    order = sorted(
        range(len(capacities)), key=lambda ring: (-(capacities[ring] * seats % total), -ring)
    )
    for ring in order[: seats - sum(counts)]:
        counts[ring] += 1
    return counts


def _compute_rings(seats: int, turn: float, rows: int = 0) -> int:
    """The fewest rings that hold all seats. ``rows`` is 1 where each ring has two legs."""
    rings = 1
    while sum(_compute_capacities(rings, turn)) + rows * _compute_rows(rings) * 2 * rings < seats:
        rings += 1
    return rings


def _compute_rows(rings: int) -> int:
    """How many rows the leg of a horseshoe has at most."""
    return round(_LEG * rings / (1 - _INNER))


def _place_arc(counts: Sequence[int]) -> list[tuple[float, float]]:
    """Angle and radius of each seat on a half circle, from left to right."""
    placed = []
    for radius, count in zip(_compute_radii(len(counts)), counts, strict=True):
        for seat in range(count):
            angle = math.pi / 2 if count == 1 else math.pi * (1 - seat / (count - 1))
            placed.append((angle, radius))
    return sorted(placed, key=lambda its: (-its[0], its[1]))


def _get_distance(point: Point, start: Point, end: Point) -> float:
    """From a point to a straight piece of a line."""
    way = end[0] - start[0], end[1] - start[1]
    length = way[0] ** 2 + way[1] ** 2
    if not length:
        return math.dist(point, start)
    part = ((point[0] - start[0]) * way[0] + (point[1] - start[1]) * way[1]) / length
    part = max(0.0, min(1.0, part))
    return math.dist(point, (start[0] + part * way[0], start[1] + part * way[1]))


@dataclass(frozen=True)
class _Gap:
    """The free room in a ring between the last seat before a line and the first one after it.

    All turns are counted from the straight cut. ``half`` is how far the line can leave the
    middle and still keep its distance from both seats.
    """

    ring: float
    last: float
    first: float
    half: float

    def get_corner(self, share: float) -> Point:
        """A place in the gap, from -1 to 1 with the middle at 0."""
        turn = (self.last + self.first) / 2 + share * self.half
        return self.ring * math.sin(turn), self.ring * math.cos(turn)

    def is_passed(self, start: Point, end: Point, distance: float) -> bool:
        """Whether a straight piece runs through the gap and keeps its distance."""
        # where the piece meets the ring, near enough: its radius grows evenly
        inner, outer = math.hypot(*start), math.hypot(*end)
        part = (self.ring - inner) / (outer - inner)
        x, y = (start[at] + part * (end[at] - start[at]) for at in (0, 1))
        if not self.last < math.atan2(x, y) < self.first:
            return False
        return all(
            _get_distance((self.ring * math.sin(turn), self.ring * math.cos(turn)), start, end)
            >= distance
            for turn in (self.last, self.first)
        )


def _pass_between(one: _Gap, other: _Gap, distance: float) -> list[Point]:
    """The corners on the way from the middle of a gap to that of the next, between two rings.

    The line leaves each ring straight and runs slanted between the two seats that face each
    other. Where the next gap lies too far aside for that, it follows the rings halfway between
    them.
    """
    begin, end = ((its.last + its.first) / 2 for its in (one, other))

    def place(turn: float, ring: float) -> Point:
        return ring * math.sin(turn), ring * math.cos(turn)

    seats = [place(turn, its.ring) for its in (one, other) for turn in (its.last, its.first)]
    # as steep as the seats allow, so that it looks like a bend and not like a step
    for part in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45):
        away = part * (other.ring - one.ring)
        slanted = [place(begin, one.ring + away), place(end, other.ring - away)]
        if all(_get_distance(seat, *slanted) >= 0.94 * distance for seat in seats):
            return slanted
    parts = max(1, math.ceil(abs(end - begin) / 0.1))
    halfway = (one.ring + other.ring) / 2
    return [place(begin + (end - begin) * part / parts, halfway) for part in range(parts + 1)]


def _drop_flat_corners(corners: Sequence[Point], limit: float) -> list[Point]:
    """The line without the corners at which it hardly bends.

    A corner goes when it lies nearer than `limit` to the straight line between its neighbours.
    The flattest one goes first, and the two ends stay.
    """
    kept = list(corners)
    while len(kept) > 2:
        bends = [
            _get_distance(kept[at], kept[at - 1], kept[at + 1]) for at in range(1, len(kept) - 1)
        ]
        flattest = min(range(len(bends)), key=bends.__getitem__)
        if bends[flattest] >= limit:
            break
        del kept[flattest + 1]
    return kept


def _find_line(gaps: Sequence[_Gap], distance: float) -> list[Point]:
    """The line through all gaps with the fewest bends, near the middle of each gap.

    Every way from gap to gap is tried, straight through as many of them as it can. A bend costs
    1, and leaving the middle of a gap up to 0.6.
    """
    shares = (0.0, -0.5, 0.5, -1.0, 1.0)
    # the best way to each place: its cost, and the corners up to there
    ways: list[list[tuple[float, list[Point]]]] = []
    for at, gap in enumerate(gaps):
        here: list[tuple[float, list[Point]]] = []
        for share in shares:
            corner = gap.get_corner(share)
            aside = 0.6 * share**2
            found = [] if at else [(aside, [corner])]
            for since in range(at):
                for cost, corners in ways[since]:
                    if all(
                        its.is_passed(corners[-1], corner, distance) for its in gaps[since : at + 1]
                    ):
                        found.append((cost + 1 + aside, [*corners, corner]))
            if at and not share:
                # where the next gap lies half a seat aside, the line turns between the two rings
                # and runs across the middle between the two seats that face each other
                cost, corners = ways[at - 1][0]
                found.append(
                    (cost + 3, [*corners, *_pass_between(gaps[at - 1], gap, distance), corner])
                )
            if found:
                here.append(min(found, key=lambda its: its[0]))
        ways.append(here)
    return min(ways[-1], key=lambda its: its[0])[1]


def _cut_rings(
    before: Sequence[tuple[float, float]], after: Sequence[tuple[float, float]]
) -> list[tuple[float, float]]:
    """A line across the rings, from the inside out, that touches no seat.

    The seats of two rings do not stand behind each other, so the gap between the last seat
    before the line and the first one after it lies elsewhere on each ring. The line goes through
    all these gaps with as few bends as it can.

    Parameters
    ----------
    before, after : sequence of (float, float)
        Turn and radius of the seats on each side, in the order of the seats, which is that
        of the turn.

    Returns
    -------
    list of (float, float)
        Turn and radius of the corners of the line.
    """
    radii = sorted({at for _, at in (*before, *after)})
    size = min(_LARGEST_SEAT, _SEAT * (1 - _INNER) / len(radii))
    distance = 1.15 * size / 2
    straight = (before[-1][0] + after[0][0]) / 2
    gaps = []
    for ring in radii:
        # where a ring has no seat on one side, the gap reaches a seat beyond the straight cut
        room = size / _SEAT / ring
        last = max((turn for turn, at in before if at == ring), default=None)
        first = min((turn for turn, at in after if at == ring), default=None)
        if last is None:
            last = min(straight, min(turn for turn, at in after if at == ring)) - room
        if first is None:
            first = max(straight, last) + room
        half = max(0.0, (first - last) / 2 - distance / ring)
        gaps.append(_Gap(ring, last - straight, first - straight, half))
    corners = _find_line(gaps, distance)
    # on beyond the first and the last ring
    if len(corners) == 1:
        (x, y) = corners[0]
        corners = [(x * part, y * part) for part in (1 - 0.01, 1 + 0.01)]
    ends = []
    for (x, y), (other_x, other_y), length, gap in (
        (corners[0], corners[1], -size, gaps[0]),
        (corners[-1], corners[-2], size / 2, gaps[-1]),
    ):
        away = abs(length) / math.dist((x, y), (other_x, other_y))
        end = x + away * (x - other_x), y + away * (y - other_y)
        seats = [
            (gap.ring * math.sin(turn), gap.ring * math.cos(turn)) for turn in (gap.last, gap.first)
        ]
        if any(_get_distance(seat, (x, y), end) < distance for seat in seats):
            # no room to go on slanted
            part = 1 + length / gap.ring
            end = x * part, y * part
        ends.append(end)
    line = _drop_flat_corners([ends[0], *corners, ends[1]], 0.12 * distance)
    return [(straight + math.atan2(x, y), math.hypot(x, y)) for x, y in line]


def _mark_arc(placed: Sequence[tuple[float, float]], number: int, lift: float = 0.0) -> Mark:
    """The line behind a seat of a half circle, whose seats are given by angle and radius.

    Its label stands at its end, or on top: far down on a side there is no room beside the seats.
    """
    turned = [(-angle, at) for angle, at in placed]
    points = tuple(
        (at * math.cos(turn), -at * math.sin(turn) + lift)
        for turn, at in _cut_rings(turned[:number], turned[number:])
    )
    x, y = points[-1]
    is_high = y - lift > 0.9 * math.hypot(x, y - lift)
    return Mark(points, points[-1] if is_high else (0.0, max(at for _, at in placed) + lift))


def compute_semicircle(seats: int) -> SeatLayout:
    """Half rings around the chair."""
    _check_seats(seats)
    rings = _compute_rings(seats, math.pi)
    spacing = (1 - _INNER) / rings
    placed = _place_arc(_spread(_compute_capacities(rings, math.pi), seats))
    radius = min(_SEAT * spacing, _LARGEST_SEAT) / 2

    def cut(number: int) -> Mark:
        return _mark_arc(placed, number)

    radii = sorted({at for _, at in placed}) or [1.0]
    middle, depth = _compute_band(radii, radius)
    return SeatLayout(
        bands=(((-middle, 0.0, 0.0), (middle, 0.0, middle)),),
        band_depth=depth,
        centres=tuple((at * math.cos(angle), at * math.sin(angle)) for angle, at in placed),
        seat_radius=radius,
        guides=tuple(((-at, 0.0, 0.0), (at, 0.0, at)) for at in radii),
        hub=(0.0, 0.0),
        hub_radius=radii[0] - radius,
        cut=cut,
        # a council with large seats is a little narrower, to be no higher than the others
        frame=_make_frame(
            max(1 + radius, (1 + 2 * radius) / _LANDSCAPE), -radius, height=_LANDSCAPE
        ),
    )


def compute_horseshoe(seats: int) -> SeatLayout:
    """Half rings with straight legs towards the chair."""
    _check_seats(seats)
    rings = _compute_rings(seats, math.pi, rows=1)
    spacing = (1 - _INNER) / rings
    room = _compute_capacities(rings, math.pi)
    # the legs get their part of the seats in full rows, the arc the rest
    most = _compute_rows(rings)
    rows = round(most * seats / (sum(room) + 2 * rings * most))
    while seats - 2 * rings * rows > sum(room):
        rows += 1
    while 2 * rings * rows > seats:
        rows -= 1
    arc = _place_arc(_spread(room, seats - 2 * rings * rows))
    radii = _compute_radii(rings)
    radius = min(_SEAT * spacing, _LARGEST_SEAT) / 2
    lift = rows * spacing  # the height at which the arc begins
    leg = [(row * spacing, at) for row in range(rows) for at in radii]
    left = [(-at, height) for height, at in leg]
    right = [(at, height) for height, at in reversed(leg)]
    # from the left of the chair up, around, and down again
    centres = (
        *left,
        *((at * math.cos(angle), at * math.sin(angle) + lift) for angle, at in arc),
        *right,
    )
    inner, outer = radii[0] - 2 * radius, 1 + radius
    top = (0.0, outer + lift)

    def cut(number: int) -> Mark:
        first, last = len(left), len(left) + len(arc)
        if first < number < last:
            return _mark_arc(arc, number - first, lift)
        here, there = centres[number - 1], centres[number]
        if not arc and here[0] < 0 < there[0]:  # a chamber of legs alone
            return Mark(((0.0, lift + inner), top), top)
        return Mark(_cut_bench(here, there, spacing, inner, outer), top)

    middle, depth = _compute_band(radii, radius)
    return SeatLayout(
        bands=(
            (
                (-middle, 0.0, 0.0),
                (-middle, lift, 0.0),
                (middle, lift, middle),
                (middle, 0.0, 0.0),
            ),
        ),
        band_depth=depth,
        centres=centres,
        seat_radius=radius,
        guides=tuple(
            ((-at, 0.0, 0.0), (-at, lift, 0.0), (at, lift, at), (at, 0.0, 0.0)) for at in radii
        ),
        hub=(0.0, lift / 2),
        hub_radius=radii[0] - radius,
        cut=cut,
        frame=_make_frame(
            max(1 + radius, (lift + 1 + 2 * radius) / 2.15), -radius, height=2.15, base=0.45
        ),
    )


def compute_circle(seats: int) -> SeatLayout:
    """Full rings, where nobody sits in front.

    The order begins at the bottom and goes round with the clock, so that the first and the
    last party are neighbours.
    """
    _check_seats(seats)
    turn = 2 * math.pi
    rings = _compute_rings(seats, turn)
    spacing = (1 - _INNER) / rings
    placed = []
    for at, count in zip(
        _compute_radii(rings), _spread(_compute_capacities(rings, turn), seats), strict=True
    ):
        placed += [(turn * (seat + 0.5) / count, at) for seat in range(count)]
    placed.sort()
    radius = min(_SEAT * spacing, _LARGEST_SEAT) / 2
    radii = sorted({at for _, at in placed}) or [1.0]

    def cut(number: int) -> Mark:
        # a ring has two borders: this one, and the place where the order begins. The line goes
        # in here, around the floor in front of the seats, and out again there
        inwards = _cut_rings(placed[:number], placed[number:])[::-1]
        begin, end = inwards[-1]
        floor = min(end, radii[0] - 2 * radius)
        parts = 2 * _ARC_STEPS
        around = [(begin * (1 - part / parts), floor) for part in range(1, parts + 1)]
        points = tuple(
            (-at * math.sin(angle), -at * math.cos(angle))
            for angle, at in (*inwards, *around, (0.0, 1 + radius))
        )
        x, y = points[0]
        return Mark(points, points[0] if y > 0.9 * math.hypot(x, y) else (0.0, 1 + radius))

    middle, depth = _compute_band(radii, radius)
    return SeatLayout(
        bands=(((0.0, -middle, 0.0), (0.0, middle, middle), (0.0, -middle, middle)),),
        band_depth=depth,
        centres=tuple((-at * math.sin(angle), -at * math.cos(angle)) for angle, at in placed),
        seat_radius=radius,
        guides=tuple(((-at, 0.0, 0.0), (at, 0.0, at), (-at, 0.0, at)) for at in radii),
        hub=(0.0, 0.0),
        hub_radius=radii[0] - radius,
        cut=cut,
        is_round=True,
        frame=_make_frame(1 + radius, -1 - radius, height=2.0, base=0.93),
    )


# ===========================================================
# Rows: opposing benches, classroom
# ===========================================================
def _cut_rows(
    here: Point,
    there: Point,
    spacing: float,
    *,
    start: float,
    end: float,
    forward: int,
    is_upright: bool = True,
) -> tuple[Point, ...]:
    """A line across rows of seats, with a step where it runs through the middle of a row.

    A row begins at ``start`` and ends at ``end``, and the next one lies ``forward`` of it, by 1
    or -1. ``is_upright`` says that the rows follow each other in ``y``, as on a bench; in a
    classroom, whose order goes by columns, they do so in ``x``.
    """
    along, across = (1, 0) if is_upright else (0, 1)
    if abs(here[along] - there[along]) > spacing / 2:
        middle = (here[along] + there[along]) / 2
        line = [(middle, start), (middle, end)]
    else:
        # the seats of the row up to `here` lie behind the line, the others before it
        step = (here[across] + there[across]) / 2
        past = here[along] + forward * spacing / 2
        short = here[along] - forward * spacing / 2
        line = [(past, start), (past, step), (short, step), (short, end)]
    return tuple((place, at) if is_upright else (at, place) for at, place in line)


def _cut_bench(
    here: Point, there: Point, spacing: float, inner: float, outer: float
) -> tuple[Point, ...]:
    """A line across a bench: up on the left with the front first, down on the right."""
    if here[0] < 0:
        return _cut_rows(here, there, spacing, start=-inner, end=-outer, forward=1)
    return _cut_rows(here, there, spacing, start=outer, end=inner, forward=-1)


def compute_opposing_benches(seats: int, left: int | None = None) -> SeatLayout:
    """Two blocks that face each other across an aisle.

    Parameters
    ----------
    seats : int
        All seats.
    left : int, optional
        How many of them stand on the left of the chair, such as those of a government. By
        default one half, and the odd one more.
    """
    _check_seats(seats)
    first = (seats + 1) // 2 if left is None else left
    if not 0 <= first <= seats:
        raise InputError(f"the left side has between 0 and {seats} seats, got {left}")
    # The seats are as large as the room of a bench allows. They keep their size as long as no
    # side has more than two thirds, so that another government moves people, not the chamber.
    share, whole = _LARGEST_SIDE
    longest = max(first, seats - first, math.ceil(share * seats / whole), 1)
    space = 1 - _SEAT  # between two seats, in units
    columns = 0
    rows = 0
    unit = 0.0
    while columns * rows < longest:
        columns += 1
        unit = min((1 - _AISLE / 2) / (columns - space), _LARGEST_SEAT / _SEAT)
        rows = math.floor(_LANDSCAPE / unit + space)
    inner = (_AISLE - space * unit) / 2

    def place(count: int, side: int) -> list[Point]:
        # from the chair away, the front bench first
        return [
            (side * (inner + (seat % columns + 0.5) * unit), (seat // columns) * unit)
            for seat in range(count)
        ]

    centres = (*place(first, -1), *reversed(place(seats - first, 1)))
    outer = inner + columns * unit
    foot = -_SEAT * unit / 2
    top = (0.0, foot + _LANDSCAPE)

    def cut(number: int) -> Mark:
        here, there = centres[number - 1], centres[number]
        if here[0] < 0 < there[0]:  # the aisle itself
            # above the number of seats, which stands in the middle of it
            return Mark(((0.0, 0.5 * _LANDSCAPE), top), top)
        return Mark(_cut_bench(here, there, unit, inner, outer), top)

    columns_used = sorted({x for x, _ in centres})
    # as long as the seats on each side, also where the last row is not full
    middle = (inner + outer) / 2
    ends = [foot + count / columns * unit for count in (first, seats - first)]
    return SeatLayout(
        bands=(
            ((-middle, foot, 0.0), (-middle, ends[0], 0.0)),
            ((middle, ends[1], 0.0), (middle, foot, 0.0)),
        ),
        band_depth=(columns - (1 - _SEAT)) * unit,
        centres=centres,
        seat_radius=_SEAT * unit / 2,
        guides=tuple(
            (
                (x, 0.0, 0.0),
                (x, max(y for other, y in centres if other == x), 0.0),
            )
            for x in columns_used
        ),
        hub=(0.0, foot + _LANDSCAPE / 2),
        hub_radius=inner,
        cut=cut,
        frame=_make_frame(1.0, foot, height=_LANDSCAPE),
    )


def compute_classroom(seats: int) -> SeatLayout:
    """Straight rows that all face the chair."""
    _check_seats(seats)
    deepest = 1.15  # all rows together
    columns = max(1, math.ceil(math.sqrt(_COLUMNS_PER_ROW * seats)))
    while True:
        rows = max(1, math.ceil(seats / columns))
        unit = min(2 / (columns - (1 - _SEAT)), _LARGEST_SEAT / _SEAT)
        if rows * unit <= deepest:
            break
        columns += 1
    # the last row stands in the middle where it is not full
    short = rows * columns - seats
    lacks = {*range((short + 1) // 2), *range(columns - short // 2, columns)}
    front = 0.75  # the floor between the first row and the chair
    centres = tuple(
        ((column - (columns - 1) / 2) * unit, front + (row + 0.5) * unit)
        for column in range(columns)
        for row in range(rows - (column in lacks))
    )
    top = front + rows * unit

    def cut(number: int) -> Mark:
        points = _cut_rows(
            centres[number - 1],
            centres[number],
            unit,
            start=front,
            end=top,
            forward=1,
            is_upright=False,
        )
        return Mark(points, points[-1])

    half = (columns - (1 - _SEAT)) / 2 * unit
    return SeatLayout(
        bands=(((-half, (front + top) / 2, 0.0), (half, (front + top) / 2, 0.0)),),
        band_depth=(rows - (1 - _SEAT)) * unit,
        centres=centres,
        seat_radius=_SEAT * unit / 2,
        guides=tuple(
            ((min(row), y, 0.0), (max(row), y, 0.0))
            for y in sorted({y for _, y in centres})
            for row in [[x for x, other in centres if other == y]]
        ),
        hub=(0.0, front / 2),
        hub_radius=front / 2,
        cut=cut,
        frame=_make_frame(1.0, 0.0, height=front + deepest, base=0.33),
    )


SEATING_PLANS: Mapping[str, SeatingPlan] = {
    "semicircle": compute_semicircle,
    "horseshoe": compute_horseshoe,
    "circle": compute_circle,
    "opposing_benches": compute_opposing_benches,
    "classroom": compute_classroom,
}
"""The plans by name."""
