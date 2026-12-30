"""What a popular vote is recorded as: the tally and the hierarchies of its units.

These classes know no country. Which kinds of count, sections and levels exist is said
by the data, and checked against what the data declares.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date

from wahlwerk.errors import InputError

__all__ = [
    "VOTES",
    "Chamber",
    "Counts",
    "Decision",
    "Division",
    "Hierarchy",
    "Mandate",
    "Tally",
    "TallyRow",
    "UnitResult",
]

VOTES = "votes"
"""The kind of count that is cast for an option. Every other kind counts people or
papers (those entitled to vote, those who voted, invalid votes) and has no option."""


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


class Hierarchy:
    """One way the units of a vote group upwards: by constituency, by municipality.

    Parameters
    ----------
    name : str
        The name of the hierarchy, e.g. ``electoral``.
    units : Mapping of str to tuple of (str, str or None)
        For every unit its level and the unit it lies in (``None`` at the top).
    """

    def __init__(self, name: str, units: Mapping[str, tuple[str, str | None]]) -> None:
        self.name = name
        self._units: dict[str, tuple[str, str | None]] = dict(units)
        for unit, (_, parent) in self._units.items():
            if parent is not None and parent not in self._units:
                raise InputError(
                    f"hierarchy {name!r}: unit {unit!r} lies in {parent!r}, which is not listed"
                )
        for unit in self._units:  # walking up must end at a top unit
            seen = {unit}
            parent = self._units[unit][1]
            while parent is not None:
                if parent in seen:
                    raise InputError(f"hierarchy {name!r}: unit {unit!r} lies in itself")
                seen.add(parent)
                parent = self._units[parent][1]

    def __contains__(self, unit: object) -> bool:
        return unit in self._units

    def __len__(self) -> int:
        return len(self._units)

    def get_items(self) -> tuple[tuple[str, str, str | None], ...]:
        """Every unit with its level and the unit it lies in, sorted by unit."""
        return tuple((unit, level, parent) for unit, (level, parent) in sorted(self._units.items()))

    def _entry(self, unit: str) -> tuple[str, str | None]:
        if unit not in self._units:
            raise InputError(f"hierarchy {self.name!r} has no unit {unit!r}")
        return self._units[unit]

    def get_level(self, unit: str) -> str:
        """The level of ``unit``."""
        return self._entry(unit)[0]

    def get_parent(self, unit: str) -> str | None:
        """The unit that ``unit`` lies in, ``None`` at the top."""
        return self._entry(unit)[1]

    def get_levels(self) -> frozenset[str]:
        """Every level that occurs."""
        return frozenset(level for level, _ in self._units.values())

    def get_units_at(self, level: str) -> tuple[str, ...]:
        """Every unit of ``level``, sorted."""
        found = tuple(sorted(unit for unit, (its, _) in self._units.items() if its == level))
        if not found:
            raise InputError(
                f"hierarchy {self.name!r} has no level {level!r}; "
                f"it has {sorted(self.get_levels())}"
            )
        return found

    def get_ancestor(self, unit: str, level: str) -> str:
        """The unit of ``level`` that ``unit`` lies in, or ``unit`` itself.

        Raises
        ------
        InputError
            If nothing of ``level`` lies above ``unit``.
        """
        current: str | None = unit
        while current is not None:
            its_level, parent = self._entry(current)
            if its_level == level:
                return current
            current = parent
        raise InputError(f"hierarchy {self.name!r}: nothing of level {level!r} above {unit!r}")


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


@dataclass(frozen=True)
class UnitResult:
    """Who won the seat of one unit, e.g. a constituency.

    Parameters
    ----------
    unit : str
        The unit.
    option : str
        The winning option.
    party : str or None
        The party behind it, ``None`` for an independent candidate.
    votes : int
        The votes it won with.
    """

    unit: str
    option: str
    party: str | None
    votes: int


@dataclass(frozen=True)
class Mandate:
    """One seat and how it was won.

    Parameters
    ----------
    id : str
        The key of the seat: the unit it was won in, or ``list.<party>.<number>``.
    party : str or None
        The party the seat belongs to, ``None`` for an independent member.
    won_in : str or None
        The unit the seat was won in, ``None`` for a seat from a list.
    """

    id: str
    party: str | None
    won_in: str | None


@dataclass(frozen=True)
class Chamber:
    """The mandates of a body at one time.

    Parameters
    ----------
    mandates : tuple of Mandate
        Every seat, each once.
    size_minimum : int or None
        The number of seats the law gives the body at least, where it says so.
    """

    mandates: tuple[Mandate, ...]
    size_minimum: int | None = None

    def __post_init__(self) -> None:
        ids = [mandate.id for mandate in self.mandates]
        twice = sorted({key for key in ids if ids.count(key) > 1})
        if twice:
            raise InputError(f"a chamber holds each mandate once; twice: {twice[:3]}")

    @property
    def size(self) -> int:
        """The number of seats."""
        return len(self.mandates)

    def get_seats_by_party(self) -> dict[str | None, int]:
        """The seats per party; independent members are counted under ``None``."""
        seats: dict[str | None, int] = {}
        for mandate in self.mandates:
            seats[mandate.party] = seats[mandate.party] + 1 if mandate.party in seats else 1
        return seats


@dataclass(frozen=True)
class Division:
    """The votes of a chamber on one question, ballot by ballot.

    What can be voted for is not limited: the options are the names the record uses
    (yes, no and abstain, or the names of several persons). A secret vote is recorded
    as counts per option.

    Parameters
    ----------
    body : str
        The key of the body that voted.
    day : date
        The day of the vote.
    matter : str
        What kind of decision this is, as the key the law for it is found by, e.g.
        ``election-of-head-of-government``.
    subject : str
        What was voted on, in words.
    options : tuple of str
        Every option a vote could be cast for.
    candidates : tuple of str
        The options that can win: ``yes`` for a motion, the persons in an election.
    ballots : tuple of Mapping of str to int
        Per ballot, in order, the votes per option.
    is_secret : bool
        Whether the vote was secret, so that only counts exist.
    parties : Mapping of str to str
        For a candidate who is a person, the party he or she belongs to.
    """

    body: str
    day: date
    matter: str
    subject: str
    options: tuple[str, ...]
    candidates: tuple[str, ...]
    ballots: tuple[Mapping[str, int], ...]
    is_secret: bool
    parties: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.ballots:
            raise InputError(f"the division on {self.subject!r} holds no ballot")
        unknown = sorted(set(self.candidates) - set(self.options))
        if not self.candidates or unknown:
            raise InputError(
                f"the candidates of a division are among its options; "
                f"candidates {list(self.candidates)}, options {list(self.options)}"
            )
        for number, ballot in enumerate(self.ballots, start=1):
            for option, count in ballot.items():
                if option not in self.options or count < 0:
                    raise InputError(
                        f"ballot {number}: {count} votes for {option!r}; the options are "
                        f"{list(self.options)} and a count is never negative"
                    )


@dataclass(frozen=True)
class Decision:
    """What a ballot decided, with the numbers it rests on.

    Parameters
    ----------
    is_reached : bool
        Whether a candidate got the votes the rule asks for.
    chosen : str or None
        The winning candidate, ``None`` if none won.
    votes : int
        The votes of the leading candidate.
    votes_needed : int
        The votes the rule asks for.
    base : str
        What the majority was taken of, e.g. ``members``.
    number_ballot : int
        The ballot this was decided in, counted from 1.
    """

    is_reached: bool
    chosen: str | None
    votes: int
    votes_needed: int
    base: str
    number_ballot: int
