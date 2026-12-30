# Threshold and eligibility

A threshold decides which parties take part in the division of the seats. A party
that does not pass keeps the unit seats it won, but gets no seat from the division.

## Rules that always hold

- The comparison is made in whole numbers. A party with exactly the share passes.
- The share is taken of the valid votes for parties in that section, or, where the law says
  so, of all votes cast in it, the invalid ones included.
- A law can let a number of unit seats do in place of the share.
- A law can ask no share of some parties, such as those of a national minority. They take
  part with the votes they have (`exempt`).
- A law can ask for the share in one part of the area only. A party that reaches it in any part
  takes part with its votes everywhere.
- A law that divides the seats of every unit by itself can ask for the share in each unit by
  itself. A party then takes part only in the units where it passes, and a unit seat that
  does in place of the share must be won in that unit.
- If no party passes, the run stops.
- Without a threshold every party with a vote takes part. A law that is tried without its
  threshold runs in this way ([fit](fit.md)).

## In the code

`wahlwerk.calc.compute_passing_share`, `wahlwerk.rules.ApplyThreshold` and, for a share in one part
of the area, `wahlwerk.rules.ApplyThresholdPerPart`, and for a share in every unit by itself
`wahlwerk.rules.ApplyThresholdPerUnit`. A law without a threshold has
`wahlwerk.rules.AdmitEveryParty`.

## In Germany

All laws on record but one ask for 5 % of the *Zweitstimmen* in the *Land*. The exception is
Berlin in 1990, where 5 % in the western or in the eastern *Bezirke* were enough. Two parties
below 5 % in the whole city came in that way.
 In Berlin these were the
ones cast until 2025 and are the valid ones since, and one seat won in a *Wahlkreis* does in
their place. In 2026 no party stood between the two ways of counting.
