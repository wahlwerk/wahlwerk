"""What changes a chamber between two elections, and who can follow a member."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

from wahlwerk.errors import InputError

__all__ = [
    "ByElection",
    "CaucusChange",
    "Departure",
    "NextChamberMeets",
    "Reserve",
    "ReserveList",
    "Succession",
]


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
