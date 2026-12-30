"""Phase ``form``: putting the mandates together as the chamber."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import ClassVar, cast

from wahlwerk.engine import Step
from wahlwerk.facts import Fact
from wahlwerk.model import Chamber, Mandate, UnitResult
from wahlwerk.rules.election.facts import SEATS_LIST, SIZE_MINIMUM
from wahlwerk.rules.shared import CHAMBER, MANDATES_UNIT

__all__ = ["FormChamber"]


@dataclass(frozen=True, kw_only=True)
class FormChamber(Step):
    """Put the chamber together: the seat of every unit, and each party's list seats.

    Parameters
    ----------
    provision : str or None
        The provision of the law this step follows.
    """

    phases: ClassVar[frozenset[str] | None] = frozenset({"form"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (MANDATES_UNIT, SEATS_LIST, SIZE_MINIMUM)

    def get_writes(self) -> tuple[Fact, ...]:
        return (CHAMBER,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        winners = cast(tuple[UnitResult, ...], facts["mandates_unit"])
        seats_list = cast(dict[str, int], facts["seats_list"])
        mandates = [Mandate(w.unit, w.party, w.unit) for w in winners]
        for party, seats in seats_list.items():
            mandates += [Mandate(f"list.{party}.{n:03d}", party, None) for n in range(1, seats + 1)]
        return {"chamber": Chamber(tuple(mandates), cast(int, facts["size_minimum"]))}
