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
| the same with another quota | `compute_largest_remainder(..., quota=...)` | see below |
| Hare/Niemeyer with a majority clause | `compute_majority_first` | a majority of the votes takes one seat first |
| D'Hondt (Jefferson) | `compute_d_hondt` | votes over 1, 2, 3, ... |
| Sainte-Laguë (Webster) | `compute_sainte_lague` | votes over 1, 3, 5, ... |
| modified Sainte-Laguë | `compute_modified_sainte_lague` | votes over 1.4, 3, 5, ... |
| Danish | `compute_danish` | votes over 1, 4, 7, ... |
| Imperiali | `compute_imperiali` | votes over 2, 3, 4, ... |
| Adams | `compute_adams` | a first seat for everyone, then votes over 1, 2, 3, ... |
| Dean | `compute_dean` | harmonic mean of the seats held and one more |
| Huntington-Hill | `compute_huntington_hill` | geometric mean of the seats held and one more |
| Macau | `compute_macau` | votes over 1, 2, 4, 8, ... |
| divisors of your own | `compute_by_divisors` | votes over what you hand in |
| quota method (Balinski and Young) | `compute_quota_method` | as D'Hondt, but nobody above the ideal share, rounded up |

From D'Hondt to the divisors of your own they are divisor methods: the highest claims get the seats. The formulas are
taken over from the first engine, which cites
`Pukelsheim.ProportionalRepresentationApportionment.2017` and
`Balinski.FairRepresentationMeeting.2001`. They were tested here against dividing seat by
seat; the pages in the two books are not checked yet. Five of them (D'Hondt, Sainte-Laguë,
Huntington-Hill, Dean and Adams) and Hare/Niemeyer give the seats that
`Balinski.QuotaMethodApportionment.1975` prints for its example (pp. 702 to 708).

Macau divides by 1, 2, 4, 8 and the further powers of 2 (Art. 17 of the *Lei Eleitoral para
a Assembleia Legislativa*, Lei n.º 3/2001, in the
[collection of the Assembly](https://www.al.gov.mo/file/colect/col_lei-09/p2a.pdf), p. 14, read
2026-12-30). That text is from 2009; later amendments were not read. The law also settles a
tie: the seat goes to the list that has none yet, then to the one with more votes, and only
then by lot. `compute_macau` is the formula alone and returns the tied names.

## Quotas

A quota is what one seat costs in votes. With *V* votes and *s* seats:

| Quota | Function | Votes for a seat |
| --- | --- | --- |
| Hare | `compute_hare_quota` | V / s |
| Hagenbach-Bischoff | `compute_hagenbach_bischoff_quota` | V / (s + 1) |
| Droop | `compute_droop_quota` | the next whole number above V / (s + 1) |
| Imperiali | `compute_imperiali_quota` | V / (s + 2) |
| modified Imperiali | `compute_modified_imperiali_quota` | V / (s + 3) |

- A smaller quota gives more seats for whole quotas and leaves fewer to the remainders.
- The quotas of Imperiali can give more seats than there are. That raises an error, because
  only a law can say what happens then.
- The Droop quota counts votes. For percentages it is too coarse.
- *Quotas and remainders* is the Hare quota among those who have at least half a quota:
  `compute_passing_share(votes, Fraction(1, 2 * seats))`, then `compute_largest_remainder`.

## The quota method

It gives seat after seat to the highest claim of D'Hondt, but only to names whose next seat
stays within their ideal share of the chamber so far, rounded up. Where two claims are equal, every
order is followed to the end. Names that have the same seats in all of them are certain, and
the others are tied.

The rule was compared with `Balinski.QuotaMethodApportionment.1975`, p. 714, on 2026-12-30. The
paper also proves that no other method keeps the ideal share, never takes a seat away when
the chamber grows, and is consistent in their sense.

## Clauses and claims

- `compute_with_minimum` gives every name a least number of seats and divides the rest again.
- `compute_with_bonus` gives the largest name a least number of seats, and the others divide
  what is left.
- `compute_contested_garment` divides an amount among claims that add up to more. It is no
  method for votes, and its parts are fractions.

## What a division keeps

- `compute_outside_quota` names who is not at the ideal share, rounded down or up.
- `compute_losers` names who has fewer seats after than before. With the same votes and a
  larger chamber that is the Alabama paradox.
- `compute_losers_despite_votes` names who has fewer seats and no fewer votes.

## Sources that are missing

The clauses, the checks and the quotas are written from their definitions and tested by
counting. The contested garment rule was compared with `Aumann.GameTheoreticAnalysis.1985`
(pp. 196 to 200) on 2026-12-30, and its table of the Talmud is a test. For the quota of
Imperiali the bibliography has `Gallagher.PoliticsElectoralSystems.2005`, which was not read.

## In Germany

All laws on record use *Hare/Niemeyer*. Those of Sachsen-Anhalt and
Mecklenburg-Vorpommern add a majority clause, the one of Berlin does not: a list with more
than half of the votes and not more than half of the seats takes one seat first, and
the seats left then go by the highest fractions of all lists. No election on record
tests the clause.
