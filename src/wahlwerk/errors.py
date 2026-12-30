"""The errors wahlwerk raises, one class per kind of failure a caller treats differently.

Nothing in the package returns a fallback value when it cannot do its work. It raises
one of these, and the message says what was expected, what arrived and where.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from wahlwerk.trace import Trace

__all__ = [
    "InputError",
    "LawError",
    "MissingFactError",
    "SeatsOutsideError",
    "StepError",
    "UnresolvedTieError",
    "WahlwerkError",
]


class WahlwerkError(Exception):
    """Base class of every error the package raises on purpose.

    Attributes
    ----------
    trace : Trace or None
        When the error stopped a run, the trace up to the failing step, so the state
        before the failure can be looked at.
    """

    trace: Trace | None = None


class InputError(WahlwerkError):
    """Data that entered the package is wrong: a bundle, a tally row, a registry file."""


class LawError(WahlwerkError):
    """A law is written wrongly: its steps do not fit together."""


class MissingFactError(LawError):
    """A step reads a fact that no earlier step and no input has written."""


class StepError(WahlwerkError):
    """A step could not do its work on the facts it was given."""


class SeatsOutsideError(StepError):
    """More seats were won outside the division than the chamber has."""

    def __init__(self, message: str, *, outside: int, size: int) -> None:
        super().__init__(message)
        self.outside = outside
        self.size = size


class UnresolvedTieError(StepError):
    """A tie that the law settles by lot, and no recorded lot settles it."""
