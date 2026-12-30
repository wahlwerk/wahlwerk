# Apportionment

Apportionment turns votes into whole seats. A method is a formula: votes per name and
a number of seats in, seats per name out.

## Rules that always hold

- The seats given out add up to the seats to divide.
- A method that ends in a tie returns the tied names. The step stops the run unless a
  [lot](lot.md) is on record; nothing is decided by the order of the names.
- Everything is computed in exact fractions. A float that comes in counts as the decimal it
  is written as.

## In the code

Every method is a function of `wahlwerk.calc` ([by itself](../calc.md)) with the same signature, so any of them can
be the `method` of `wahlwerk.rules.ApportionSeats`. A reform that replaces the method
changes one setting of one step.

| Method | Function | How the seats are given |
| --- | --- | --- |
| Hare/Niemeyer (Hamilton) | `compute_largest_remainder` | whole parts, then the largest remainders |
| the same with a majority clause | `compute_majority_first` | a majority of the votes takes one seat first |
| D'Hondt (Jefferson) | `compute_d_hondt` | votes over 1, 2, 3, ... |
| Sainte-Laguë (Webster) | `compute_sainte_lague` | votes over 1, 3, 5, ... |
| modified Sainte-Laguë | `compute_modified_sainte_lague` | votes over 1.4, 3, 5, ... |
| Danish | `compute_danish` | votes over 1, 4, 7, ... |
| Imperiali | `compute_imperiali` | votes over 2, 3, 4, ... |
| Adams | `compute_adams` | a first seat for everyone, then votes over 1, 2, 3, ... |
| Dean | `compute_dean` | harmonic mean of the seats held and one more |
| Huntington-Hill | `compute_huntington_hill` | geometric mean of the seats held and one more |

The last eight are divisor methods: the highest claims get the seats. The formulas are
taken over from the first engine, which cites
`Pukelsheim.ProportionalRepresentationApportionment.2017` and
`Balinski.FairRepresentationMeeting.2001`. They were tested here against dividing seat by
seat; the pages in the two books are not checked yet.

## In Germany

Both laws on record use *Hare/Niemeyer* with a majority clause: a list with more
than half of the votes and not more than half of the seats takes one seat first, and
the seats left then go by the highest fractions of all lists. No election on record
tests the clause.
