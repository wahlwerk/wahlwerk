# Counts

Counts are the votes of one section of the paper, summed from the tally to the units
of one level, per option or per party.

## Rules that always hold

- Summed per party, votes for an option without a party are left out.
- The level is reached along one named hierarchy.
- A sum without any vote is refused.

## In the code

`wahlwerk.model.Counts`, made by `wahlwerk.rules.SumVotes`.

## In Germany

The *Erststimmen* are summed per *Wahlkreis* and option, the *Zweitstimmen* in the
*Land* per party.
