"""A chamber as a hemicycle of seats, alone or on a card with a legend.

Seats sit on concentric half-rings. Each ring holds seats in proportion to its length,
and all seats are then ordered left to right by angle, so the parties fill wedges, as in
the usual parliament diagram. Geometry is in unit coordinates: the centre of the
hemicycle is ``(0, 0)``, the outer ring has radius ``1``, ``y`` points up.

A drawing shows a result and works out none: the seats come from a chamber.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from html import escape

from wahlwerk.draw.style import (
    EDGE_MIN_DIAMETER_PX,
    FALLBACK_COLORS,
    FONT_SIZE_PX,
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

_INNER = 0.4
"""Radius of the innermost ring, as a fraction of the outer one."""

_SEAT = 0.8
"""Seat diameter as a fraction of the distance between rings."""

_PAD = 2.0
"""Margin around the drawing, px."""


# ===========================================================
# Layout
# ===========================================================
def _compute_ring_spacing(rings: int) -> float:
    """Distance between neighbouring rings, and between neighbouring seats on a ring."""
    return (1 - _INNER) / rings


def _compute_ring_radii(rings: int) -> list[float]:
    """Radii of the rings, innermost first; the outermost is always ``1``."""
    spacing = _compute_ring_spacing(rings)
    return [1 - (rings - 1 - i) * spacing for i in range(rings)]


def _compute_ring_capacities(rings: int) -> list[int]:
    """How many seats fit on each ring, innermost first, one spacing apart."""
    spacing = _compute_ring_spacing(rings)
    return [int(math.pi * r / spacing) + 1 for r in _compute_ring_radii(rings)]


def _compute_seats_per_ring(capacities: list[int], seats: int) -> list[int]:
    """Seats per ring, proportional to capacity, by largest remainder.

    Integer arithmetic throughout, so the layout is the same on every machine. Ties in
    the remainder go to the outer ring.
    """
    total = sum(capacities)
    counts = [c * seats // total for c in capacities]
    order = sorted(range(len(capacities)), key=lambda i: (-(capacities[i] * seats % total), -i))
    for i in order[: seats - sum(counts)]:
        counts[i] += 1
    return counts


def _compute_number_rings(seats: int) -> int:
    rings = 1
    while sum(_compute_ring_capacities(rings)) < seats:
        rings += 1
    return rings


def compute_seat_layout(seats: int) -> tuple[list[tuple[float, float]], float]:
    """Centres of ``seats`` seats, left to right, and the seat radius.

    Uses the fewest rings that hold all seats. Coordinates are unit (see module).
    """
    if type(seats) is not int or seats < 0:
        raise InputError(f"the seats must be a whole number, not negative, got {seats!r}")
    if seats == 0:
        return [], 0.0
    rings = _compute_number_rings(seats)
    spacing = _compute_ring_spacing(rings)
    placed: list[tuple[float, float]] = []  # (angle, radius)
    for radius, count in zip(
        _compute_ring_radii(rings),
        _compute_seats_per_ring(_compute_ring_capacities(rings), seats),
        strict=True,
    ):
        for j in range(count):
            angle = math.pi / 2 if count == 1 else math.pi * (1 - j / (count - 1))
            placed.append((angle, radius))
    placed.sort(key=lambda p: (-p[0], p[1]))
    centres = [(r * math.cos(a), r * math.sin(a)) for a, r in placed]
    seat_radius = min(_SEAT * spacing, 0.25) / 2
    return centres, seat_radius


def _draw_hemicycle(
    groups: Sequence[Group], *, width: int, majority: int | None, scope: str
) -> Drawing:
    """The hemicycle of ``groups``, in their order from left to right."""
    total = sum(count for _, count, _ in groups)
    centres, seat_r = compute_seat_layout(total)
    if majority is not None and not 1 <= majority < total:
        raise InputError(
            f"a majority lies between 1 and {total - 1} of {total} seats, got {majority}"
        )
    top = _PAD + (0 if majority is None else FONT_SIZE_PX + 6)
    scale = (width / 2 - _PAD) / (1 + seat_r)
    cx, cy = width / 2, top + (1 + seat_r) * scale
    floor = cy + seat_r * scale + 2

    def at(radius: float, angle: float) -> tuple[float, float]:
        return cx + radius * scale * math.cos(angle), cy - radius * scale * math.sin(angle)

    drawing = Drawing(
        width,
        math.ceil(floor + _PAD),
        scope=scope,
        label=f"{total} seats",
    )

    # Construction: one dashed guide per ring, and the half axis above the label.
    radii = sorted({round(math.hypot(x, y), 9) for x, y in centres})
    for radius in radii:
        r = format_number(radius * scale)
        left, right = format_number(cx - radius * scale), format_number(cx + radius * scale)
        arc = f"M{left},{format_number(cy)} A{r},{r} 0 0 1 {right},{format_number(cy)}"
        drawing.add("construction", "path", {"class": "construction", "d": arc})
    inner = (radii[0] - 2 * seat_r) if radii else 0.0
    if total:
        drawing.line("construction", cx, cy - inner * scale, cx, cy - (1 + seat_r) * scale - 2)

    # Structure: the floor the hemicycle stands on.
    drawing.line("structure", _PAD, floor, width - _PAD, floor)

    # Subject: the seats, one group per party.
    edged = 2 * seat_r * scale >= EDGE_MIN_DIAMETER_PX
    seat = 0
    for label, count, tone in groups:
        key = get_slug(label)
        drawing.parties[key] = tone
        group = drawing.add("subject", "g", {"id": f"party-{key}", "class": f"party-{key}"})
        drawing.add(group, "title", text=f"{label or UNKNOWN}: {count}")
        for n, (x, y) in enumerate(centres[seat : seat + count], start=1):
            attrs = {
                "id": f"seat-{key}-{n:03d}",
                "cx": format_number(cx + x * scale),
                "cy": format_number(cy - y * scale),
                "r": format_number(seat_r * scale),
            }
            if edged:
                attrs["class"] = "edged"
            drawing.add(group, "circle", attrs)
        seat += count

    # Dimension: the majority, between the seat that completes it and the next.
    if majority is not None:
        angles = [math.atan2(y, x) for x, y in centres]
        boundary = (angles[majority - 1] + angles[majority]) / 2
        x1, y1 = at(inner, boundary)
        x2, y2 = at(1 + seat_r + 2 / scale, boundary)
        drawing.line("dimension", x1, y1, x2, y2)
        drawing.label(x2, y2 - 4, f"majority {majority}", ink="faint")

    # Labels: the total, and what it counts.
    drawing.label(cx, cy - 4 - FONT_SIZE_PX, str(total), ink="strong", is_name=True)
    drawing.label(cx, cy - 2, "seats", ink="faint")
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


def draw_chamber(
    chamber: Chamber | Mapping[str | None, int],
    *,
    colors: Mapping[str, Color] | None = None,
    width: int = 240,
    majority: int | None = None,
) -> Svg:
    """Draw every seat of a chamber in a half circle.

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

    Returns
    -------
    Svg
        The drawing. A notebook shows it, and ``save(directory, name)`` writes it.

    Raises
    ------
    InputError
        If a number of seats is not a whole number, or the majority lies outside the
        chamber.
    """
    groups = _get_groups(chamber, colors)
    scope = compute_scope_id("chamber", groups, width, majority)
    return _draw_hemicycle(groups, width=width, majority=majority, scope=scope).svg()


def draw_chamber_card(
    chamber: Chamber | Mapping[str | None, int],
    *,
    title: str,
    colors: Mapping[str, Color] | None = None,
    width: int = 240,
    majority: int | None = None,
) -> Html:
    """Draw a chamber on a card with a title and the seats per party, for a notebook.

    The parameters are those of :func:`draw_chamber`, and ``title`` stands on top.
    """
    groups = _get_groups(chamber, colors)
    scope = compute_scope_id("card", groups, title, width, majority)
    drawing = _draw_hemicycle(groups, width=width, majority=majority, scope=f"{scope}-plot")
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
