"""A chamber as its seats, alone or on a card with a legend.

Where the seats stand is said by a seating plan (:mod:`wahlwerk.draw.seating`); the parties
fill it from the left of the chair to its right.

A drawing shows a result and works out none: the seats come from a chamber.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Collection, Mapping, Sequence
from html import escape

from wahlwerk.draw.bands import compute_stretches, get_place
from wahlwerk.draw.seating import (
    SEATING_PLANS,
    Guide,
    Mark,
    Point,
    SeatingPlan,
    SeatLayout,
    compute_opposing_benches,
)
from wahlwerk.draw.style import (
    EDGE_MIN_DIAMETER_PX,
    FALLBACK_COLORS,
    FONT_SIZE_PX,
    LETTER_WIDTH_PX,
    UNRECORDED,
    Color,
    Tone,
    get_css,
    get_ink_on,
    get_slug,
    get_tone,
)
from wahlwerk.draw.svg import Drawing, Html, Svg, compute_scope_id, format_number
from wahlwerk.errors import InputError
from wahlwerk.model import Chamber

__all__ = ["compute_seat_layout", "draw_chamber", "draw_chamber_card"]

UNKNOWN = "no party"
"""How seats of no party are labelled."""

Group = tuple[str | None, int, Tone]
"""A party, its seats and its colour."""

MARK_REACH = 0.8
"""How far the line of a majority reaches beyond its ends, in radii of a seat."""

MARK_BEND = 0.4
"""The radius of the corners of that line, in radii of a seat."""

TOTAL_SIZE = 0.6
"""Font size of the number of seats, as a fraction of the room around it."""

CHAIR_PX = 5.0
"""Size of each of the three seats of the chair."""

_PAD = 2.0
"""Margin around the drawing, px."""


def compute_seat_layout(seats: int, plan: str | SeatingPlan = "semicircle") -> SeatLayout:
    """Where ``seats`` seats stand in a seating plan.

    Parameters
    ----------
    seats : int
        The number of seats.
    plan : str or callable
        One of :data:`~wahlwerk.draw.seating.SEATING_PLANS` by name, or a function of your own
        that places a number of seats.

    Raises
    ------
    InputError
        If no plan has that name, or the seats are not a whole number.
    """
    if not isinstance(plan, str):
        return plan(seats)
    if plan not in SEATING_PLANS:
        raise InputError(f"no seating plan {plan!r}; there are {', '.join(SEATING_PLANS)}")
    return SEATING_PLANS[plan](seats)


def _draw_shape(
    drawing: Drawing,
    groups: Sequence[Group],
    layout: SeatLayout,
    scale: float,
    at: Callable[[Point], Point],
) -> None:
    """One stretch of the rows per party, with its number of seats on it."""
    if not layout.bands:
        raise InputError("this seating plan has no bands, so it can only be drawn with seats")
    counts = [count for _, count, _ in groups]
    for (label, count, tone), stretches in zip(
        groups, compute_stretches(layout.bands, layout.band_depth, counts), strict=True
    ):
        key = get_slug(label)
        drawing.parties[key] = tone
        group = drawing.add("subject", "g", {"id": f"party-{key}", "class": f"party-{key}"})
        drawing.add(group, "title", text=f"{label or UNKNOWN}: {count}")
        for stretch in stretches:
            path = _get_path(stretch.outline, scale, at)
            drawing.add(group, "path", {"class": "edged", "d": f"{path}Z"})
        # the number stands where the party has most room, or nowhere
        widest = max(stretches, key=lambda its: its.length)
        room = len(str(count)) * LETTER_WIDTH_PX + 2 * _PAD
        if min(widest.length, layout.band_depth) * scale < room:
            continue
        drawing.parties[f"on-{key}"] = get_ink_on(tone)
        x, y = at(widest.middle)
        number = drawing.label(x, y + 0.35 * FONT_SIZE_PX, str(count), is_name=True)
        number.set("class", f"label name count party-on-{key}")


def _get_path(guide: Guide, scale: float, at: Callable[[Point], Point]) -> str:
    """A line as the path of an SVG. A negative radius turns against the clock."""
    parts: list[str] = []
    for x, y, radius in guide:
        place = " ".join(format_number(value) for value in at((x, y)))
        bend = format_number(abs(radius) * scale)
        turn = f"A{bend} {bend} 0 0 {int(radius > 0)} "
        parts.append(f"{'M' if not parts else turn if radius else 'L'}{place}")
    return " ".join(parts)


def _get_mark_path(points: Sequence[Point], reach: float, bend: float) -> str:
    """The line of a majority as the path of an SVG.

    Parameters
    ----------
    points : sequence of Point
        The corners of the line, in pixels.
    reach : float
        How much longer the line is at each end, so that it does not stop at the last seat.
    bend : float
        The radius of its corners. A corner between short pieces is rounded by half the
        shorter one at most.

    Returns
    -------
    str
        The ``d`` of the path.
    """

    def move(start: Point, towards: Point, by: float) -> Point:
        length = math.dist(start, towards)
        return (
            start[0] + (towards[0] - start[0]) * by / length,
            start[1] + (towards[1] - start[1]) * by / length,
        )

    def write(point: Point) -> str:
        return " ".join(format_number(value) for value in point)

    # two corners in one place are one corner
    corners = [point for at, point in enumerate(points) if at == 0 or point != points[at - 1]]
    if len(corners) < 2:
        raise InputError("the line of a majority needs two points that differ")
    first = move(corners[0], corners[1], -reach)
    last = move(corners[-1], corners[-2], -reach)
    parts = [f"M{write(first)}"]
    for before, corner, after in zip(corners, corners[1:], corners[2:], strict=False):
        radius = min(bend, math.dist(before, corner) / 2, math.dist(corner, after) / 2)
        parts.append(
            f"L{write(move(corner, before, radius))} "
            f"Q{write(corner)} {write(move(corner, after, radius))}"
        )
    parts.append(f"L{write(last)}")
    return " ".join(parts)


def _get_mark(layout: SeatLayout, majority: int, total: int, has_seats: bool) -> Mark:
    """The line of a majority: between two seats, or across the shape at its share."""
    mark = layout.cut(majority)
    place = None if has_seats else get_place(layout.bands, majority / total)
    if place is None:  # with seats, or in the aisle between two bands
        return mark
    (x, y), (to_x, to_y) = place
    half = layout.band_depth / 2 + layout.seat_radius
    ends = tuple((x - side * half * to_y, y + side * half * to_x) for side in (-1, 1))
    return Mark(ends, mark.label)


def _draw_seats(
    groups: Sequence[Group],
    layout: SeatLayout,
    *,
    width: int,
    majority: int | None,
    has_chair: bool,
    has_seats: bool,
    has_words: bool,
    scope: str,
) -> Drawing:
    """The seats of ``groups`` on their places, in their order from left to right."""
    total = sum(count for _, count, _ in groups)
    centres, seat_r = layout.centres, layout.seat_radius
    if len(centres) != total:
        raise InputError(f"the seating plan has {len(centres)} places for {total} seats")
    if majority is not None and not 1 <= majority < total:
        raise InputError(
            f"a majority lies between 1 and {total - 1} of {total} seats, got {majority}"
        )

    # Frame: the one of the plan, or everything between the highest seat and the floor.
    # The rim of a framed drawing grows with its width, so that two drawings of different widths
    # lie exactly on each other when they are shown in the same size.
    pad = _PAD if layout.frame is None else width / 120
    top = pad + (FONT_SIZE_PX + 6 if majority is not None and has_words else 0)
    if layout.frame is not None:
        scale = (width / 2 - pad) / layout.frame.half_width
        lowest = layout.frame.floor
        highest = lowest + layout.frame.height
    else:
        scale = (width / 2 - _PAD) / (1 + seat_r)
        highest = max([y for _, y in centres], default=1.0) + seat_r
        lowest = min([y for _, y in centres], default=0.0) - seat_r
        if layout.hub[1] > 0:
            lowest = min(lowest, layout.hub[1] - layout.hub_radius)
    cx, cy = width / 2, top + highest * scale
    floor = cy - lowest * scale + pad

    def at(point: Point) -> Point:
        return cx + point[0] * scale, cy - point[1] * scale

    shows_chair = has_chair and not layout.is_round
    height = floor + pad + (3 * CHAIR_PX if shows_chair else 0)
    drawing = Drawing(
        width,
        math.ceil(height) if layout.frame is None else height,
        scope=scope,
        label=f"{total} seats",
    )

    # Construction: one dashed guide per row, and the half axis of a semicircle.
    for guide in layout.guides if has_seats else ():
        path = _get_path(guide, scale, at)
        drawing.add("construction", "path", {"class": "construction", "d": path})

    # Structure: the floor, and the chair in front of it.
    if not layout.is_round:
        drawing.line("structure", pad, floor, width - pad, floor)
    if shows_chair:
        for side in (-1, 0, 1):
            drawing.add(
                "structure",
                "rect",
                {
                    "class": "chair",
                    "x": format_number(cx + side * 1.5 * CHAIR_PX - CHAIR_PX / 2),
                    "y": format_number(floor + CHAIR_PX),
                    "width": format_number(CHAIR_PX),
                    "height": format_number(CHAIR_PX),
                },
            )

    # Subject: the seats, one group per party, or one shape per party.
    if not has_seats and groups:
        _draw_shape(drawing, groups, layout, scale, at)
    edged = 2 * seat_r * scale >= EDGE_MIN_DIAMETER_PX
    seat = 0
    for label, count, tone in groups if has_seats else ():
        key = get_slug(label)
        drawing.parties[key] = tone
        group = drawing.add("subject", "g", {"id": f"party-{key}", "class": f"party-{key}"})
        drawing.add(group, "title", text=f"{label or UNKNOWN}: {count}")
        for n, centre in enumerate(centres[seat : seat + count], start=1):
            x, y = at(centre)
            attrs = {
                "id": f"seat-{key}-{n:03d}",
                "cx": format_number(x),
                "cy": format_number(y),
                "r": format_number(seat_r * scale),
            }
            if edged:
                attrs["class"] = "edged"
            drawing.add(group, "circle", attrs)
        seat += count

    # Dimension: the majority, between the seat that completes it and the next.
    if majority is not None:
        mark = _get_mark(layout, majority, total, has_seats)
        # a little longer than the seats reach, and round at its corners
        path = _get_mark_path(
            [at(point) for point in mark.points],
            reach=MARK_REACH * seat_r * scale,
            bend=MARK_BEND * seat_r * scale,
        )
        drawing.add("dimension", "path", {"class": "dimension", "d": path})
        if has_words:
            x, y = at(mark.label)
            text = f"majority {majority}"
            room = len(text) * LETTER_WIDTH_PX / 2 + _PAD
            drawing.label(min(max(x, room), width - room), y - 6, text, ink="faint")

    # Labels: the total on the free floor, as large as it fits there, and what it counts.
    if layout.frame is not None:
        x, base = at((0.0, layout.frame.floor + layout.frame.number_base))
        size = max(float(FONT_SIZE_PX), layout.frame.number_size * scale)
    else:
        x, y = at(layout.hub)
        size = max(FONT_SIZE_PX, round(TOTAL_SIZE * layout.hub_radius * scale))
        base = y + 0.2 * size if layout.hub[1] or layout.is_round else y - FONT_SIZE_PX
    number = drawing.label(x, base, str(total), ink="strong", is_name=True)
    number.set("class", "label strong name total")
    number.set("style", f"font-size:{format_number(size)}px")
    if has_words:
        drawing.label(x, base + FONT_SIZE_PX - 2, "seats", ink="faint")
    return drawing


def _get_groups(
    chamber: Chamber | Mapping[str | None, int], colors: Mapping[str, Color] | None
) -> list[Group]:
    """The parties that have seats, in the order of ``colors``, each with its colour."""
    seats = chamber.get_seats_by_party() if isinstance(chamber, Chamber) else dict(chamber)
    for party, count in seats.items():
        if type(count) is not int or count < 0:
            raise InputError(f"the seats of {party!r} must be a whole number, got {count!r}")
    given = dict(colors or {})
    # known parties in the order given, then the others, then seats of no party
    others = [party for party in seats if party is not None and party not in given]
    order: list[str | None] = [*(party for party in given if party in seats), *others]
    tones: dict[str | None, Tone] = {party: get_tone(color) for party, color in given.items()}
    for number, party in enumerate(others):
        tones[party] = FALLBACK_COLORS[number % len(FALLBACK_COLORS)]
    if None in seats:
        order.append(None)
        tones[None] = UNRECORDED
    return [(party, seats[party], tones[party]) for party in order if seats[party]]


def _arrange(
    groups: list[Group], plan: str | SeatingPlan, side_left: Collection[str | None]
) -> tuple[list[Group], SeatLayout]:
    """The groups in the order they sit in, and the places of all seats."""
    total = sum(count for _, count, _ in groups)
    if not side_left:
        return groups, compute_seat_layout(total, plan)
    unknown = sorted(str(party) for party in {*side_left} - {party for party, _, _ in groups})
    if unknown:
        raise InputError(f"no seats for {', '.join(unknown)} on the left side")
    left = [group for group in groups if group[0] in side_left]
    right = [group for group in groups if group[0] not in side_left]
    if plan == "opposing_benches":
        return left + right, compute_opposing_benches(total, sum(count for _, count, _ in left))
    return left + right, compute_seat_layout(total, plan)


def draw_chamber(
    chamber: Chamber | Mapping[str | None, int],
    *,
    colors: Mapping[str, Color] | None = None,
    width: int = 240,
    majority: int | None = None,
    plan: str | SeatingPlan = "semicircle",
    side_left: Collection[str | None] = (),
    has_chair: bool = False,
    has_seats: bool = True,
    has_words: bool = True,
) -> Svg:
    """Draw every seat of a chamber.

    Parameters
    ----------
    chamber : Chamber or Mapping of str to int
        The chamber, or the seats per party.
    colors : Mapping of str to Color, optional
        The colour of each party. Their order is the order from left to right; a party
        without a colour comes after them in one of its own.
    width : int
        The width in pixels.
    majority : int, optional
        A number of seats to mark. Which majority matters is a question of the law.
    plan : str or callable
        How the seats stand: ``semicircle``, ``horseshoe``, ``circle``, ``opposing_benches``,
        ``classroom``, or a function of your own (:mod:`wahlwerk.draw.seating`).
    side_left : Collection of str, optional
        The parties that sit together on the left of the chair, such as those of a majority;
        the others follow. On opposing benches they get the left bench for themselves.
        Without it each bench has one half of the seats.
    has_chair : bool
        Whether the seats of the chair are drawn as well. A circle has no place for them.
    has_seats : bool
        Whether every seat is drawn. Without them each party is one plain shape, as long as
        its share of the seats, with their number on it where there is room.
    has_words : bool
        Whether words stand beside the numbers. A page in another language says them itself.

    Returns
    -------
    Svg
        The drawing. A notebook shows it, and ``save(directory, name)`` writes it.

    Raises
    ------
    InputError
        If a number of seats is not a whole number, the majority lies outside the
        chamber, or the plan is not known.
    """
    groups, layout = _arrange(_get_groups(chamber, colors), plan, side_left)
    scope = compute_scope_id(
        "chamber", groups, width, majority, layout.centres, has_chair, has_seats, has_words
    )
    return _draw_seats(
        groups,
        layout,
        width=width,
        majority=majority,
        has_chair=has_chair,
        has_seats=has_seats,
        has_words=has_words,
        scope=scope,
    ).svg()


def draw_chamber_card(
    chamber: Chamber | Mapping[str | None, int],
    *,
    title: str,
    colors: Mapping[str, Color] | None = None,
    width: int = 240,
    majority: int | None = None,
    plan: str | SeatingPlan = "semicircle",
    side_left: Collection[str | None] = (),
    has_chair: bool = False,
    has_seats: bool = True,
    has_words: bool = True,
) -> Html:
    """Draw a chamber on a card with a title and the seats per party, for a notebook.

    The parameters are those of :func:`draw_chamber`, and ``title`` stands on top.
    """
    groups, layout = _arrange(_get_groups(chamber, colors), plan, side_left)
    scope = compute_scope_id(
        "card", groups, title, width, majority, layout.centres, has_chair, has_seats, has_words
    )
    drawing = _draw_seats(
        groups,
        layout,
        width=width,
        majority=majority,
        has_chair=has_chair,
        has_seats=has_seats,
        has_words=has_words,
        scope=f"{scope}-plot",
    )
    rows = "".join(
        "<tr>"
        f'<td><span class="swatch party-{get_slug(party)}"></span></td>'
        f'<td class="plain">{escape(party or UNKNOWN)}</td>'
        f'<td class="num strong">{count}</td>'
        "</tr>"
        for party, count, _ in groups
    )
    return Html(
        f'<div id="{scope}" class="ww card"><style>{get_css(scope, drawing.parties)}</style>'
        f'<div class="card-title strong name">{escape(title)}</div>'
        f'<div class="card-body"><div>{drawing.markup(style=False)}</div>'
        f'<table class="legend">{rows}</table></div></div>'
    )
