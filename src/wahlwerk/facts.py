"""Facts: the named, typed values a run passes from step to step.

The set of facts is open. The engine knows none by name: a step declares the facts it
reads and writes, and a new system declares the facts its laws need.
"""

from __future__ import annotations

from dataclasses import dataclass

from wahlwerk.errors import LawError

__all__ = ["Fact"]


@dataclass(frozen=True)
class Fact:
    """The declaration of one fact.

    Parameters
    ----------
    name : str
        The name steps read and write it by, e.g. ``size_chamber``.
    kind : type
        The type every value of the fact has.
    description : str
        What the fact is, in one sentence.
    """

    name: str
    kind: type
    description: str

    def __post_init__(self) -> None:
        if not self.name or self.name != self.name.strip():
            raise LawError(f"a fact needs a name without surrounding spaces, got {self.name!r}")
        if not self.description:
            raise LawError(f"fact {self.name!r} needs a description")

    def holds(self, value: object) -> bool:
        """Whether ``value`` has the declared type."""
        return isinstance(value, self.kind)
