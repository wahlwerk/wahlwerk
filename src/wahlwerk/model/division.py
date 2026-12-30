"""A vote in a chamber: what was cast, whether enough were there, what it decided."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date

from wahlwerk.errors import InputError

__all__ = ["ABSTAIN", "Decision", "Division", "Quorum"]

ABSTAIN = "abstain"
"""The option of a division that stands for an abstention. A law may not count it as a
vote cast, so a record always uses this name."""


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
