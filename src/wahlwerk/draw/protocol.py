"""A protocol as a drawing: its phases, its steps and the provision each one follows.

It takes the steps of any protocol and needs no law and no run. What it lists is what a run
goes through, in the same order.
"""

from __future__ import annotations

import textwrap
from collections.abc import Callable, Iterator, Sequence
from dataclasses import MISSING, dataclass, fields
from functools import partial

from wahlwerk.draw.style import FONT_SIZE_PX
from wahlwerk.draw.svg import Drawing, Svg, compute_scope_id, format_number
from wahlwerk.engine import Loop, Phase, Step, get_steps_with_phase
from wahlwerk.errors import InputError

__all__ = ["draw_protocol"]

_PAD = 2.0
"""Margin around the drawing, px."""

_LETTER = 0.62 * FONT_SIZE_PX
"""Width of a letter of the label face, px."""

_LINE = 15.0
"""From one line of text to the next inside a step, px."""

_GAP = 10.0
"""Between two steps, px."""

_COLUMN = 20.0
"""Between two columns, px."""

_INDENT = 24.0
"""How far the steps inside a loop stand to the right, px."""

_NODE = 2.5
"""Radius of the mark of a step, px."""


@dataclass(frozen=True)
class _Row:
    """One step as it is drawn."""

    number: str
    phase: str | None
    step: Step
    depth: int


def _get_rows(protocol: Sequence[Step | Phase]) -> list[_Row]:
    """Every step with its number, the steps inside a loop right after it."""

    def walk(step: Step, phase: str | None, number: str, depth: int) -> Iterator[_Row]:
        yield _Row(number, phase, step, depth)
        if isinstance(step, Loop):
            for place, inner in enumerate(step.block, start=1):
                yield from walk(inner, phase, f"{number}.{place}", depth + 1)

    return [
        row
        for place, (phase, step) in enumerate(get_steps_with_phase(protocol), start=1)
        for row in walk(step, phase, str(place), 0)
    ]


def _get_text(value: object) -> str:
    """A setting in words: a formula by its name, everything else as Python writes it."""
    if isinstance(value, partial):
        given = [f"{name}={_get_text(setting)}" for name, setting in value.keywords.items()]
        return f"{_get_text(value.func)}({', '.join(given)})"
    if isinstance(value, Callable):  # type: ignore[arg-type]
        return str(getattr(value, "__name__", type(value).__name__))
    if isinstance(value, (tuple, list, frozenset, set)):
        texts = [_get_text(item) for item in value]
        return ", ".join(sorted(texts) if isinstance(value, (frozenset, set)) else texts)
    return str(value)


def _get_settings(step: Step, letters: int) -> list[str]:
    """The settings the law chose for a step, in lines of at most ``letters``.

    One left at its default is not named. A setting that fits on a line is not broken.
    """
    settings = [
        f"{field.name} {_get_text(getattr(step, field.name))}"
        for field in fields(step)
        if field.name not in ("provision", "block")
        and (field.default is MISSING or getattr(step, field.name) != field.default)
    ]
    lines: list[str] = []
    for place, setting in enumerate(settings):
        text = setting + (";" if place < len(settings) - 1 else "")
        if lines and len(lines[-1]) + 1 + len(text) <= letters:
            lines[-1] += f" {text}"
        else:
            lines.extend(textwrap.wrap(text, letters, break_on_hyphens=False))
    return lines


