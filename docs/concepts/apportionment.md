# Apportionment

Apportionment turns votes into whole seats. A method is a formula: votes per name and
a number of seats in, seats per name out.

## Rules that always hold

- The seats given out add up to the seats to divide.
- A method that ends in a tie returns the tied names. The step stops the run unless a
  [lot](lot.md) is on record; nothing is decided by the order of the names.
- No float is used.

## In the code

`wahlwerk.calc.compute_largest_remainder` and `compute_majority_first`, used by
`wahlwerk.rules.ApportionSeats`. Other methods of the first engine (divisor methods,
indices) are not taken over yet.

## In Germany

Both laws on record use *Hare/Niemeyer* with a majority clause: a list with more
than half of the votes and not more than half of the seats takes one seat first, and
the seats left then go by the highest fractions of all lists. No election on record
tests the clause.
