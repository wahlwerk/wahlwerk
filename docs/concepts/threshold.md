# Threshold and eligibility

A threshold decides which parties take part in the division of the seats. A party
that does not pass keeps the unit seats it won, but gets no seat from the division.

## Rules that always hold

- The comparison is made in whole numbers. A party with exactly the share passes.
- The share is taken of all valid votes for parties in that section.
- If no party passes, the run stops.

## In the code

`wahlwerk.calc.compute_passing_share` and `wahlwerk.rules.ApplyThreshold`.

## In Germany

Both laws on record ask for 5 % of the valid *Zweitstimmen* in the *Land*.
