# Decision

A decision is what a ballot decided under the majority the law asks for: whether a
candidate won, with how many votes, how many were needed and what they were taken of.

## Rules that always hold

- A majority is more than the share of its base. Exactly half is not a majority.
- The base is named by the law: the members of the chamber, or the votes cast.
- The members are counted from the chamber, and the chamber comes from the trace of the
  election that formed it. So a decision leads back to the tally.
- A ballot on record that the rule does not cover stops the run.

## In the code

`wahlwerk.model.Decision`, made by `wahlwerk.rules.DecideByMajority` inside
`RepeatBallots`. The formula is `wahlwerk.calc.compute_majority_needed`.

## In Germany

The majority of the members is often called the *absolute Mehrheit* or, for the
Bundestag, the *Kanzlermehrheit*. "Mitglieder des Landtages" is read as the seats of
the chamber.
