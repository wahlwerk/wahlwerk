"""The general steps of a vote in a chamber: from the votes to a decision.

They stand in one phase:

``ballot``
    Counting the votes of a ballot and deciding by the majority the law asks for,
    ballot after ballot.

:func:`compute_decision` runs them on votes given by hand, without a law or a record.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from typing import ClassVar, cast

from wahlwerk import calc
from wahlwerk.engine import Loop, Rounds, Skipped, Step, run_protocol
from wahlwerk.errors import StepError
from wahlwerk.facts import Fact
from wahlwerk.model import ABSTAIN, Chamber, Decision, Division, Quorum
from wahlwerk.rules.shared import CHAMBER

__all__ = [
    "BASES",
    "CheckQuorum",
    "CountBallot",
    "CountBallotByCaucus",
    "DECISION",
    "DECISION_END_OF_TERM",
    "DIVISION",
    "DIVISION_END_OF_TERM",
    "DecideByMajority",
    "DecideEndOfTerm",
    "NUMBER_BALLOT",
    "QUORUM",
    "RepeatBallots",
    "VOTES_BALLOT",
    "VOTES_BY_CAUCUS",
    "compute_decision",
]

DIVISION = Fact("division", Division, "The recorded votes of the chamber on one question.")
NUMBER_BALLOT = Fact("number_ballot", int, "The ballot that is being counted, from 1.")
VOTES_BALLOT = Fact("votes_ballot", dict, "The votes per option in the ballot counted.")
VOTES_BY_CAUCUS = Fact(
    "votes_by_caucus", dict, "Per caucus, the votes per option in the ballot counted."
)
QUORUM = Fact("quorum", Quorum, "Whether enough members were there to decide.")
DECISION = Fact("decision", Decision, "What the last ballot decided.")
DIVISION_END_OF_TERM = Fact(
    "division_end_of_term",
    tuple,
    "The recorded vote on ending the term early, as a tuple of one division; empty if none "
    "was held.",
)
DECISION_END_OF_TERM = Fact(
    "decision_end_of_term", Decision, "Whether the chamber ended its term early."
)


BASES = ("members", "votes_cast", "votes_without_abstentions")
"""What a majority can be taken of."""


def _count_ballot(name: str, division: Division, number: int, chamber: Chamber) -> dict[str, int]:
    """The votes of ballot ``number``, refused if the chamber cannot have cast them."""
    votes = dict(division.ballots[number - 1])
    if division.choices:
        seats = {mandate.id for mandate in chamber.mandates} - chamber.vacant
        strangers = sorted(set(division.choices[number - 1]) - seats)
        if strangers:
            raise StepError(
                f"{name}: ballot {number} records the choice of {strangers[:3]}, "
                "which are not mandates of the chamber or are vacant"
            )
    if sum(votes.values()) > chamber.number_seated:
        raise StepError(
            f"{name}: ballot {number} records {sum(votes.values())} votes, "
            f"the chamber has {chamber.number_seated} members"
        )
    return votes


def _compute_base(name: str, of: str, division: Division, votes: dict[str, int], size: int) -> int:
    """The number a majority is taken of, one of :data:`BASES`."""
    if of == "members":
        return size
    if of == "votes_cast":
        return sum(votes.values())
    # an abstention under another name would be counted as a vote cast
    if ABSTAIN not in division.options:
        raise StepError(
            f"{name}: abstentions are not votes cast, and the record does not say how many "
            f"there were; its options {list(division.options)} must list {ABSTAIN!r}"
        )
    return sum(count for option, count in votes.items() if option != ABSTAIN)


def _decide(
    division: Division,
    votes: dict[str, int],
    needed: int,
    *,
    base: str,
    number: int,
    is_quorum_met: bool | None = None,
) -> Decision:
    """The decision of a ballot: the leading candidate wins with at least ``needed`` votes.

    Without a quorum nobody wins.
    """
    # only a candidate can win; votes against and abstentions are counted, not chosen
    standing = {name: votes[name] if name in votes else 0 for name in division.candidates}
    leading = calc.compute_leaders(standing)
    most = standing[leading[0]]
    is_reached = most >= needed and len(leading) == 1 and is_quorum_met is not False
    return Decision(
        is_reached=is_reached,
        chosen=leading[0] if is_reached else None,
        votes=most,
        votes_needed=needed,
        base=base,
        number_ballot=number,
        is_quorum_met=is_quorum_met,
    )


@dataclass(frozen=True, kw_only=True)
class CountBallot(Step):
    """Take the votes of the ballot in turn from the record of the division.

    Parameters
    ----------
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If more votes are on record than the chamber has members, or a named vote
        holds the choice of a mandate the chamber does not have.
    """

    phases: ClassVar[frozenset[str] | None] = frozenset({"ballot"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (DIVISION, NUMBER_BALLOT, CHAMBER)

    def get_writes(self) -> tuple[Fact, ...]:
        return (VOTES_BALLOT,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        division = cast(Division, facts["division"])
        number = cast(int, facts["number_ballot"])
        chamber = cast(Chamber, facts["chamber"])
        return {"votes_ballot": _count_ballot(self.name, division, number, chamber)}


@dataclass(frozen=True, kw_only=True)
class CountBallotByCaucus(Step):
    """Add up a named ballot per caucus: how the members of each caucus voted.

    A vote on record as counts only cannot be split this way; the step then records
    that it was skipped. Mandates in no caucus are counted under ``none``.

    Parameters
    ----------
    provision : str or None
        The provision of the law this step follows.
    """

    phases: ClassVar[frozenset[str] | None] = frozenset({"ballot"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (DIVISION, NUMBER_BALLOT, CHAMBER)

    def get_writes(self) -> tuple[Fact, ...]:
        return (VOTES_BY_CAUCUS,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object] | Skipped:
        division = cast(Division, facts["division"])
        chamber = cast(Chamber, facts["chamber"])
        if not division.choices:
            return Skipped("the vote is on record as counts only")
        split: dict[str, dict[str, int]] = {}
        for mandate, option in division.choices[cast(int, facts["number_ballot"]) - 1].items():
            votes = split.setdefault(chamber.get_caucus_of(mandate) or "none", {})
            votes[option] = votes[option] + 1 if option in votes else 1
        return {"votes_by_caucus": split}


@dataclass(frozen=True, kw_only=True)
class CheckQuorum(Step):
    """Check that more than ``share`` of the members were there for the ballot.

    Members counted as present settle it. Where nobody counted them, the votes cast
    can prove that enough were there. If they do not, a law that presumes a quorum
    until its lack is established lets the ballot stand.

    Parameters
    ----------
    share : Fraction
        The share of the members that has to be exceeded, e.g. ``Fraction(1, 2)``.
    is_presumed : bool
        Whether the law presumes a quorum until its lack is established.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If more members are recorded as present than the chamber has, or if nothing on
        record shows a quorum and the law does not presume one.
    """

    share: Fraction
    is_presumed: bool
    phases: ClassVar[frozenset[str] | None] = frozenset({"ballot"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (DIVISION, NUMBER_BALLOT, VOTES_BALLOT, CHAMBER)

    def get_writes(self) -> tuple[Fact, ...]:
        return (QUORUM,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        division = cast(Division, facts["division"])
        number = cast(int, facts["number_ballot"])
        chamber = cast(Chamber, facts["chamber"])
        votes = sum(cast(dict[str, int], facts["votes_ballot"]).values())
        needed = calc.compute_majority_needed(chamber.size, self.share)
        if division.present:
            present = division.present[number - 1]
            if present > chamber.number_seated:
                raise StepError(
                    f"{self.name}: ballot {number} records {present} members present, "
                    f"the chamber has {chamber.number_seated}"
                )
            return {"quorum": Quorum(present >= needed, needed, present, "count")}
        if votes >= needed:
            return {"quorum": Quorum(True, needed, None, "votes")}
        if not self.is_presumed:
            raise StepError(
                f"{self.name}: ballot {number} has {votes} votes, {needed} members have to be "
                "present, and the record does not say how many were"
            )
        return {"quorum": Quorum(True, needed, None, "presumption")}


@dataclass(frozen=True, kw_only=True)
class DecideByMajority(Step):
    """Decide the ballot: the leading candidate wins with more than ``share`` of the base.

    With ``is_share_enough`` exactly the share is enough, as for two thirds.

    Parameters
    ----------
    of : str
        What the majority is taken of: ``members`` for the seats of the chamber, vacant
        ones included,
        ``votes_cast`` for everything cast in the ballot, abstentions included,
        ``votes_without_abstentions`` where the law counts an abstention as no vote.
    share : Fraction
        The share that has to be exceeded, e.g. ``Fraction(1, 2)``.
    is_share_enough : bool
        Whether exactly the share is enough: yes for a majority of two thirds, no for
        a majority of one half.
    needs_quorum : bool
        Whether nothing is decided without a quorum. :class:`CheckQuorum` then stands
        before this step.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If abstentions are to be left out and the record does not list them.
    """

    of: str
    share: Fraction
    is_share_enough: bool = False
    needs_quorum: bool = False
    phases: ClassVar[frozenset[str] | None] = frozenset({"ballot"})

    def __post_init__(self) -> None:
        if self.of not in BASES:
            raise StepError(f"a majority is taken of one of {list(BASES)}, not of {self.of!r}")

    def get_reads(self) -> tuple[Fact, ...]:
        reads = (DIVISION, NUMBER_BALLOT, VOTES_BALLOT, CHAMBER)
        return (*reads, QUORUM) if self.needs_quorum else reads

    def get_writes(self) -> tuple[Fact, ...]:
        return (DECISION,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object]:
        division = cast(Division, facts["division"])
        votes = cast(dict[str, int], facts["votes_ballot"])
        size = cast(Chamber, facts["chamber"]).size
        base = _compute_base(self.name, self.of, division, votes, size)
        if self.is_share_enough:
            needed = calc.compute_share_needed(base, self.share)
        else:
            needed = calc.compute_majority_needed(base, self.share)
        decision = _decide(
            division,
            votes,
            needed,
            base=self.of,
            number=cast(int, facts["number_ballot"]),
            is_quorum_met=cast(Quorum, facts["quorum"]).is_met if self.needs_quorum else None,
        )
        return {"decision": decision}


@dataclass(frozen=True, kw_only=True)
class DecideEndOfTerm(Step):
    """After ballots without a result, let the chamber decide on ending its term early.

    The vote is a question of its own, with its own record. If the term is ended, no
    further ballot is held; if it is not, the next ballot follows.

    Parameters
    ----------
    after : int
        How many ballots without a result come before this vote.
    share : Fraction
        The share of the members that has to be exceeded, e.g. ``Fraction(1, 2)``.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If the record does not follow this order: a further ballot without this vote or
        after the term was ended, or this vote before it is due. Also if the record is
        not one ballot of the same body on one proposal.
    """

    after: int
    share: Fraction
    phases: ClassVar[frozenset[str] | None] = frozenset({"ballot"})

    def get_reads(self) -> tuple[Fact, ...]:
        return (DIVISION, DECISION, DIVISION_END_OF_TERM, CHAMBER)

    def get_writes(self) -> tuple[Fact, ...]:
        return (DECISION_END_OF_TERM,)

    def apply(self, facts: Mapping[str, object]) -> Mapping[str, object] | Skipped:
        election = cast(Division, facts["division"])
        last = cast(Decision, facts["decision"])
        held = cast(tuple[Division, ...], facts["division_end_of_term"])
        on_record = len(election.ballots)
        is_due = on_record >= self.after and not last.is_reached
        if not held:
            if on_record > self.after:
                raise StepError(
                    f"{self.name}: ballot {self.after + 1} is on record without the vote on "
                    "ending the term that comes before it"
                )
            if last.is_reached:
                return Skipped(f"ballot {last.number_ballot} decided")
            return Skipped("no vote on ending the term is on record")
        if not is_due:
            raise StepError(
                f"{self.name}: a vote on ending the term is on record, but it is held only "
                f"after {self.after} ballots without a result"
            )
        question = held[0]
        if len(held) > 1 or len(question.ballots) != 1 or len(question.candidates) != 1:
            raise StepError(
                f"{self.name}: the vote on ending the term is one ballot on one proposal"
            )
        if question.body != election.body:
            raise StepError(
                f"{self.name}: the vote on ending the term is of {question.body!r}, "
                f"the ballots are of {election.body!r}"
            )
        chamber = cast(Chamber, facts["chamber"])
        votes = _count_ballot(self.name, question, 1, chamber)
        needed = calc.compute_majority_needed(chamber.size, self.share)
        decision = _decide(question, votes, needed, base="members", number=1)
        if decision.is_reached and on_record > self.after:
            raise StepError(
                f"{self.name}: the term was ended with {decision.votes} votes, but ballot "
                f"{self.after + 1} is on record"
            )
        return {"decision_end_of_term": decision}


@dataclass(frozen=True, kw_only=True)
class RepeatBallots(Loop):
    """Run the block for each ballot on record, until one decides.

    Parameters
    ----------
    block : tuple of Step
        The steps of one ballot: count it, decide it.
    number_ballots : int or None
        How many ballots this rule covers. ``None`` where the law sets no number: the rule
        then covers every further ballot on record.
    number_first : int
        The first ballot this rule covers. A law that decides later ballots by another
        majority has a rule of its own for them.
    is_last_rule : bool
        Whether no other rule of the law covers further ballots.
    provision : str or None
        The provision of the law this step follows.

    Raises
    ------
    StepError
        If a ballot is on record that no rule covers, or ballots are on record after
        one has decided.
    """

    number_ballots: int | None
    number_first: int = 1
    is_last_rule: bool = True
    phases: ClassVar[frozenset[str] | None] = frozenset({"ballot"})

    def get_own_reads(self) -> tuple[Fact, ...]:
        return (DIVISION,)

    def get_own_writes(self) -> tuple[Fact, ...]:
        return (NUMBER_BALLOT,)

    def repeat(self, start: Mapping[str, object], rounds: Rounds) -> None:
        on_record = len(cast(Division, start["division"]).ballots)
        # without a number of its own the rule runs to the last ballot on record
        if self.number_ballots is None:
            last = on_record
        else:
            last = self.number_first + self.number_ballots - 1
        for number in range(self.number_first, min(on_record, last) + 1):
            state = rounds.run({"number_ballot": number})
            rounds.keep()
            if cast(Decision, state["decision"]).is_reached and number < on_record:
                raise StepError(
                    f"{self.name}: ballot {number} decided, but {on_record} ballots are on record"
                )
        if self.is_last_rule and on_record > last:
            raise StepError(
                f"{self.name}: ballot {last + 1} is on record, and this rule covers "
                f"{self.number_ballots} ballots, up to ballot {last}"
            )


def compute_decision(
    chamber: Chamber,
    votes: Mapping[str, int],
    *,
    of: str,
    share: Fraction = Fraction(1, 2),
    is_share_enough: bool = False,
    candidates: tuple[str, ...] = ("yes",),
) -> Decision:
    """Decide one ballot on votes given by hand.

    It runs :class:`CountBallot` and :class:`DecideByMajority`, the steps a law uses, and
    returns what they decide. For a vote on record, with several ballots, a quorum and a
    trace, run the law.

    Parameters
    ----------
    chamber : Chamber
        The chamber that votes.
    votes : Mapping of str to int
        The votes per option.
    of, share, is_share_enough
        The majority that is asked for, as in :class:`DecideByMajority`.
    candidates : tuple of str
        The options that can win: ``yes`` for a motion, the persons in an election.

    Returns
    -------
    Decision
        Whether it is reached, and with how many votes of how many needed.

    Raises
    ------
    InputError
        If a candidate is not among the options.
    StepError
        If there are more votes than members, or abstentions are to be left out and
        ``votes`` does not say how many there were.

    Examples
    --------
    >>> from wahlwerk.model import Mandate
    >>> council = Chamber(tuple(Mandate(f"seat-{n}", "a", None) for n in range(10)))
    >>> votes = {"yes": 5, "no": 3, "abstain": 2}
    >>> compute_decision(council, votes, of="votes_without_abstentions").is_reached
    True
    >>> compute_decision(council, votes, of="members").votes_needed
    6
    """
    # the record needs a body and a day; no step here reads them
    division = Division(
        body="given-by-hand",
        day=date.min,
        matter="motion",
        subject="given by hand",
        options=tuple(votes),
        candidates=candidates,
        ballots=(dict(votes),),
        is_secret=False,
    )
    majority = DecideByMajority(of=of, share=share, is_share_enough=is_share_enough)
    ballot = RepeatBallots(block=(CountBallot(), majority), number_ballots=1)
    trace = run_protocol([ballot], {CHAMBER: chamber, DIVISION: division})
    return cast(Decision, trace.get_fact("decision"))
