"""The drawing of a law lists what a run goes through, in the same order."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Sequence
from datetime import date
from fractions import Fraction
from functools import partial
from itertools import combinations
from pathlib import Path

import pytest

from wahlwerk import calc
from wahlwerk.draw import draw_protocol
from wahlwerk.draw.style import FONT_SIZE_PX, LETTER_WIDTH_PX
from wahlwerk.engine import Loop, Phase, Step
from wahlwerk.errors import InputError
from wahlwerk.io import get_folder, read_bundle
from wahlwerk.law import Law
from wahlwerk.rules import ApplyThreshold, ApportionSeats, get_election_inputs
from wahlwerk.systems.de import LAWS

SVG = "{http://www.w3.org/2000/svg}"
LETTER, LINE = LETTER_WIDTH_PX, float(FONT_SIZE_PX)
ARCHIVE = Path(__file__).parents[3] / "wahlwerk-data" / "elections"
# elections in which every loop of the law ran
ELECTIONS = {
    "de.be.lwahlg.2006": date(2016, 9, 18),
    "de.be.lwahlg.2025": date(2026, 9, 20),
    "de.mv.lkwg.2011": date(2021, 9, 26),
    "de.st.lwg.2021": date(2021, 6, 6),
}


def get_labels(svg: str) -> list[ET.Element]:
    return list(ET.fromstring(svg).iter(f"{SVG}text"))


def get_drawn(svg: str, protocol: Sequence[Step | Phase]) -> list[tuple[str, str]]:
    """The name and the provision of every step, read off the drawing from top to bottom."""
    root = ET.fromstring(svg)
    marks = [g for g in root.iter(f"{SVG}g") if g.get("class") == "step"]
    drawn = []
    for mark in marks:
        height = float(mark.find(f"{SVG}circle").attrib["cy"])  # type: ignore[union-attr]
        base = height + 0.35 * FONT_SIZE_PX
        line = [t for t in get_labels(svg) if abs(float(t.attrib["y"]) - base) < 0.1]
        line.sort(key=lambda text: float(text.attrib["x"]))
        drawn.append((line[-2].text or "", line[-1].text or ""))
    assert [float(m[1].attrib["cy"]) for m in marks] == sorted(
        float(m[1].attrib["cy"]) for m in marks
    )
    return drawn


@pytest.mark.parametrize("law", list(LAWS), ids=lambda law: law.id)
def test_the_drawing_lists_every_step_of_the_law(law: Law) -> None:
    drawn = get_drawn(draw_protocol(law.protocol), law.protocol)
    assert drawn == [(step.name, step.provision) for step in law.get_steps()]


@pytest.mark.parametrize("law_id", ELECTIONS)
def test_the_drawing_has_the_order_of_the_trace(law_id: str) -> None:
    law = LAWS[law_id]
    folder = ARCHIVE / get_folder(law.body) / ELECTIONS[law_id].isoformat()
    trace = law.run(get_election_inputs(read_bundle(folder), law.inputs))
    drawn = get_drawn(draw_protocol(law.protocol), law.protocol)
    # a round repeats the steps of a loop, so each step counts where it ran first
    ran = list(dict.fromkeys((e.step, e.provision, e.within) for e in trace.entries))
    # a loop is drawn above its steps; in the trace it appears only when it sets something
    loops = {step.name for step in law.get_steps() if isinstance(step, Loop)}
    assert [(step, provision) for step, provision, _ in ran if step not in loops] == [
        (step, provision) for step, provision in drawn if step not in loops
    ]


@pytest.mark.parametrize("law", list(LAWS), ids=lambda law: law.id)
def test_labels_stay_in_the_picture_and_off_each_other(law: Law) -> None:
    svg = draw_protocol(law.protocol)
    width, height = (float(ET.fromstring(svg).attrib[side]) for side in ("width", "height"))
    boxes = []
    for text in get_labels(svg):
        x, y = float(text.attrib["x"]), float(text.attrib["y"])
        boxes.append((x, y - 0.75 * LINE, x + len(text.text or "") * LETTER, y + 0.2 * LINE))
    assert all(b[0] >= 0 and b[1] >= 0 and b[2] <= width and b[3] <= height for b in boxes)
    for one, two in combinations(boxes, 2):
        assert one[2] <= two[0] or two[2] <= one[0] or one[3] <= two[1] or two[3] <= one[1]


def test_plain_steps_are_drawn_without_a_law_and_settings_in_words() -> None:
    droop = partial(calc.compute_largest_remainder, quota=calc.compute_droop_quota)
    svg = draw_protocol(
        [
            ApplyThreshold(share=Fraction(3, 100), section="list", level="land"),
            ApportionSeats(method=droop, section="list", level="land"),
        ]
    )
    texts = [text.text for text in get_labels(svg)]
    assert texts[:3] == ["1", "ApplyThreshold", "share 3/100; section list; level land"]
    assert (
        "method compute_largest_remainder(quota=compute_droop_quota); section list; level land"
        in texts
    )


def test_nothing_to_draw_and_too_little_room_are_refused() -> None:
    with pytest.raises(InputError, match="without steps"):
        draw_protocol([])
    with pytest.raises(InputError, match=r"draw it at least \d+ px wide"):
        draw_protocol(LAWS["de.st.lwg.2021"].protocol, width=300)
