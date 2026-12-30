# The calculations by themselves

`wahlwerk.calc` holds the plain functions: seats from votes, majorities, thresholds and
indices. They need no law, no tally and no chamber, and the package imports nothing else
of wahlwerk. The laws use the same functions.

```python
>>> from wahlwerk import calc
>>> calc.compute_d_hondt({"red": 47, "blue": 30, "green": 23}, 10)
({'red': 5, 'blue': 3, 'green': 2}, ())
>>> calc.compute_d_hondt([47, 30, 23], 10)
([5, 3, 2], ())

```

## What goes in

- **Votes and seats** come by name (a `dict` or any other mapping, with any key) or in
  order (a list, a tuple, an array of NumPy, a column of pandas, an iterator).
- **A number** may be an `int`, a `float`, a `Fraction`, a `Decimal` or a number of NumPy,
  also mixed. A percentage works as well as a count.
- **Everything is made exact at the door.** A float counts as the decimal it is written
  as, so `0.05` is 5/100 and a party with exactly 5 % passes. One third has no such decimal;
  write `Fraction(1, 3)`.
- A number that is negative, infinite or missing is refused with a `ValueError` that names
  the value.

```python
>>> import numpy as np
>>> from fractions import Fraction
>>> calc.compute_passing_share(np.array([95.0, 5.0]), 0.05)
(0, 1)
>>> calc.compute_majority_needed(97, Fraction(2, 3))
65

```

## What comes out

- The result has the form of the votes: names give a `dict`, a list or array gives a list
  in the same order. `np.array(seats)` makes an array of it.
- Seats are `int`. An index is an exact `Fraction`, and `float(index)` makes a float of it.
  Only Gallagher, which is a root, and the entropies, which are logarithms, come as floats.
- A function that divides seats returns the seats and whoever is in a tie. Those have only
  the seats that are certain, and nothing is drawn.

```python
>>> calc.compute_sainte_lague([50, 50], 1)
([0, 0], (0, 1))
>>> float(calc.compute_effective_number([50, 25, 25]))
2.6666666666666665

```

## Changing a method

A method is a function of votes and seats. What a rule adds to it is an option or a function
around it, and `functools.partial` makes one method of both. A law can use the result as
the `method` of its step.

```python
>>> from functools import partial
>>> votes = {"red": 57, "blue": 33, "green": 10}
>>> droop = partial(calc.compute_largest_remainder, quota=calc.compute_droop_quota)
>>> droop(votes, 5)
({'red': 3, 'blue': 2, 'green': 0}, ())
>>> calc.compute_with_minimum(votes, 5, method=calc.compute_d_hondt)
({'red': 3, 'blue': 1, 'green': 1}, ())

```

## What there is

| Module | Functions |
| --- | --- |
| `calc.apportionment.divisors` | `compute_d_hondt`, `compute_sainte_lague`, `compute_modified_sainte_lague`, `compute_danish`, `compute_imperiali`, `compute_adams`, `compute_dean`, `compute_huntington_hill`, `compute_macau`, `compute_by_divisors` for divisors of your own |
| `calc.apportionment.quotas` | `compute_largest_remainder`, `compute_majority_first`, `compute_whole_seats`, `compute_size_for_seats`; the quotas `compute_hare_quota`, `compute_droop_quota`, `compute_hagenbach_bischoff_quota`, `compute_imperiali_quota`, `compute_modified_imperiali_quota` |
| `calc.apportionment.quota_method` | `compute_quota_method` |
| `calc.apportionment.clauses` | `compute_with_minimum`, `compute_with_bonus` |
| `calc.apportionment.claims` | `compute_contested_garment` |
| `calc.apportionment.checks` | `compute_outside_quota`, `compute_losers`, `compute_losers_despite_votes` |
| `calc.majorities` | `compute_leaders`, `compute_majority_needed`, `compute_minimal_majorities`, `compute_share_needed`, `compute_votes_from_outside` |
| `calc.thresholds` | `compute_passing_share` |
| `calc.indices.disproportionality` | `compute_loosemore_hanby`, `compute_gallagher`, `compute_rae`, `compute_largest_deviation`, `compute_sainte_lague_index`, `compute_d_hondt_index`, `compute_rose`, `compute_cox_shugart`, `compute_regression_index` |
| `calc.indices.party_systems` | `compute_effective_number`, `compute_golosov`, `compute_concentration`, `compute_competitiveness`, `compute_volatility`, `compute_nationalization`, `compute_nationalization_golosov`, `compute_system_nationalization` |
| `calc.indices.diversity` | `compute_entropy`, `compute_renyi`, `compute_effective_number_of_order`, `compute_fractionalization`, `compute_largest_share` |
| `calc.indices.weights` | `compute_ideal_seats`, `compute_advantages`, `compute_votes_per_seat` |
| `calc.indices.power` | `compute_shapley_shubik`, `compute_banzhaf`, `compute_banzhaf_chance` |
| `calc.numbers` | `compute_shares`, `get_exact` |

All of them are also there as `calc.<function>`. The methods are explained in
[apportionment](concepts/apportionment.md), [threshold](concepts/threshold.md) and
[index](concepts/index.md).
