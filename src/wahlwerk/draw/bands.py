"""A chamber as a plain shape: one band along its rows, cut into a stretch per party.

A seating plan gives the middle line of its rows (:attr:`SeatLayout.bands`) and their depth.
Each party gets a stretch as long as its share of the seats. Geometry is in the unit
coordinates of :mod:`wahlwerk.draw.seating`.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from wahlwerk.draw.seating import Guide, Point

__all__ = ["Stretch", "compute_stretches", "get_place"]

_SMALL = 1e-9
"""Shorter than this is nothing."""


@dataclass(frozen=True)
class _Piece:
    """A straight line, or an arc of at most a half circle that turns with the clock."""

    start: Point
    end: Point
    radius: float

    @property
    def angle(self) -> float:
        """The angle an arc turns by."""
        chord = math.dist(self.start, self.end)
        return 2 * math.asin(min(1.0, chord / (2 * self.radius)))

    @property
    def length(self) -> float:
        if not self.radius:
            return math.dist(self.start, self.end)
        return self.angle * self.radius

    def get_place(self, part: float) -> tuple[Point, Point]:
        """The point after a part of the way, and the direction there."""
        (x, y), (to_x, to_y) = self.start, self.end
        chord = math.dist(self.start, self.end)
        along = (to_x - x) / chord, (to_y - y) / chord
        if not self.radius:
            return (x + part * (to_x - x), y + part * (to_y - y)), along
        # the centre lies on the right of the way, as the arc turns with the clock
        away = math.sqrt(max(0.0, self.radius**2 - (chord / 2) ** 2))
        centre = (x + to_x) / 2 + away * along[1], (y + to_y) / 2 - away * along[0]
        angle = math.atan2(y - centre[1], x - centre[0]) - part * self.angle
        cos, sin = math.cos(angle), math.sin(angle)
        return (centre[0] + self.radius * cos, centre[1] + self.radius * sin), (sin, -cos)

    def cut(self, first: float, last: float) -> _Piece:
        """The part between two parts of the way."""
        return _Piece(self.get_place(first)[0], self.get_place(last)[0], self.radius)


@dataclass(frozen=True)
class Stretch:
    """A part of a band with its outline, its middle and its length."""

    outline: Guide
    """All around: with the band on its left side, back on its right one. The radius of an arc
    that turns against the clock is negative."""
    middle: Point
    length: float


def _get_pieces(bands: Sequence[Guide]) -> list[list[_Piece]]:
    return [
        [
            piece
            for (x, y, _), (to_x, to_y, radius) in zip(band, band[1:], strict=False)
            if (piece := _Piece((x, y), (to_x, to_y), radius)).length > _SMALL
        ]
        for band in bands
    ]


def _move(place: tuple[Point, Point], aside: float) -> Point:
    """A point beside the band: to the left of its direction, or to the right if negative."""
    (x, y), (to_x, to_y) = place
    return x - aside * to_y, y + aside * to_x


def _get_outline(pieces: Sequence[_Piece], depth: float) -> Guide:
    half = depth / 2
    points = [(*_move(pieces[0].get_place(0), half), 0.0)]
    for piece in pieces:
        points.append((*_move(piece.get_place(1), half), piece.radius and piece.radius + half))
    points.append((*_move(pieces[-1].get_place(1), -half), 0.0))
    for piece in reversed(pieces):
        points.append((*_move(piece.get_place(0), -half), piece.radius and half - piece.radius))
    return tuple(points)


def compute_stretches(
    bands: Sequence[Guide], depth: float, counts: Sequence[int]
) -> list[list[Stretch]]:
    """For every count its stretches of the bands, in proportion to the sum of all.

    A count that goes on from one band to the next has one stretch on each.
    """
    all_pieces = _get_pieces(bands)
    whole = sum(piece.length for pieces in all_pieces for piece in pieces)
    total = sum(counts)
    found: list[list[Stretch]] = []
    before = 0
    for count in counts:
        first, last = whole * before / total, whole * (before + count) / total
        before += count
        stretches, at = [], 0.0
        for pieces in all_pieces:
            inside: list[_Piece] = []
            for piece in pieces:
                low = max(first, at) - at
                high = min(last, at + piece.length) - at
                if high - low > _SMALL:
                    inside.append(piece.cut(low / piece.length, high / piece.length))
                at += piece.length
            if inside:
                length = sum(piece.length for piece in inside)
                middle, _ = _find(inside, length / 2)
                stretches.append(Stretch(_get_outline(inside, depth), middle, length))
        found.append(stretches)
    return found


def _find(pieces: Sequence[_Piece], way: float) -> tuple[Point, Point]:
    """The point and the direction after some way along pieces that follow each other."""
    for piece in pieces:
        if way <= piece.length + _SMALL:
            return piece.get_place(min(1.0, way / piece.length))
        way -= piece.length
    raise AssertionError("the way is longer than the band")


def get_place(bands: Sequence[Guide], part: float) -> tuple[Point, Point] | None:
    """The point and the direction after a part of all bands, or None between two of them."""
    all_pieces = [pieces for pieces in _get_pieces(bands) if pieces]
    lengths = [sum(piece.length for piece in pieces) for pieces in all_pieces]
    way = part * sum(lengths)
    for pieces, length in zip(all_pieces, lengths, strict=True):
        if abs(way - length) <= _SMALL and pieces is not all_pieces[-1]:
            return None
        if way < length:
            return _find(pieces, way)
        way -= length
    return all_pieces[-1][-1].get_place(1)
