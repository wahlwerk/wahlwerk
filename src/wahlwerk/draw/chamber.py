"""A chamber as its seats, alone or on a card with a legend.

Where the seats stand is said by a seating plan (:mod:`wahlwerk.draw.seating`); the parties
fill it from the left of the chair to its right.

A drawing shows a result and works out none: the seats come from a chamber.
"""

from __future__ import annotations

import math
from collections.abc import Collection, Mapping, Sequence
from html import escape

from wahlwerk.draw.seating import (
    SEATING_PLANS,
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


def _draw_seats(
    groups: Sequence[Group],
    layout: SeatLayout,
    *,
    width: int,
    majority: int | None,
    has_chair: bool,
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

    # Frame: everything between the highest seat and the floor.
    top = _PAD + (0 if majority is None else FONT_SIZE_PX + 6)
    scale = (width / 2 - _PAD) / (1 + seat_r)
    highest = max([y for _, y in centres], default=1.0) + seat_r
    lowest = min([y for _, y in centres], default=0.0) - seat_r
    lowest = min(lowest, layout.hub[1] - layout.hub_radius) if layout.hub[1] > 0 else lowest
    cx, cy = width / 2, top + highest * scale
    floor = cy - lowest * scale + 2

    def at(point: Point) -> Point:
        return cx + point[0] * scale, cy - point[1] * scale

    shows_chair = has_chair and not layout.is_round
    drawing = Drawing(
        width,
        math.ceil(floor + _PAD + (3 * CHAIR_PX if shows_chair else 0)),
        scope=scope,
        label=f"{total} seats",
    )

    # Construction: one dashed guide per row, and the half axis of a semicircle.
    for guide in layout.guides:
        parts: list[str] = []
        for x, y, radius in guide:
            place = " ".join(format_number(value) for value in at((x, y)))
            bend = format_number(radius * scale)
            kind = "M" if not parts else f"A{bend} {bend} 0 0 1 " if radius else "L"
            parts.append(f"{kind}{place}")
        drawing.add("construction", "path", {"class": "construction", "d": " ".join(parts)})

    # Structure: the floor, and the chair in front of it.
    if not layout.is_round:
        drawing.line("structure", _PAD, floor, width - _PAD, floor)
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

    # Subject: the seats, one group per party.
    edged = 2 * seat_r * scale >= EDGE_MIN_DIAMETER_PX
    seat = 0
    for label, count, tone in groups:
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
        mark = layout.cut(majority)
        points = " ".join(",".join(map(format_number, at(point))) for point in mark.points)
        drawing.add("dimension", "polyline", {"class": "dimension", "points": points})
        x, y = at(mark.label)
        text = f"majority {majority}"
        room = len(text) * LETTER_WIDTH_PX / 2 + _PAD
        drawing.label(min(max(x, room), width - room), y - 6, text, ink="faint")

    # Labels: the total on the free floor, as large as it fits there, and what it counts.
    x, y = at(layout.hub)
    size = max(FONT_SIZE_PX, round(TOTAL_SIZE * layout.hub_radius * scale))
    base = y - FONT_SIZE_PX if layout.hub[1] == 0 and not layout.is_round else y + 0.2 * size
    number = drawing.label(x, base, str(total), ink="strong", is_name=True)
    number.set("class", "label strong name total")
    number.set("style", f"font-size:{size}px")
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
    if plan != "opposing_benches":
        raise InputError("only opposing benches have a left side to choose the parties of")
    unknown = sorted(str(party) for party in {*side_left} - {party for party, _, _ in groups})
    if unknown:
        raise InputError(f"no seats for {', '.join(unknown)} on the left side")
    left = [group for group in groups if group[0] in side_left]
    right = [group for group in groups if group[0] not in side_left]
    return left + right, compute_opposing_benches(total, sum(count for _, count, _ in left))


def draw_chamber(
    chamber: Chamber | Mapping[str | None, int],
    *,
    colors: Mapping[str, Color] | None = None,
    width: int = 240,
    majority: int | None = None,
    plan: str | SeatingPlan = "semicircle",
    side_left: Collection[str | None] = (),
    has_chair: bool = False,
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
        With opposing benches the parties on the left of the chair, such as those of a
        government. Without it each side has one half of the seats.
    has_chair : bool
        Whether the seats of the chair are drawn as well. A circle has no place for them.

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
    scope = compute_scope_id("chamber", groups, width, majority, layout.centres, has_chair)
    return _draw_seats(
        groups, layout, width=width, majority=majority, has_chair=has_chair, scope=scope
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
) -> Html:
    """Draw a chamber on a card with a title and the seats per party, for a notebook.

    The parameters are those of :func:`draw_chamber`, and ``title`` stands on top.
    """
    groups, layout = _arrange(_get_groups(chamber, colors), plan, side_left)
    scope = compute_scope_id("card", groups, title, width, majority, layout.centres, has_chair)
    drawing = _draw_seats(
        groups,
        layout,
        width=width,
        majority=majority,
        has_chair=has_chair,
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
