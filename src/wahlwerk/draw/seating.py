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
from itertools import pairwise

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

_FAR = 100.0
"""A length beyond every chamber, up to which a midline is drawn before it is cut."""

_SAME = 1e-9
"""Two numbers that differ by less are the same place."""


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
class _Floor:
    """Where the seats of rings stand: between two radii, above the height ``base``.

    The rings bend above the height ``lift``. Below it they are the legs of a horseshoe.
    """

    inner: float
    outer: float
    lift: float = 0.0
    base: float = -math.inf

    def get_away(self, point: Point) -> float:
        """How far a point is from the middle, along the rings."""
        return math.hypot(point[0], self._get_rise(point))

    def _get_rise(self, point: Point) -> float:
        # a full circle has no base and no legs
        rise = point[1] - self.lift
        return rise if self.base == -math.inf else max(rise, 0.0)

    def clip(self, start: Point, end: Point) -> list[tuple[Point, Point]]:
        """The parts of a straight piece that lie on the floor."""
        x, y = start[0], start[1] - self.lift
        dx, dy = end[0] - start[0], end[1] - start[1]
        parts = {0.0, 1.0}
        if dy:
            parts |= {-y / dy, (self.base - start[1]) / dy} - {-math.inf, math.inf}
        for radius in (self.inner, self.outer):
            if dx:
                parts |= {(side * radius - x) / dx for side in (-1, 1)}
            square, half = dx * dx + dy * dy, x * dx + y * dy
            root = half * half - square * (x * x + y * y - radius * radius)
            if square and root >= 0:
                parts |= {(-half + side * math.sqrt(root)) / square for side in (-1, 1)}
        ways = sorted(part for part in parts if 0 <= part <= 1)

        def at(part: float) -> Point:
            return start[0] + part * dx, start[1] + part * dy

        def is_inside(point: Point) -> bool:
            return self.inner < self.get_away(point) < self.outer and point[1] > self.base

        kept: list[tuple[float, float]] = []
        for begin, stop in pairwise(ways):
            if is_inside(at((begin + stop) / 2)):
                if kept and kept[-1][1] == begin:
                    begin = kept.pop()[0]
                kept.append((begin, stop))
        return [(at(begin), at(stop)) for begin, stop in kept]


def _get_midline(
    one: Point, other: Point, seats: Sequence[Point], reach: float
) -> tuple[Point, Point] | None:
    """The part of the midline between two seats at which no other seat is nearer than these two.

    It is followed up to ``reach`` from its middle.
    """
    x, y = (one[0] + other[0]) / 2, (one[1] + other[1]) / 2
    # along the midline, at a right angle to the way from seat to seat
    dx, dy = one[1] - other[1], other[0] - one[0]
    last = reach / math.hypot(dx, dy)
    first = -last
    for seat in seats:
        # nearer to `one` than to `seat`: slope * part <= room
        slope = 2 * (dx * (seat[0] - one[0]) + dy * (seat[1] - one[1]))
        room = (x - seat[0]) ** 2 + (y - seat[1]) ** 2 - (x - one[0]) ** 2 - (y - one[1]) ** 2
        if abs(slope) < _SAME:
            if room < -_SAME:
                return None
        elif slope > 0:
            last = min(last, room / slope)
        else:
            first = max(first, room / slope)
        if last - first < _SAME:
            return None
    return (x + first * dx, y + first * dy), (x + last * dx, y + last * dy)


def _join(pieces: Sequence[tuple[Point, Point]]) -> list[list[Point]]:
    """Put pieces that meet at their ends together to lines."""
    left = list(pieces)
    lines = []
    while left:
        line = list(left.pop())
        is_growing = True
        while is_growing:
            is_growing = False
            for at, (start, end) in enumerate(left):
                for here, there in ((start, end), (end, start)):
                    if math.dist(line[-1], here) < 10 * _SAME:
                        line.append(there)
                    elif math.dist(line[0], here) < 10 * _SAME:
                        line.insert(0, there)
                    else:
                        continue
                    is_growing = True
                    break
                if is_growing:
                    del left[at]
                    break
        lines.append(line)
    return lines


def _cross(one: tuple[Point, Point], other: tuple[Point, Point]) -> Point | None:
    """Where two straight lines meet, however far they have to be drawn on."""
    (ax, ay), (bx, by) = one
    (cx, cy), (dx, dy) = other
    turn = (bx - ax) * (dy - cy) - (by - ay) * (dx - cx)
    if abs(turn) < 1e-3 * math.dist(*one) * math.dist(*other):
        return None
    part = ((cx - ax) * (dy - cy) - (cy - ay) * (dx - cx)) / turn
    return ax + part * (bx - ax), ay + part * (by - ay)


def _drop_short_pieces(line: Sequence[Point], seats: Sequence[Point], radius: float) -> list[Point]:
    """The line without the midlines it does not need.

    Where the midlines before and after a piece meet without coming nearer to a seat than an
    eighth of its radius, the line turns from the one to the other there. So it has fewer turns,
    and every piece still lies on a midline. The shortest piece goes first. Two midlines that are
    almost the same become one.
    """
    room = 1.12 * radius

    def is_free(*corners: Point) -> bool:
        return all(
            _get_distance(seat, *piece) >= room for seat in seats for piece in pairwise(corners)
        )

    kept = list(line)
    is_shorter = True
    while is_shorter:
        is_shorter = False
        lengths = sorted((math.dist(kept[at], kept[at + 1]), at) for at in range(1, len(kept) - 2))
        for _, at in lengths:
            corner = _cross((kept[at - 1], kept[at]), (kept[at + 1], kept[at + 2]))
            if (
                corner is not None
                and math.dist(corner, kept[at]) < 4 * radius
                and is_free(kept[at - 1], corner, kept[at + 2])
            ):
                kept[at : at + 2] = [corner]
                is_shorter = True
                break
    for at in range(len(kept) - 2, 0, -1):
        start, corner, end = kept[at - 1 : at + 2]
        if _get_distance(corner, start, end) < radius / 4 and is_free(start, end):
            del kept[at]
    return kept