def draw_protocol(protocol: Sequence[Step | Phase], *, width: int = 640) -> Svg:
    """Draw the steps of a protocol from top to bottom, phase by phase.

    Each step has its number, its name, its settings and its provision. The steps inside a
    loop stand to the right of it, beside an arrow that leads back to the first of them.
    What a step reads and writes is in its tooltip.

    Parameters
    ----------
    protocol : Sequence of Step or Phase
        The steps, as ``Law.protocol`` holds them.
    width : int
        The width in pixels. The height follows from the steps.

    Returns
    -------
    Svg
        The drawing. A notebook shows it, and ``save(directory, name)`` writes it. Each step
        is a group with the id ``step-<number>``, such as ``step-7-2``.

    Raises
    ------
    InputError
        If the protocol has no steps, or the width leaves no room for their names.
    """
    rows = _get_rows(protocol)
    if not rows:
        raise InputError("a protocol without steps cannot be drawn")

    # the columns: phase, number, the line with the marks, name and settings, provision
    def get_width(texts: list[str]) -> float:
        return max((len(text) for text in texts), default=0) * _LETTER

    wide_phase = get_width([row.phase or "" for row in rows])
    left_number = _PAD + (wide_phase + _COLUMN if wide_phase else 0.0)
    spine = left_number + get_width([row.number for row in rows]) + _COLUMN / 2 + _NODE
    wide_provision = get_width([row.step.provision or "" for row in rows])
    left_provision = width - _PAD - wide_provision
    names = {row.number: spine + row.depth * _INDENT + _COLUMN / 2 + _NODE for row in rows}
    for row in rows:
        room = left_provision - _COLUMN - names[row.number]
        if len(row.step.name) * _LETTER > room:
            missing = len(row.step.name) * _LETTER - room
            raise InputError(
                f"the step {row.step.name!r} does not fit; draw it at least "
                f"{int(width + missing) + 1} px wide"
            )

    # the height of each step: its name and the lines its settings need
    settings: dict[str, list[str]] = {}
    middles: dict[str, float] = {}  # the height of the mark of each step
    rules: list[float] = []  # where a new phase begins
    y = _PAD
    for before, row in zip([None, *rows], rows, strict=False):
        if before is not None and before.phase != row.phase:
            rules.append(y)
            y += _GAP
        letters = int((left_provision - _COLUMN - names[row.number]) / _LETTER)
        settings[row.number] = _get_settings(row.step, letters)
        middles[row.number] = y + _LINE / 2
        y += _LINE * (1 + len(settings[row.number])) + _GAP
    height = y - _GAP + _PAD

    drawing = Drawing(
        width,
        height,
        scope=compute_scope_id(
            "protocol", [(row.number, row.phase, repr(row.step)) for row in rows], width
        ),
        label="; ".join(f"{row.number} {row.step.name}" for row in rows),
    )
    for rule in rules:
        drawing.rule(_PAD, rule, width - _PAD, rule)
    top = [middles[row.number] for row in rows if row.depth == 0]
    if len(top) > 1:
        drawing.line("structure", spine, top[0], spine, top[-1])

    base = FONT_SIZE_PX * 0.35  # from the middle of a line of text down to its base
    phase = None
    for row in rows:
        y, x = middles[row.number], spine + row.depth * _INDENT
        name = f"step-{row.number.replace('.', '-')}"
        if row.phase != phase and row.phase is not None:
            drawing.label(_PAD, y + base, row.phase, ink="strong", is_name=True, anchor="start")
        phase = row.phase
        if isinstance(row.step, Loop):
            inner = [f"{row.number}.{place}" for place in range(1, len(row.step.block) + 1)]
            _draw_way_back(drawing, x + _INDENT, middles[inner[0]], middles[inner[-1]])
        mark = drawing.add("subject", "g", {"id": name, "class": "step"})
        reads = ", ".join(fact.name for fact in row.step.get_reads()) or "nothing"
        writes = ", ".join(fact.name for fact in row.step.get_writes())
        drawing.add(mark, "title", text=f"{row.step.name} reads {reads} and writes {writes}")
        circle = {"cx": x, "cy": y, "r": _NODE}
        size = {side: format_number(value) for side, value in circle.items()}
        drawing.add(mark, "circle", {"class": "node", **size})
        drawing.label(left_number, y + base, row.number, anchor="start")
        drawing.label(names[row.number], y + base, row.step.name, ink="strong", anchor="start")
        for place, text in enumerate(settings[row.number], start=1):
            drawing.label(names[row.number], y + base + place * _LINE, text, anchor="start")
        if row.step.provision:
            drawing.label(left_provision, y + base, row.step.provision, anchor="start")
    return drawing.svg()


def _draw_way_back(drawing: Drawing, x: float, top: float, bottom: float) -> None:
    """The line through the steps of a loop, and the way from the last back to the first."""
    if top == bottom:  # one step: the way back needs some height to be seen
        top, bottom = top - 4, bottom + 4
    left = x - _INDENT / 2
    drawing.line("structure", x, top, x, bottom)
    points = [(x, bottom), (left, bottom), (left, top), (x - _NODE - 1, top)]
    path = "M" + " L".join(f"{format_number(a)},{format_number(b)}" for a, b in points)
    drawing.add("structure", "path", {"class": "structure", "d": path})
    tip = x - _NODE - 1
    head = [(tip - 4, top - 3), (tip, top), (tip - 4, top + 3)]
    path = "M" + " L".join(f"{format_number(a)},{format_number(b)}" for a, b in head)
    drawing.add("structure", "path", {"class": "structure", "d": path})
