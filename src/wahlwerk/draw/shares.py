"""Shares as a pie, and seats against votes as bars.

Both take plain numbers, by name, and need no chamber. A drawing works out no result: it
only turns the counts it is given into shares.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from fractions import Fraction

from wahlwerk.calc import Number, compute_shares
from wahlwerk.draw.style import (
    FALLBACK_COLORS,
    FONT_SIZE_PX,
    Color,
    Tone,
    get_slug,
    get_tone,
)
from wahlwerk.draw.svg import Drawing, Svg, compute_scope_id, format_number
from wahlwerk.errors import InputError

__all__ = ["draw_disproportionality", "draw_shares"]

_PAD = 2.0
"""Margin around a drawing, px."""

_LETTER = 0.62 * FONT_SIZE_PX
"""Width of a letter of the label face, px. The face has one width for all."""

_LABEL = 2.0 * FONT_SIZE_PX + 6
"""Height of a label of two lines, px."""


def _get_tones(names: list[str], colors: Mapping[str, Color] | None) -> dict[str, Tone]:
    """The names in the order of ``colors``, then the others, each with its colour."""
    given = dict(colors or {})
    others = [name for name in names if name not in given]
    tones = {name: get_tone(color) for name, color in given.items() if name in names}
    for number, name in enumerate(others):
        tones[name] = FALLBACK_COLORS[number % len(FALLBACK_COLORS)]
    return tones


def _get_percent(share: Fraction, *, is_signed: bool = False) -> str:
    """A share as a percentage with one decimal, and a real minus sign."""
    text = f"{abs(float(share)) * 100:.1f}"
    if not is_signed:
        return f"{text} %"
    return text if text == "0.0" else f"{'+' if share > 0 else '−'}{text}"


def draw_shares(
    counts: Mapping[str, Number],
    *,
    colors: Mapping[str, Color] | None = None,
    width: int = 320,
) -> Svg:
    """Draw each count as a slice of a circle, with its name and share beside it.

    Parameters
    ----------
    counts : Mapping of str to number
        The votes, seats or power per name. Names with 0 are left out.
    colors : Mapping of str to Color, optional
        The colour of each name. Their order is the order of the slices, clockwise from
        the top; a name without a colour comes after them.
    width : int
        The width in pixels, at least 240. The circle has half of it.

    Returns
    -------
    Svg
        The drawing. A notebook shows it, and ``save(directory, name)`` writes it.

    Raises
    ------
    InputError
        If the drawing is too narrow for its labels.
    """
    if width < 240:
        raise InputError(f"the labels need a width of at least 240 px, got {width}")
    tones = _get_tones([name for name, count in counts.items() if count], colors)
    shares = compute_shares(counts)
    radius = width / 4
    cx, cy = width / 2, radius + 2 * FONT_SIZE_PX + _PAD
    drawing = Drawing(
        width,
        math.ceil(2 * cy),
        scope=compute_scope_id("shares", list(counts.items()), tones, width),
        label=", ".join(f"{name} {_get_percent(shares[name])}" for name in tones),
    )
    start = Fraction(0)
    labels: dict[bool, list[tuple[float, str]]] = {True: [], False: []}
    for name, tone in tones.items():
        key, share = get_slug(name), shares[name]
        drawing.parties[key] = tone
        first, middle, last = (
            2 * math.pi * float(turn) for turn in (start, start + share / 2, start + share)
        )
        group = drawing.add("subject", "g", {"id": f"party-{key}", "class": f"party-{key}"})
        drawing.add(group, "title", text=f"{name}: {_get_percent(share)}")
        if share == 1:
            size = {"cx": cx, "cy": cy, "r": radius}
            circle = {side: format_number(value) for side, value in size.items()}
            drawing.add(group, "circle", {"class": "edged", **circle})
        else:
            x1, y1 = cx + radius * math.sin(first), cy - radius * math.cos(first)
            x2, y2 = cx + radius * math.sin(last), cy - radius * math.cos(last)
            points = [format_number(value) for value in (cx, cy, x1, y1, radius, x2, y2)]
            path = "M{},{} L{},{} A{r},{r} 0 {large} 1 {},{} Z".format(
                *points[:4], *points[5:], r=points[4], large=int(share > Fraction(1, 2))
            )
            drawing.add(group, "path", {"class": "edged", "d": path})
        labels[math.sin(middle) >= 0].append((cy - (radius + 10) * math.cos(middle), name))
        start += share
    # the name and its share stand beside the slice, from top to bottom on each side
    for is_right, entries in labels.items():
        entries.sort()
        heights = _spread([y for y, _ in entries], FONT_SIZE_PX + 3, _PAD + 6, 2 * cy - _PAD - 6)
        for y, (_, name) in zip(heights, entries, strict=True):
            text = f"{name} {_get_percent(shares[name])}"
            # beside the circle at this height, and never in it
            out = math.sqrt(max(0.0, (radius + 8) ** 2 - (y - cy) ** 2))
            x = cx + out if is_right else cx - out
            if out + len(text) * _LETTER > width / 2:
                raise InputError(f"the label {text!r} does not fit; draw it wider than {width} px")
            anchor = "start" if is_right else "end"
            drawing.label(x, y + FONT_SIZE_PX / 3, text, ink="strong", anchor=anchor)
    return drawing.svg()


def _spread(wanted: list[float], step: float, top: float, bottom: float) -> list[float]:
    """The heights moved apart by at least ``step``, all between ``top`` and ``bottom``."""
    if (len(wanted) - 1) * step > bottom - top:
        raise InputError(f"{len(wanted)} labels do not fit on one side; draw it wider")
    result: list[float] = []
    for y in wanted:
        result.append(max(y, result[-1] + step if result else top))
    limit = bottom
    for place in range(len(result) - 1, -1, -1):
        result[place] = min(result[place], limit)
        limit = result[place] - step
    return result


def _place_labels(
    bars: list[tuple[float, float, float, float]], width: int, scale: float
) -> list[tuple[float, float]]:
    """Where each label stands: its middle, and how far from the line it begins.

    A label begins at the end of its bar, or further out where it would cover another bar
    or another label.
    """
    placed: list[tuple[float, float]] = []
    for start, wide, gap, half in bars:
        middle = min(max(start + wide / 2, _PAD + half), width - _PAD - half)
        end = max(
            abs(other_gap) * scale
            for other, other_wide, other_gap, _ in bars
            if (other_gap >= 0) == (gap >= 0)
            and other < middle + half
            and middle - half < other + other_wide
        )
        # the labels on the same side that stand in the way, from the inside out
        for x, taken in sorted(placed, key=lambda label: label[1]):
            number = placed.index((x, taken))
            is_near = abs(x - middle) < half + bars[number][3] + 2
            is_level = taken - _LABEL < end < taken + _LABEL
            if (bars[number][2] >= 0) == (gap >= 0) and is_near and is_level:
                end = taken + _LABEL
        placed.append((middle, end))
    return placed


def draw_disproportionality(
    votes: Mapping[str, Number],
    seats: Mapping[str, Number],
    *,
    colors: Mapping[str, Color] | None = None,
    width: int = 480,
    height: int = 220,
) -> Svg:
    """Draw how far the seats of each name stray from its votes, as one bar per name.

    A bar is as wide as the share of the votes and as high as the seat share less the vote
    share, in percentage points. Above the line a name has more seats than by its votes.

    Parameters
    ----------
    votes, seats : Mapping of str to number
        The votes and the seats per name. Both list the same names.
    colors : Mapping of str to Color, optional
        The colour of each name. Their order is the order from left to right.
    width, height : int
        The size in pixels.

    Returns
    -------
    Svg
        The drawing. A notebook shows it, and ``save(directory, name)`` writes it.

    Raises
    ------
    InputError
        If votes and seats do not list the same names, or the labels need more room.
    """
    if set(votes) != set(seats):
        raise InputError(
            f"votes and seats must list the same names, one without seats with 0; "
            f"only on one side: {sorted(set(votes) ^ set(seats))}"
        )
    tones = _get_tones(list(votes), colors)
    shares, given = compute_shares(votes), compute_shares(seats)
    gaps = {name: given[name] - shares[name] for name in tones}
    unit = "seat share less vote share / percentage points"
    needed = math.ceil(len(unit) * _LETTER + 2 * _PAD)
    if width < needed:
        raise InputError(f"the unit needs a width of at least {needed} px, got {width}")
    drawing = Drawing(
        width,
        height,
        scope=compute_scope_id(
            "gaps", list(votes.items()), list(seats.items()), tones, width, height
        ),
        label=f"{unit}: "
        + ", ".join(f"{name} {_get_percent(gap, is_signed=True)}" for name, gap in gaps.items()),
    )
    drawing.label(_PAD, _PAD + FONT_SIZE_PX, unit, ink="faint", anchor="start")
    texts = {name: _get_percent(gap, is_signed=True) for name, gap in gaps.items()}
    bars = []  # (left edge, width, gap, half the width of the label)
    left = _PAD
    for name in tones:
        wide = float(shares[name]) * (width - 2 * _PAD)
        bars.append((left, wide, float(gaps[name]), max(len(name), len(texts[name])) * _LETTER / 2))
        left += wide
    # the bars are as high as the room beside their labels allows
    top = _PAD + 2 * FONT_SIZE_PX
    room = height - top - _PAD
    highest = max(abs(gap) for _, _, gap, _ in bars)
    scale = room / highest if highest else 1.0
    while True:
        labels = _place_labels(bars, width, scale)
        above = below = 0.0
        for (_, end), (_, _, gap, _) in zip(labels, bars, strict=True):
            if gap >= 0:
                above = max(above, end + _LABEL)
            else:
                below = max(below, end + _LABEL)
        if above + below <= room:
            break
        scale *= 0.95
        if scale * highest < 1:
            raise InputError(f"the labels do not fit into a height of {height} px")
    zero = top + (room - above - below) / 2 + above
    for name, (start, wide, gap, _), (middle, end) in zip(tones, bars, labels, strict=True):
        key, high = get_slug(name), abs(gap) * scale
        drawing.parties[key] = tones[name]
        group = drawing.add("subject", "g", {"id": f"party-{key}", "class": f"party-{key}"})
        drawing.add(group, "title", text=f"{name}: {texts[name]}")
        size = {"x": start, "y": zero - high if gap > 0 else zero, "width": wide, "height": high}
        box = {side: format_number(number) for side, number in size.items()}
        drawing.add(group, "rect", {"class": "edged", **box})
        # two lines: the name, and under it the value
        first = zero - end - FONT_SIZE_PX - 4 if gap >= 0 else zero + end + FONT_SIZE_PX + 2
        drawing.label(middle, first, name, ink="strong")
        drawing.label(middle, first + FONT_SIZE_PX + 1, texts[name])
        if end > high + 1:  # a label that had to move away keeps a line to its bar
            sign = -1 if gap >= 0 else 1
            x = min(max(middle, start), start + wide)
            drawing.line("dimension", x, zero + sign * (high + 1), x, zero + sign * (end - 1))
    drawing.line("structure", _PAD, zero, width - _PAD, zero)
    return drawing.svg()