def _find_border(
    before: Sequence[Point], after: Sequence[Point], floor: _Floor, radius: float
) -> list[list[Point]]:
    """The line between two groups of seats, as far from the one as from the other.

    Every piece of it lies on the midline between two seats, one of each group. Where that
    midline meets the next one, the line turns into it.

    Parameters
    ----------
    before, after : sequence of Point
        The seats of each group.
    floor : _Floor
        Where the seats stand. The line ends at its edge.
    radius : float
        The radius of a seat.

    Returns
    -------
    list of list of Point
        The line, from the inside out, or its parts where it runs in several.
    """
    # in a chamber of many seats only near ones share a midline
    spacing = 2 * radius / _SEAT
    reach = 2.2 * spacing if len(before) + len(after) > 100 else _FAR
    pieces = []
    for one in before:
        facing = [seat for seat in after if math.dist(one, seat) < reach]
        if not facing:
            continue
        around = [
            seat for seat in (*before, *after) if seat != one and math.dist(one, seat) < reach
        ]
        for other in facing:
            piece = _get_midline(one, other, [seat for seat in around if seat != other], reach)
            if piece:
                pieces += floor.clip(*piece)
    lines = []
    for line in _join(pieces):
        if floor.get_away(line[0]) > floor.get_away(line[-1]):
            line.reverse()
        near = [
            seat
            for seat in (*before, *after)
            if min(math.dist(seat, at) for at in line) < 8 * radius
        ]
        lines.append(_drop_short_pieces(line, near, radius))
    return lines


def _mark_arc(centres: Sequence[Point], number: int, floor: _Floor, radius: float) -> Mark:
    """The line behind a seat of a chamber of half rings.

    Its label stands at its end, or on top: far down on a side there is no room beside the seats.
    """
    (points,) = _find_border(centres[:number], centres[number:], floor, radius)
    x, y = points[-1][0], points[-1][1] - floor.lift
    is_high = y > 0.9 * math.hypot(x, y)
    return Mark(tuple(points), points[-1] if is_high else (0.0, floor.outer + floor.lift))


def compute_semicircle(seats: int) -> SeatLayout:
    """Half rings around the chair."""
    _check_seats(seats)
    rings = _compute_rings(seats, math.pi)
    spacing = (1 - _INNER) / rings
    placed = _place_arc(_spread(_compute_capacities(rings, math.pi), seats))
    radius = min(_SEAT * spacing, _LARGEST_SEAT) / 2

    centres = tuple((at * math.cos(angle), at * math.sin(angle)) for angle, at in placed)
    radii = sorted({at for _, at in placed}) or [1.0]
    floor = _Floor(radii[0] - 2 * radius, 1 + radius, base=-radius)

    def cut(number: int) -> Mark:
        return _mark_arc(centres, number, floor, radius)

    middle, depth = _compute_band(radii, radius)
    return SeatLayout(
        bands=(((-middle, 0.0, 0.0), (middle, 0.0, middle)),),
        band_depth=depth,
        centres=centres,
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
    floor = _Floor(inner, outer, lift, -radius)

    def cut(number: int) -> Mark:
        return _mark_arc(centres, number, floor, radius)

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
    centres = tuple((-at * math.sin(angle), -at * math.cos(angle)) for angle, at in placed)
    floor = _Floor(radii[0] - 2 * radius, 1 + radius)

    def cut(number: int) -> Mark:
        # a ring has two borders: this one, and the place where the order begins. The line goes
        # in here, around the floor in front of the seats, and out again there
        lines = _find_border(centres[:number], centres[number:], floor, radius)
        if len(lines) == 1:  # around a few seats at the edge
            points = tuple(lines[0])
        else:
            here, there = sorted(lines, key=lambda line: line[-1][1], reverse=True)
            begin = (math.pi - math.atan2(here[0][0], here[0][1])) % (2 * math.pi)
            parts = 2 * _ARC_STEPS
            turns = [begin * (1 - part / parts) for part in range(1, parts)]
            around = [(-floor.inner * math.sin(at), -floor.inner * math.cos(at)) for at in turns]
            points = (*reversed(here), *around, *there)
        x, y = points[0]
        return Mark(points, points[0] if y > 0.9 * math.hypot(x, y) else (0.0, 1 + radius))

    middle, depth = _compute_band(radii, radius)
    return SeatLayout(
        bands=(((0.0, -middle, 0.0), (0.0, middle, middle), (0.0, -middle, middle)),),
        band_depth=depth,
        centres=centres,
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
    front = 0.4  # the floor between the first row and the chair: room for the number, no more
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
        frame=_make_frame(1.0, 0.0, height=front + deepest),
    )


SEATING_PLANS: Mapping[str, SeatingPlan] = {
    "semicircle": compute_semicircle,
    "horseshoe": compute_horseshoe,
    "circle": compute_circle,
    "opposing_benches": compute_opposing_benches,
    "classroom": compute_classroom,
}
"""The plans by name."""
