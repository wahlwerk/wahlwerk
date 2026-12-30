"""A toy law of three steps, run on a toy tally, with every state printed.

Run it with ``uv run python examples/toy_law.py``. The law belongs to no country: it
adds up the votes of three districts, drops the lists under a threshold and gives out
the seats by largest remainder.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import cast

from wahlwerk import Fact, Law, Step, Trace, UnresolvedTieError

TALLY = Fact("tally", dict, "The valid votes per district and list.")
VOTES = Fact("votes", dict, "The valid votes per list, all districts together.")
ELIGIBLE = Fact("eligible_votes", dict, "The votes of the lists that passed the threshold.")
SEATS = Fact("seats", dict, "The seats of each list.")


@dataclass(frozen=True, kw_only=True)
class SumVotes(Step):
    """Add up the votes of all districts per list."""

    def get_reads(self) -> tuple[Fact, ...]:
        return (TALLY,)

    def get_writes(self) -> tuple[Fact, ...]:
        return (VOTES,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        tally = cast(dict[str, dict[str, int]], facts["tally"])
        votes: dict[str, int] = {}
        for district in tally.values():
            for name, count in district.items():
                votes[name] = votes[name] + count if name in votes else count
        return {"votes": votes}


@dataclass(frozen=True, kw_only=True)
class ApplyThreshold(Step):
    """Keep the lists with at least ``share`` of all valid votes."""

    share: Fraction

    def get_reads(self) -> tuple[Fact, ...]:
        return (VOTES,)

    def get_writes(self) -> tuple[Fact, ...]:
        return (ELIGIBLE,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        votes = cast(dict[str, int], facts["votes"])
        total = sum(votes.values())
        # compared as whole numbers, so no rounding decides who is in
        kept = {
            name: count
            for name, count in votes.items()
            if count * self.share.denominator >= total * self.share.numerator
        }
        return {"eligible_votes": kept}


@dataclass(frozen=True, kw_only=True)
class ApportionByLargestRemainder(Step):
    """Give out ``seats`` by the Hare quota and the largest remainders."""

    seats: int

    def get_reads(self) -> tuple[Fact, ...]:
        return (ELIGIBLE,)

    def get_writes(self) -> tuple[Fact, ...]:
        return (SEATS,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        votes = cast(dict[str, int], facts["eligible_votes"])
        total = sum(votes.values())
        ideal = {name: Fraction(count * self.seats, total) for name, count in votes.items()}
        seats = {name: int(share) for name, share in ideal.items()}  # the whole part
        left = self.seats - sum(seats.values())
        by_remainder = sorted(ideal, key=lambda name: ideal[name] - seats[name], reverse=True)
        if 0 < left < len(by_remainder):
            last_in, first_out = by_remainder[left - 1], by_remainder[left]
            if ideal[last_in] - seats[last_in] == ideal[first_out] - seats[first_out]:
                raise UnresolvedTieError(
                    f"{last_in!r} and {first_out!r} have the same remainder for the last "
                    "seat; the law decides this by lot, and no lot is on record"
                )
        for name in by_remainder[:left]:
            seats[name] += 1
        return {"seats": seats}


TOY_LAW = Law(
    id="example.toy.2026",
    title="Toy law",
    body="example.council",
    matter="election",
    version="As written in this file.",
    inputs=(TALLY,),
    protocol=(
        SumVotes(provision="Sec. 1"),
        ApplyThreshold(share=Fraction(5, 100), provision="Sec. 2"),
        ApportionByLargestRemainder(seats=10, provision="Sec. 3"),
    ),
)

TOY_TALLY: dict[str, dict[str, int]] = {
    "north": {"a": 410, "b": 300, "c": 250, "d": 40},
    "south": {"a": 380, "b": 330, "c": 260, "d": 30},
    "east": {"a": 440, "b": 290, "c": 240, "d": 30},
}


def main() -> Trace:
    """Run the toy law, print the trace and one reform, and return the trace."""
    trace = TOY_LAW.run({TALLY: TOY_TALLY})
    print(trace)  # noqa: T201
    # A reform is the same law with one step changed.
    reform = TOY_LAW.with_changes(
        id="example.toy.2026.no-threshold",
        protocol=(TOY_LAW.protocol[0], ApplyThreshold(share=Fraction(0)), TOY_LAW.protocol[2]),
    )
    print("without the threshold:", reform.run({TALLY: TOY_TALLY}).get_fact("seats"))  # noqa: T201
    return trace


if __name__ == "__main__":
    main()
