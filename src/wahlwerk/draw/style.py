"""The drawing style of wahlwerk: a technical drawing, not an illustration.

The reference is an old architectural plate: thin clean lines, the construction geometry
left visible, every label in one small face, nothing shaded, and no line thick enough to
be the first thing seen.

The ink ladder
--------------
**Hierarchy is carried by ink, and only secondarily by weight.** Every stroke lives in
one narrow band, :data:`STROKE_MIN_PX` to :data:`STROKE_MAX_PX`, so a plot reads as one
drawing; what separates a guide from a seat is how strongly it is inked, not how fat it
is. The rungs, faintest first:

==============  =========================================================
construction    ring guides, the half axis: dashed, almost invisible
dimension       reference marks read against the drawing (majority)
structure       the frame: the floor line
content         edges of the drawn things: seat and wedge outlines
subject         the parties: the only saturated colour
==============  =========================================================

Two strokes on the same rung claim to be the same kind of thing, so before adding one,
decide which rung it is on. Reach for a lighter ink before a thinner line, and never for
a thicker one.

Labels: one face, one size, four inks
-------------------------------------
Every label is set in :data:`FONT_FAMILY` at :data:`FONT_SIZE_PX`. The four inks are
faint (a construction note), plain (the usual annotation), strong (a value being read
off) and strong at :data:`LABEL_WEIGHT` (the name of the subject). A plot that needs a
bigger label needs fewer labels.

Both themes
-----------
Every colour is a :class:`Tone` with a light and a dark value. A drawing shown in a
notebook or a page carries both and follows the theme (``prefers-color-scheme`` and
JupyterLab's ``data-jp-theme-light``); a drawing saved for print carries the light
values resolved, since Illustrator and Inkscape read no CSS variables.

This module is the one source of these values. The colours of parties belong to a country
and are handed in, see for example ``wahlwerk.systems.de.PARTY_COLORS``.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from wahlwerk.errors import InputError

__all__ = [
    "CONSTRUCTION",
    "CONTENT",
    "DASH",
    "DIMENSION",
    "EDGE_MIN_DIAMETER_PX",
    "FALLBACK_COLORS",
    "FONT_FAMILY",
    "FONT_SIZE_PX",
    "LETTER_WIDTH_PX",
    "INKS",
    "LABEL_FAINT",
    "LABEL_PLAIN",
    "LABEL_STRONG",
    "LABEL_WEIGHT",
    "LINE",
    "STROKE_FRAME_PX",
    "STROKE_HAIRLINE_PX",
    "STROKE_MAX_PX",
    "STROKE_MIN_PX",
    "STRUCTURE",
    "SURFACE",
    "UNRECORDED",
    "Color",
    "Tone",
    "get_css",
    "get_ink_on",
    "get_slug",
    "get_tone",
]


Color = str | tuple[str, str]
"""A colour as it is handed in: one for both themes, or a light and a dark one."""


@dataclass(frozen=True)
class Tone:
    """One colour in both themes, with a note on what it is for."""

    light: str
    dark: str
    usage: str = ""


# ===========================================================
# The ink ladder
# ===========================================================
CONSTRUCTION = Tone("#cdcac1", "#45474e", "Construction geometry: ring guides, the half axis")
DIMENSION = Tone("#a7a49b", "#6c6e76", "Reference marks read against the drawing: majority")
STRUCTURE = Tone("#8a8d96", "#7e818a", "The frame: the floor line under a chamber")
CONTENT = Tone("#5d606a", "#a3a5ad", "Edges of the drawn things: seat and wedge outlines")

LABEL_FAINT = Tone("#6e6b64", "#90929a", "A construction note: 'seats', 'majority 315'")
LABEL_PLAIN = Tone("#5d606a", "#a3a5ad", "The usual annotation: legend labels")
LABEL_STRONG = Tone("#1d1f24", "#e9e7e1", "A value read off; with LABEL_WEIGHT, the subject")

SURFACE = Tone("#ffffff", "#1d1f24", "Card background")
LINE = Tone("#dcd9d0", "#34363d", "Card border, and the rule between two parts")

INKS: Mapping[str, Tone] = {
    "construction": CONSTRUCTION,
    "dimension": DIMENSION,
    "structure": STRUCTURE,
    "content": CONTENT,
    "faint": LABEL_FAINT,
    "plain": LABEL_PLAIN,
    "strong": LABEL_STRONG,
    "surface": SURFACE,
    "line": LINE,
}
"""Every non-party colour by its CSS name (``--ww-<name>``)."""

UNRECORDED = Tone("#c8c6c0", "#4f5158", "Seats whose party is not on record")

FALLBACK_COLORS: tuple[Tone, ...] = (
    Tone("#8c6d31", "#b3925a"),
    Tone("#6b6ecf", "#9a9ce6"),
    Tone("#7b4173", "#b077a8"),
    Tone("#637939", "#93a866"),
    Tone("#9c6b5e", "#c4958a"),
)
"""Cycled through, in order of appearance, for labels without a conventional colour."""

# ===========================================================
# Strokes and type
# ===========================================================
STROKE_MIN_PX = 0.6
"""The thinnest stroke on any plate."""

STROKE_MAX_PX = 2.0
"""The thickest stroke on any plate."""

STROKE_HAIRLINE_PX = 0.6
"""Edges of seats and wedges (content)."""

STROKE_FRAME_PX = 1.0
"""Guides, marks and the floor line (construction, dimension, structure)."""

DASH = "2 2"
"""Dash pattern of construction geometry."""

EDGE_MIN_DIAMETER_PX = 6.0
"""Seats smaller than this get no edge: on a 2 px seat a 0.6 px edge is half the ink."""

FONT_FAMILY = '"Source Sans 3", "Segoe UI", Arial, sans-serif'
"""The one face of every label, as on wahlwerk-site."""

FONT_SIZE_PX = 14
"""The one size of every label, and the smallest text allowed anywhere."""

LETTER_WIDTH_PX = 0.58 * FONT_SIZE_PX
"""The room a drawing keeps for one letter of a label. Measured on every label of the laws on
record, the widest needs 0.57 of the font size per letter, and most need less than 0.53."""

LABEL_WEIGHT = 600
"""Weight of a label that names the subject."""


def get_tone(color: Color) -> Tone:
    """The colour for both themes; one plain colour is used in both."""
    return Tone(color, color) if isinstance(color, str) else Tone(*color)


def get_ink_on(tone: Tone) -> Tone:
    """Black or white, whichever can be read better on a colour. One of them always can.

    Raises
    ------
    InputError
        If the colour is not written as ``#rrggbb``.
    """

    def choose(color: str) -> str:
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            raise InputError(f"a number on a colour needs it as #rrggbb, got {color!r}")
        parts = [int(color[at : at + 2], 16) / 255 for at in (1, 3, 5)]
        red, green, blue = (
            part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts
        )
        luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
        # the contrast of WCAG with black against that with white
        return "#000000" if (luminance + 0.05) ** 2 > 0.05 * 1.05 else "#ffffff"

    return Tone(choose(tone.light), choose(tone.dark))


def get_slug(label: str | None) -> str:
    """The CSS class suffix and id part of a group label (``None`` is ``unrecorded``)."""
    if label is None:
        return "unrecorded"
    text = re.sub(r"[^a-z0-9_-]+", "-", label.lower()).strip("-")
    return text or "x"


# ===========================================================
# The style block
# ===========================================================
_LABEL = f"font-family:{FONT_FAMILY};font-size:{FONT_SIZE_PX}px"

_RULES: tuple[tuple[str, str], ...] = (
    (
        ".construction",
        (
            f"fill:none;stroke:{{construction}};stroke-width:{STROKE_FRAME_PX};"
            f"stroke-dasharray:{DASH}"
        ),
    ),
    (".dimension", f"fill:none;stroke:{{dimension}};stroke-width:{STROKE_FRAME_PX}"),
    (".structure", f"fill:none;stroke:{{structure}};stroke-width:{STROKE_FRAME_PX}"),
    (".chair", "fill:{structure}"),
    (".rule", f"stroke:{{line}};stroke-width:{STROKE_FRAME_PX}"),
    (".node", f"fill:{{surface}};stroke:{{strong}};stroke-width:{STROKE_FRAME_PX}"),
    (".edged", f"stroke:{{content}};stroke-width:{STROKE_HAIRLINE_PX}"),
    (".label", _LABEL),
    (".faint", "fill:{faint};color:{faint}"),
    (".plain", "fill:{plain};color:{plain}"),
    (".strong", "fill:{strong};color:{strong}"),
    (".name", f"font-weight:{LABEL_WEIGHT}"),
    (
        "&.card",
        (
            f"display:inline-block;{_LABEL};color:{{plain}};background:{{surface}};"
            "border:1px solid {line};border-radius:6px;padding:8px 12px;line-height:1.35"
        ),
    ),
    (".card-title", "margin-bottom:6px"),
    (".card-body", "display:flex;align-items:flex-end;gap:14px"),
    (".legend", "border-collapse:collapse;font:inherit;color:inherit"),
    (".legend td", "padding:1px 8px 1px 0;vertical-align:middle"),
    (".legend td.num", "padding-right:0;text-align:right"),
    (
        ".swatch",
        (
            "display:inline-block;width:8px;height:8px;border-radius:50%;"
            f"box-sizing:border-box;border:{STROKE_HAIRLINE_PX}px solid {{content}}"
        ),
    ),
)


def _block(scope: str, values: Mapping[str, str]) -> str:
    return f"{scope}{{" + "".join(f"--ww-{k}:{v};" for k, v in values.items()) + "}"


def get_css(scope: str, parties: Mapping[str, Tone], *, adaptive: bool = True) -> str:
    """The one style block of a drawing or card, every selector under ``#scope``.

    A selector starting with ``&`` applies to the scope element itself (``&.card``).

    ``parties`` maps a party class suffix (:func:`get_slug`) to its colour. ``adaptive``
    writes CSS variables with a dark block for the theme; otherwise the light values
    are written in place, for print and for Illustrator.
    """
    root = f"#{scope}"
    tokens = {**INKS, **{f"party-{k}": v for k, v in parties.items()}}
    if adaptive:
        refs = {name: f"var(--ww-{name})" for name in tokens}
    else:
        refs = {name: t.light for name, t in tokens.items()}
    rules = [
        f"{root}{sel[1:] if sel.startswith('&') else ' ' + sel}{{{body.format(**refs)}}}"
        for sel, body in _RULES
    ]
    rules += [
        f"{root} .party-{k}{{fill:{refs[f'party-{k}']};background:{refs[f'party-{k}']}}}"
        for k in parties
    ]
    if not adaptive:
        return "".join(rules)
    light = {k: t.light for k, t in tokens.items()}
    dark = {k: t.dark for k, t in tokens.items()}
    return (
        _block(root, light)
        + "@media (prefers-color-scheme: dark){"
        + _block(f':root:not([data-theme="light"]) {root}', dark)
        + "}"
        + _block(f'[data-jp-theme-light="false"] {root}', dark)
        + _block(f'[data-theme="dark"] {root}', dark)
        + "".join(rules)
    )
