"""What a popular vote is recorded as: the tally and the hierarchies of its units.

These classes know no country. Which kinds of count, sections and levels exist is said
by the data, and checked against what the data declares.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import date

from wahlwerk.errors import InputError

__all__ = [
    "ABSTAIN",
    "VOTES",
    "ByElection",
    "Caucus",
    "CaucusChange",
    "Chamber",
    "Counts",
    "Decision",
    "Departure",
    "Division",
    "Hierarchy",
    "Lot",
    "Mandate",
    "NextChamberMeets",
    "Quorum",
    "Reserve",
    "ReserveList",
    "Succession",
    "Tally",
    "TallyRow",
    "UnitResult",
]

VOTES = "votes"
"""The kind of count that is cast for an option. Every other kind counts people or
papers (those entitled to vote, those who voted, invalid votes) and has no option."""

ABSTAIN = "abstain"
"""The option of a division that stands for an abstention. A law may not count it as a
vote cast, so a record always uses this name."""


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


@dataclass(frozen=True, kw_only=True)
class Lot:
    """A draw that was held because the votes left a tie, and who won it.

    It is a record, never drawn here. It settles only the tie it was held for: the same
    names, tied over the same thing. That is either the seat of one unit, or the last of
    a number of seats that were divided.

    Parameters
    ----------
    section : str
        The vote on the paper the tie arose in.
    unit : str or None
        The unit whose seat was tied, ``None`` for a tie over the last seats of a division.
    seats_to_apportion : int or None
        The seats that were divided when the tie arose, ``None`` for the seat of a unit. A
        chamber that is raised divides again, and a tie at another size is another tie.
    tied : frozenset of str
        Everyone with an equal claim: options in a unit, parties in a division.
    winners : frozenset of str
        Those the lot gave a seat, one each.
    source : str or None
        The record of the draw, ``None`` if it is not known.

    Raises
    ------
    InputError
        If it names both a unit and a number of seats or neither, nobody or everybody
        wins, a winner was not tied, or the seat of a unit has several winners.
    """

    section: str
    unit: str | None = None
    seats_to_apportion: int | None = None
    tied: frozenset[str]
    winners: frozenset[str]
    source: str | None = None

    def __post_init__(self) -> None:
        if (self.unit is None) == (self.seats_to_apportion is None):
            raise InputError(
                "a lot names either the unit whose seat was tied or the seats that were "
                f"divided, got unit {self.unit!r} and seats {self.seats_to_apportion!r}"
            )
        if not self.winners < self.tied or not self.winners:
            raise InputError(
                f"a lot is won by some of those who were tied, not by none or all of them: "
                f"tied {sorted(self.tied)}, winners {sorted(self.winners)}"
            )
        if self.unit is not None and len(self.winners) != 1:
            raise InputError(
                f"the lot for {self.unit!r} gives one seat, but names {sorted(self.winners)}"
            )

    def is_for(self, section: str, place: str | int, tied: Collection[str]) -> bool:
        """Whether it was held for this tie; ``place`` is the unit or the seats divided."""
        own = self.unit if self.unit is not None else self.seats_to_apportion
        return self.section == section and own == place and self.tied == frozenset(tied)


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
    lot : Lot or None
        The lot that decided between options with the same number of votes, ``None`` if
        the votes did.
    """

    unit: str
    option: str
    party: str | None
    votes: int
    lot: Lot | None = None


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
    holder : str or None
        Who holds the seat, ``None`` while that is not on record. A placeholder such
        as ``cdu01`` stands for a member whose name is not on record.
    """

    id: str
    party: str | None
    won_in: str | None
    holder: str | None = None


@dataclass(frozen=True)
class Caucus:
    """A group of mandates that act together in a chamber.

    Parameters
    ----------
    id : str
        The key of the caucus.
    mandates : frozenset of str
        The ids of its mandates.
    """

    id: str
    mandates: frozenset[str]


@dataclass(frozen=True)
class Chamber:
    """The mandates of a body at one time, and the caucuses they form.

    Parameters
    ----------
    mandates : tuple of Mandate
        Every seat, each once.
    size_minimum : int or None
        The number of seats the law gives the body at least, where it says so.
    caucuses : tuple of Caucus
        The caucuses on record. A mandate is in at most one.
    vacant : frozenset of str
        The ids of the mandates nobody holds at this time. They stay seats of the
        chamber, and nobody votes for them.

    Raises
    ------
    InputError
        If a mandate or a holder appears twice, or a caucus is empty, named twice,
        or holds a mandate the chamber does not have or another caucus already has, or
        if a vacant mandate is unknown, has a holder or is in a caucus.
    """

    mandates: tuple[Mandate, ...]
    size_minimum: int | None = None
    caucuses: tuple[Caucus, ...] = ()
    vacant: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        for what, keys in (
            ("mandate", [mandate.id for mandate in self.mandates]),
            ("holder", [mandate.holder for mandate in self.mandates if mandate.holder]),
            ("caucus", [caucus.id for caucus in self.caucuses]),
        ):
            twice = sorted({key for key in keys if keys.count(key) > 1})
            if twice:
                raise InputError(f"a chamber holds each {what} once; twice: {twice[:3]}")
        known = {mandate.id for mandate in self.mandates}
        taken: set[str] = set()
        for caucus in self.caucuses:
            wrong = sorted(caucus.mandates - known) + sorted(caucus.mandates & taken)
            if not caucus.mandates or wrong:
                raise InputError(
                    f"caucus {caucus.id!r} is empty or holds mandates that are not in the "
                    f"chamber or already in another caucus: {wrong[:3]}"
                )
            taken |= caucus.mandates
        held = {mandate.id for mandate in self.mandates if mandate.holder}
        wrong = sorted((self.vacant - known) | (self.vacant & held) | (self.vacant & taken))
        if wrong:
            raise InputError(
                f"a vacant mandate is one of the chamber, without a holder and in no caucus; "
                f"these are not: {wrong[:3]}"
            )

    @property
    def size(self) -> int:
        """The number of seats, vacant ones included."""
        return len(self.mandates)

    @property
    def number_seated(self) -> int:
        """The number of seats somebody holds: those who can vote."""
        return len(self.mandates) - len(self.vacant)

    def get_mandate(self, mandate_id: str) -> Mandate:
        """The mandate with this id."""
        for mandate in self.mandates:
            if mandate.id == mandate_id:
                return mandate
        raise InputError(f"the chamber has no mandate {mandate_id!r}")

    def get_seats_by_party(self) -> dict[str | None, int]:
        """The seats per party, vacant ones included; independent members are under ``None``."""
        seats: dict[str | None, int] = {}
        for mandate in self.mandates:
            seats[mandate.party] = seats[mandate.party] + 1 if mandate.party in seats else 1
        return seats

    def get_caucus_of(self, mandate_id: str) -> str | None:
        """The caucus a mandate is in, ``None`` if it is in none."""
        for caucus in self.caucuses:
            if mandate_id in caucus.mandates:
                return caucus.id
        self.get_mandate(mandate_id)  # raises if there is no such mandate
        return None

    def get_seats_by_caucus(self) -> dict[str | None, int]:
        """The seats held per caucus; those in no caucus are counted under ``None``."""
        seats: dict[str | None, int] = {caucus.id: len(caucus.mandates) for caucus in self.caucuses}
        outside = self.number_seated - sum(seats.values())
        if outside:
            seats[None] = outside
        return seats

    def with_placeholder_holders(self) -> Chamber:
        """A copy in which every seat whose holder is not on record gets a placeholder.

        The placeholder is the party and a running number (``cdu01``, ``cdu02``),
        ``independent01`` for a seat of no party. It stands for a member whose name
        is not on record and says nothing about a person.
        """
        count: dict[str, int] = {}
        seated = []
        for mandate in self.mandates:
            if mandate.holder is not None or mandate.id in self.vacant:
                seated.append(mandate)
                continue
            group = mandate.party or "independent"
            count[group] = count[group] + 1 if group in count else 1
            seated.append(
                Mandate(mandate.id, mandate.party, mandate.won_in, f"{group}{count[group]:02d}")
            )
        return replace(self, mandates=tuple(seated))

    def with_holders(self, holders: Mapping[str, str]) -> Chamber:
        """A copy in which these mandates, by id, are held by these persons.

        Raises
        ------
        InputError
            If the chamber has no such mandate, or it is vacant or has a holder already.
        """
        for mandate_id in holders:
            if self.get_mandate(mandate_id).holder or mandate_id in self.vacant:
                raise InputError(f"mandate {mandate_id!r} is vacant or has a holder already")
        return replace(
            self,
            mandates=tuple(
                replace(m, holder=holders[m.id]) if m.id in holders else m for m in self.mandates
            ),
        )

    def with_caucuses_by_party(self) -> Chamber:
        """A copy in which the mandates of each party form one caucus.

        This is the usual case and not a rule: which members form a caucus is their
        own declaration, under the rules of procedure of the chamber. Seats of no
        party and vacant seats stay outside.
        """
        groups: dict[str, set[str]] = {}
        for mandate in self.mandates:
            if mandate.party is not None and mandate.id not in self.vacant:
                groups.setdefault(mandate.party, set()).add(mandate.id)
        caucuses = tuple(Caucus(party, frozenset(ids)) for party, ids in groups.items())
        return replace(self, caucuses=caucuses)

    def with_caucus(self, caucus: str | None, mandates: frozenset[str]) -> Chamber:
        """A copy in which these mandates are in ``caucus``, or in none if it is ``None``.

        They leave the caucus they were in. A caucus that does not exist yet is formed,
        and one that nobody is left in is gone.

        Raises
        ------
        InputError
            If no mandate is given, or one is unknown, vacant or in that caucus already.
        """
        wrong = sorted(
            mandate_id
            for mandate_id in mandates
            if self.get_caucus_of(mandate_id) == caucus or mandate_id in self.vacant
        )
        if not mandates or wrong:
            raise InputError(
                f"the mandates that change to caucus {caucus!r} are held and not in it yet; "
                f"these are not: {wrong[:3]}"
            )
        members = {c.id: c.mandates - mandates for c in self.caucuses}
        if caucus is not None:
            members[caucus] = mandates | (members[caucus] if caucus in members else frozenset())
        return replace(
            self, caucuses=tuple(Caucus(key, ids) for key, ids in members.items() if ids)
        )

    def with_vacancy(self, mandate_id: str) -> Chamber:
        """A copy in which nobody holds this mandate. It leaves its caucus."""
        if self.get_mandate(mandate_id).id in self.vacant:
            raise InputError(f"mandate {mandate_id!r} is vacant already")
        caucuses = [replace(c, mandates=c.mandates - {mandate_id}) for c in self.caucuses]
        return replace(
            self,
            mandates=tuple(
                replace(m, holder=None) if m.id == mandate_id else m for m in self.mandates
            ),
            caucuses=tuple(caucus for caucus in caucuses if caucus.mandates),
            vacant=self.vacant | {mandate_id},
        )

    def with_successor(self, mandate_id: str, holder: str) -> Chamber:
        """A copy in which ``holder`` takes this vacant mandate, in no caucus yet."""
        if self.get_mandate(mandate_id).id not in self.vacant:
            raise InputError(f"mandate {mandate_id!r} is not vacant")
        return replace(
            self,
            mandates=tuple(
                replace(m, holder=holder) if m.id == mandate_id else m for m in self.mandates
            ),
            vacant=self.vacant - {mandate_id},
        )

    def with_elected(self, mandate_id: str, party: str | None, holder: str | None) -> Chamber:
        """A copy in which this vacant mandate was won in a vote of its own.

        Unlike a successor, the winner may stand for another party than the member before.
        ``holder`` is ``None`` if the person is not on record.
        """
        if self.get_mandate(mandate_id).id not in self.vacant:
            raise InputError(f"mandate {mandate_id!r} is not vacant")
        return replace(
            self,
            mandates=tuple(
                replace(m, party=party, holder=holder) if m.id == mandate_id else m
                for m in self.mandates
            ),
            vacant=self.vacant - {mandate_id},
        )


@dataclass(frozen=True)
class Departure:
    """A member leaves the chamber.

    Parameters
    ----------
    day : date
        The first day the member no longer holds the seat.
    mandate : str
        The id of the mandate that becomes vacant.
    reason : str
        Why, as a short key, e.g. ``resignation`` or ``death``. The law says which
        reasons it covers.
    day_followed : date or None
        The first day the successor holds the seat. Until then it is vacant. ``None``
        if the successor followed on the same day, or nobody did.

    Raises
    ------
    InputError
        If the successor follows before the member leaves.
    """

    day: date
    mandate: str
    reason: str
    day_followed: date | None = None

    def __post_init__(self) -> None:
        if self.day_followed is not None and self.day_followed < self.day:
            raise InputError(
                f"mandate {self.mandate!r}: the successor follows on {self.day_followed}, "
                f"before the member leaves on {self.day}"
            )


@dataclass(frozen=True)
class CaucusChange:
    """Members join a caucus, or leave theirs and join none.

    That a caucus is formed is the same event: its first members join it.

    Parameters
    ----------
    day : date
        The first day the change counts.
    caucus : str or None
        The key of the caucus they are in from then on, ``None`` if they are in none.
    mandates : frozenset of str
        The ids of their mandates.
    """

    day: date
    caucus: str | None
    mandates: frozenset[str]


@dataclass(frozen=True)
class ByElection:
    """A vacant seat is filled by a vote in its unit.

    Parameters
    ----------
    day : date
        The first day the winner holds the seat.
    mandate : str
        The id of the mandate.
    holder : str or None
        The person who won, ``None`` if he or she is not on record.
    """

    day: date
    mandate: str
    holder: str | None = None


@dataclass(frozen=True)
class NextChamberMeets:
    """The chamber elected next meets for the first time.

    Parameters
    ----------
    day : date
        The day of that meeting.
    """

    day: date


@dataclass(frozen=True)
class Reserve:
    """A person on a list who was not elected and can follow.

    Parameters
    ----------
    name : str
        The person, or a placeholder.
    left_party_on : date or None
        The day the person left the party of the list or was expelled, ``None`` if that
        did not happen.
    out_because : str or None
        Why the person can no longer follow (declined, died), ``None`` if nothing is in
        the way.
    """

    name: str
    left_party_on: date | None = None
    out_because: str | None = None


@dataclass(frozen=True)
class ReserveList:
    """The persons of one party's list who can still follow, the next one first.

    Parameters
    ----------
    day_nomination : date or None
        The day the party chose the candidates of the list, ``None`` if it is not on
        record. A law may need it to say who can follow.
    day_election : date
        The day of the election.
    reserves : tuple of Reserve
        The persons, in the order of the list. Empty when the list is used up.
    """

    day_nomination: date | None
    day_election: date
    reserves: tuple[Reserve, ...]


@dataclass(frozen=True)
class Succession:
    """Who took a vacant seat, and who was passed over.

    Parameters
    ----------
    mandate : str
        The id of the mandate.
    holder : str or None
        The person who follows, ``None`` if the list is used up and the seat stays empty.
    passed_over : Mapping of str to str
        Per person who stood before the successor on the list, why he or she did not follow.
    """

    mandate: str
    holder: str | None
    passed_over: Mapping[str, str]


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
    choices : tuple of Mapping of str to str
        For a named vote, per ballot, the option each mandate chose, by mandate id.
        Empty for a vote that is on record as counts only.
    present : tuple of int
        Per ballot, the members counted as present. Empty where nobody counted them,
        which is the usual case.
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
    choices: tuple[Mapping[str, str], ...] = ()
    present: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        if not self.ballots:
            raise InputError(f"the division on {self.subject!r} holds no ballot")
        unknown = sorted(set(self.candidates) - set(self.options))
        if not self.candidates or unknown:
            raise InputError(
                f"the candidates of a division are among its options; "
                f"candidates {list(self.candidates)}, options {list(self.options)}"
            )
        if self.choices and len(self.choices) != len(self.ballots):
            raise InputError(
                f"{len(self.choices)} ballots have choices on record, "
                f"{len(self.ballots)} have counts"
            )
        if self.present and len(self.present) != len(self.ballots):
            raise InputError(
                f"{len(self.present)} ballots have the members present on record, "
                f"{len(self.ballots)} have counts"
            )
        for number, there in enumerate(self.present, start=1):
            ballot = self.ballots[number - 1]
            if there < sum(ballot.values()):
                raise InputError(
                    f"ballot {number}: {sum(ballot.values())} votes from {there} members present"
                )
        for number, chosen in enumerate(self.choices, start=1):
            counted: dict[str, int] = {}
            for option in chosen.values():
                counted[option] = counted[option] + 1 if option in counted else 1
            given = {option: count for option, count in self.ballots[number - 1].items() if count}
            if counted != given:
                raise InputError(
                    f"ballot {number}: the choices add up to {counted}, the counts say {given}"
                )
        for number, ballot in enumerate(self.ballots, start=1):
            for option, count in ballot.items():
                if option not in self.options or count < 0:
                    raise InputError(
                        f"ballot {number}: {count} votes for {option!r}; the options are "
                        f"{list(self.options)} and a count is never negative"
                    )


@dataclass(frozen=True)
class Quorum:
    """Whether enough members were there for the chamber to decide, and how that is known.

    Parameters
    ----------
    is_met : bool
        Whether the chamber could decide.
    needed : int
        The members that have to be present.
    present : int or None
        The members counted as present, ``None`` where nobody counted them.
    known_from : str
        What the answer rests on: ``count`` for members counted, ``votes`` where the
        votes cast alone are enough, ``presumption`` where the law presumes it.
    """

    is_met: bool
    needed: int
    present: int | None
    known_from: str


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
        What the majority was taken of: ``members``, ``votes_cast`` or
        ``votes_without_abstentions``.
    number_ballot : int
        The ballot this was decided in, counted from 1.
    is_quorum_met : bool or None
        Whether the chamber was able to decide, ``None`` where the rule does not ask.
        Without a quorum nothing is reached, whatever the votes.
    """

    is_reached: bool
    chosen: str | None
    votes: int
    votes_needed: int
    base: str
    number_ballot: int
    is_quorum_met: bool | None = None
