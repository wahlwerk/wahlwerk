"""Shares and gaps are drawn with every label in the picture and none on another."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from itertools import combinations

import pytest

from wahlwerk.draw import draw_disproportionality, draw_shares
from wahlwerk.draw.style import FONT_SIZE_PX, LETTER_WIDTH_PX
from wahlwerk.errors import InputError

VOTES = {"a": 371, "b": 208, "c": 110, "d": 84, "e": 64, "f": 59, "rest": 104}
SEATS = {"a": 40, "b": 23, "c": 12, "d": 9, "e": 7, "f": 6, "rest": 0}
LETTER, LINE = LETTER_WIDTH_PX, float(FONT_SIZE_PX)


def get_boxes(svg: str) -> list[tuple[float, float, float, float]]:
    """Left, top, right and bottom of every label."""
    boxes = []
    for text in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}text"):
        wide = len(text.text or "") * LETTER
        x, y = float(text.attrib["x"]), float(text.attrib["y"])
        left = x - {"start": 0.0, "middle": wide / 2, "end": wide}[text.attrib["text-anchor"]]
        boxes.append((left, y - 0.75 * LINE, left + wide, y + 0.2 * LINE))
    return boxes


@pytest.mark.parametrize(
    "svg",
    [
        draw_shares(VOTES),
        draw_shares({"a": 97, "b": 1, "c": 1, "d": 1}),
        draw_shares({"all": 3}),
        draw_disproportionality(VOTES, SEATS),
        draw_disproportionality({"a": 60, "b": 40}, {"a": 6, "b": 4}, width=400),
        draw_disproportionality(
            {"a": 60, "b": 36, "c": 2, "d": 2}, {"a": 6, "b": 4, "c": 0, "d": 0}
        ),
    ],
)
def test_labels_stay_in_the_picture_and_off_each_other(svg: str) -> None:
    root = ET.fromstring(svg)
    width, height = float(root.attrib["width"]), float(root.attrib["height"])
    boxes = get_boxes(svg)
    assert all(
        b[0] >= -1 and b[1] >= -1 and b[2] <= width + 1 and b[3] <= height + 1 for b in boxes
    )
    for one, two in combinations(boxes, 2):
        apart = one[2] <= two[0] or two[2] <= one[0] or one[3] <= two[1] or two[3] <= one[1]
        assert apart, (one, two)


def test_a_bar_is_as_wide_as_the_votes_and_as_high_as_the_gap() -> None:
    svg = draw_disproportionality({"a": 60, "b": 40}, {"a": 8, "b": 2}, width=404)
    bars = [
        (float(bar.attrib["width"]), float(bar.attrib["height"]))
        for bar in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}rect")
    ]
    assert [wide for wide, _ in bars] == [240, 160]
    assert bars[0][1] == bars[1][1] > 40  # 20 points more and 20 points fewer
    assert ">+20.0</text>" in svg and ">−20.0</text>" in svg


def test_a_name_without_a_count_has_no_slice_and_colours_give_the_order() -> None:
    svg = draw_shares({"a": 1, "b": 3, "c": 0}, colors={"b": "#111111", "a": "#222222"})
    assert re.findall(r"<title>(\w): ([\d.]+) %", svg) == [("b", "75.0"), ("a", "25.0")]


def test_what_cannot_be_drawn_is_refused() -> None:
    with pytest.raises(InputError, match="only on one side"):
        draw_disproportionality({"a": 1}, {"b": 1})
    with pytest.raises(InputError, match="at least 240"):
        draw_shares({"a": 1}, width=100)
    with pytest.raises(InputError, match="at least"):
        draw_disproportionality({"a": 1}, {"a": 1}, width=200)
    with pytest.raises(InputError, match="does not fit"):
        draw_shares({"a very long name of a party that nobody can read": 1, "b": 1})
