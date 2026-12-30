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

_ROWS_PER_COLUMN = 3
"""How much longer than deep a bench is."""

_COLUMNS_PER_ROW = 2
"""How much wider than deep a classroom is."""


_ARC_STEPS = 48
"""Of how many straight pieces half a turn in a line of a majority is made."""


@dataclass(frozen=True)
class Mark:
    """A line between two seats that follow each other, and where its label stands."""

    points: tuple[Point, ...]
    label: Point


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


def _cut_rings(
    before: Sequence[tuple[float, float]], after: Sequence[tuple[float, float]]
) -> list[tuple[float, float]]:
    """A line across the rings, from the inside out, that touches no seat.

    The seats of two rings do not stand behind each other, so the line has its own place on
    each: between the last seat before it and the first one after it, as near to one straight
    cut as they leave room. Between two rings it goes over to the next place.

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
    seats = [*before, *after]
    radii = sorted({at for _, at in seats})
    size = min(_LARGEST_SEAT, _SEAT * (1 - _INNER) / len(radii))
    straight = (before[-1][0] + after[0][0]) / 2
    corners: list[tuple[float, float]] = []
    for place, ring in enumerate(radii):
        # where a ring has no seat on one side, half a seat's room beside its last one
        room = (size / _SEAT) / ring
        last = max((turn for turn, at in before if at == ring), default=None)
        first = min((turn for turn, at in after if at == ring), default=None)
        if last is None:
            last = min(turn for turn, at in after if at == ring) - room
        if first is None:
            first = last + room
        # near the straight cut, but at least half a seat's room from the next seat
        away = min(first - last, 1.1 * (size / _SEAT) / ring) / 2
        turn = max(last + away, min(first - away, straight))
        inner = (radii[place - 1] + ring) / 2 if place else ring - size
        outer = (ring + radii[place + 1]) / 2 if place + 1 < len(radii) else ring + size / 2
        if corners:
            # over to the next place along the ring, since a straight way would cut the bend
            begin = corners[-1][0]
            parts = math.ceil(abs(turn - begin) / math.pi * _ARC_STEPS)
            corners += [(begin + (turn - begin) * part / parts, inner) for part in range(1, parts)]
        corners += [(turn, inner), (turn, outer)]
    return corners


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
        begin, floor = inwards[-1]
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
    longest = max(first, seats - first, 1)
    columns = max(1, round(math.sqrt(longest / _ROWS_PER_COLUMN)))
    aisle = max(3.0, 1.4 * columns)
    # in seats first, then in units of half the width
    unit = 2 / (2 * columns + aisle - (1 - _SEAT))
    unit = min(unit, _LARGEST_SEAT / _SEAT)
    inner = aisle / 2 * unit

    def place(count: int, side: int) -> list[Point]:
        # from the chair away, the front bench first
        return [
            (side * (inner + (seat % columns + 0.5) * unit), (seat // columns) * unit)
            for seat in range(count)
        ]

    centres = (*place(first, -1), *reversed(place(seats - first, 1)))
    height = math.ceil(longest / columns) * unit
    outer = inner + columns * unit
    top = (0.0, height - unit / 2)

    def cut(number: int) -> Mark:
        here, there = centres[number - 1], centres[number]
        if here[0] < 0 < there[0]:  # the aisle itself
            # above the number of seats, which stands in the middle of it
            return Mark(((0.0, 0.7 * height), top), top)
        return Mark(_cut_bench(here, there, unit, inner, outer), top)

    columns_used = sorted({x for x, _ in centres})
    # as long as the seats on each side, also where the last row is not full
    middle, foot = (inner + outer) / 2, -_SEAT * unit / 2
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
        hub=(0.0, (height - unit) / 2),
        hub_radius=inner,
        cut=cut,
    )


def compute_classroom(seats: int) -> SeatLayout:
    """Straight rows that all face the chair."""
    _check_seats(seats)
    columns = max(1, math.ceil(math.sqrt(_COLUMNS_PER_ROW * seats)))
    rows = max(1, math.ceil(seats / columns))
    unit = min(2 / (columns - (1 - _SEAT)), _LARGEST_SEAT / _SEAT)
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
    )


SEATING_PLANS: Mapping[str, SeatingPlan] = {
    "semicircle": compute_semicircle,
    "horseshoe": compute_horseshoe,
    "circle": compute_circle,
    "opposing_benches": compute_opposing_benches,
    "classroom": compute_classroom,
}
"""The plans by name."""
