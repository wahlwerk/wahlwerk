"""Every label can be read on what is behind it, in both themes."""

from __future__ import annotations

import pytest

from wahlwerk.draw.style import (
    LABEL_FAINT,
    LABEL_PLAIN,
    LABEL_STRONG,
    Tone,
    get_ink_on,
    get_tone,
)
from wahlwerk.systems.de import PARTY_COLORS

LIGHT = ("#ffffff", "#f6f5f1")  # a card, and the paper of the website
DARK = ("#1d1f24", "#15161a")


def compute_luminance(color: str) -> float:
    """The relative luminance of WCAG 2."""
    parts = [int(color[place : place + 2], 16) / 255 for place in (1, 3, 5)]
    linear = [
        part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def compute_contrast(one: str, two: str) -> float:
    low, high = sorted((compute_luminance(one), compute_luminance(two)))
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("ink", [LABEL_FAINT, LABEL_PLAIN, LABEL_STRONG], ids=str)
def test_a_label_has_a_contrast_of_at_least_4_5(ink: Tone) -> None:
    assert min(compute_contrast(ink.light, behind) for behind in LIGHT) >= 4.5
    assert min(compute_contrast(ink.dark, behind) for behind in DARK) >= 4.5


@pytest.mark.parametrize("party", PARTY_COLORS)
def test_a_number_can_be_read_on_the_colour_of_every_party(party: str) -> None:
    tone = get_tone(PARTY_COLORS[party])
    ink = get_ink_on(tone)
    assert compute_contrast(ink.light, tone.light) >= 4.5
    assert compute_contrast(ink.dark, tone.dark) >= 4.5
