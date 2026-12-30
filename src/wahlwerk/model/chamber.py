"""A chamber: its mandates, and the caucuses they form."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace

from wahlwerk.errors import InputError

__all__ = ["Caucus", "Chamber", "Mandate"]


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
