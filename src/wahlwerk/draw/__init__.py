"""Drawings of what a run found, as SVG, with nothing but the standard library.

A drawing reads a chamber, a protocol or plain numbers and decides nothing. The style is described
in ``docs/drawing.md``.
"""

from wahlwerk.draw.chamber import compute_seat_layout, draw_chamber, draw_chamber_card
from wahlwerk.draw.protocol import draw_protocol
from wahlwerk.draw.seating import SEATING_PLANS, SeatingPlan, SeatLayout
from wahlwerk.draw.shares import draw_disproportionality, draw_shares
from wahlwerk.draw.svg import Html, Svg

__all__ = [
    "SEATING_PLANS",
    "Html",
    "SeatLayout",
    "SeatingPlan",
    "Svg",
    "compute_seat_layout",
    "draw_chamber",
    "draw_chamber_card",
    "draw_disproportionality",
    "draw_protocol",
    "draw_shares",
]
