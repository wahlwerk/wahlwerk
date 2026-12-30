"""What a popular vote is recorded as: the counts per unit."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass

from wahlwerk.errors import InputError

__all__ = ["Counts", "INVALID", "Tally", "TallyRow", "VOTES"]

VOTES = "votes"
"""The kind of count that is cast for an option. Every other kind counts people or
papers (those entitled to vote, those who voted, invalid votes) and has no option."""

INVALID = "invalid"
"""The kind of count for votes that were cast and are valid for no option."""


@dataclass(frozen=True, slots=True)
class TallyRow:
    """One count at one unit.

    Parameters
    ----------
    unit : str
        The unit the count was taken in, e.g. a polling district.
    kind : str
        What is counted: ``votes``, or a kind the data declares (``eligible``).
    section : str or None
        The vote on the paper the count belongs to, where a paper carries several.
    channel : str or None
        How the votes were cast (at the polling station, by post), where recorded.
    option : str or None
        What the votes were cast for. Set for ``votes`` and only for them.
    count : int
        The number counted, never negative.
    """

    unit: str
    kind: str
    section: str | None
    channel: str | None
    option: str | None
    count: int

    def __post_init__(self) -> None:
        if self.count < 0:
            raise InputError(f"a count cannot be negative: {self}")
        if self.kind == VOTES and (self.section is None or self.option is None):
            raise InputError(f"a row of votes names its section and its option: {self}")
        if self.kind != VOTES and self.option is not None:
            raise InputError(f"only votes are cast for an option: {self}")

    @property
    def key(self) -> tuple[str, str, str | None, str | None, str | None]:
        """What the row counts; a tally holds each key once."""
        return (self.unit, self.kind, self.section, self.channel, self.option)


class Tally:
    """The counts of one popular vote at the lowest units they were recorded for.

    Parameters
    ----------
    rows : Iterable of TallyRow
        The counts. Each combination of unit, kind, section, channel and option may
        appear once.
    """

    def __init__(self, rows: Iterable[TallyRow]) -> None:
        self._rows: tuple[TallyRow, ...] = tuple(rows)
        if not self._rows:
            raise InputError("a tally needs at least one row")
        seen: set[tuple[str, str, str | None, str | None, str | None]] = set()
        for row in self._rows:
            if row.key in seen:
                raise InputError(f"the tally counts the same thing twice: {row.key}")
            seen.add(row.key)
        self._kinds = frozenset(row.kind for row in self._rows)

    @property
    def rows(self) -> tuple[TallyRow, ...]:
        """Every row, in the order given."""
        return self._rows

    def __len__(self) -> int:
        return len(self._rows)

    def get_units(self) -> frozenset[str]:
        """Every unit a count was taken in."""
        return frozenset(row.unit for row in self._rows)

    def compute_total(
        self,
        kind: str,
        *,
        section: str | None = None,
        channel: str | None = None,
        units: Collection[str] | None = None,
    ) -> int:
        """The sum of all counts of ``kind``, narrowed by what is given.

        Raises
        ------
        InputError
            If the tally holds no count of ``kind`` at all. A sum of nothing would
            look like a result.
        """
        if kind not in self._kinds:
            raise InputError(
                f"the tally has no count of kind {kind!r}; it has {sorted(self._kinds)}"
            )
        return sum(
            row.count
            for row in self._rows
            if row.kind == kind
            and (section is None or row.section == section)
            and (channel is None or row.channel == channel)
            and (units is None or row.unit in units)
        )

    def compute_votes_by_option(
        self, section: str, *, units: Collection[str] | None = None
    ) -> dict[str, int]:
        """The votes of ``section`` per option, all channels together.

        Raises
        ------
        InputError
            If the tally holds no votes of ``section``.
        """
        votes: dict[str, int] = {}
        for row in self._rows:
            if row.kind != VOTES or row.section != section:
                continue
            if units is not None and row.unit not in units:
                continue
            assert row.option is not None  # a row of votes always names its option
            votes[row.option] = votes[row.option] + row.count if row.option in votes else row.count
        if not votes:
            raise InputError(f"the tally has no votes of section {section!r} for these units")
        return votes


@dataclass(frozen=True)
class Counts:
    """The votes of one section, summed to the units of one level.

    Parameters
    ----------
    section : str
        The vote that was counted.
    level : str
        The level of the units the rows are for.
    by : str
        What a column is: ``option``, ``party``, or ``eligible party`` for the parties
        left after a threshold.
    rows : Mapping of str to Mapping of str to int
        Per unit, the votes per column.
    """

    section: str
    level: str
    by: str
    rows: Mapping[str, Mapping[str, int]]

    def compute_column_totals(self) -> dict[str, int]:
        """The votes per column, all units together."""
        total: dict[str, int] = {}
        for row in self.rows.values():
            for name, count in row.items():
                total[name] = total[name] + count if name in total else count
        return total
