# Decision

A decision is what a ballot decided under the majority the law asks for: whether a
candidate won, with how many votes, how many were needed and what they were taken of.

## Rules that always hold

- A majority of one half is more than half of its base. Exactly half is not a majority.
- A majority of two thirds is reached with exactly two thirds. The law sets which of the
  two holds (`is_share_enough`).
- Where the law asks for a [quorum](quorum.md), nothing is reached without one.
- The base is named by the law: the members of the chamber, the votes cast, or the votes
  cast without the abstentions. A majority of the members counts an abstention like a
  no; a majority of the votes cast without abstentions does not count it at all.
- Where abstentions are left out, the record has to list them, or the run stops.
- The members are counted from the chamber, and the chamber comes from the trace of the
  election that formed it. So a decision leads back to the tally.
- A ballot on record that the rule does not cover stops the run. A rule covers a set
  number of ballots, or every further one where the law sets no number.

## A decision between two ballots

A law can put another question between two ballots: after ballots without a result the
chamber decides whether to end its term early, and only if it does not, the next ballot
follows. That question is a division of its own with its own decision, and the record
has to follow the order: a further ballot without the question before it, or after the
term was ended, stops the run.

## Who could decide together

`wahlwerk.calc.compute_minimal_majorities(seats, needed)` lists every group of parties that
reaches a majority and loses it if any one of them leaves. It takes seats and a number, so it
serves a government, an amendment that needs two thirds, or any other question alike. It says
what is possible by numbers, not what parties agree to.

## In the code

For one ballot on votes given by hand, `wahlwerk.rules.compute_decision(chamber, votes,
of="members")` is enough. It runs the same steps as a law.

`wahlwerk.model.Decision`, made by `wahlwerk.rules.DecideByMajority` inside
`RepeatBallots`, and by `DecideEndOfTerm` between ballots. The formulas are
`wahlwerk.calc.compute_majority_needed` and `compute_share_needed`.

## In Germany

The majority of the members is often called the *absolute Mehrheit* or, for the
Bundestag, the *Kanzlermehrheit*. "Mitglieder des Landtages" is read as the seats of
the chamber. In Sachsen-Anhalt an abstention is not one of the *abgegebene Stimmen*
(Art. 51 (1) S. 2 Verf. LSA, read 2026-12-30).
