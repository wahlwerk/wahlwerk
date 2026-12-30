# Entitlement, overhang and levelling

The entitlement of a party is the seats its votes are worth. Its unit seats are taken
off; what is left it fills from its [list](list.md). If it won more unit seats than it is entitled
to, the excess is its overhang, and a law may raise the chamber to level it.

## Rules that always hold

- A unit seat is never taken away, unless the law seats the winner of a unit only where the
  seats of the party cover it ([list](list.md)). Such a law knows no overhang.
- The unit seats of independent winners and of parties below the threshold stand
  outside the division and are taken off the chamber size first. Where a party below
  the threshold does not keep the units it won, only those of independent winners do
  (`keeps_party_seats=False`).
- The chamber has its size plus the overhang that is left.
- A law can divide the seats twice. The first division, unit by unit, says what each party
  is sure of: the seats of its lists there, or its unit seats where these are more. The chamber
  is then raised until the second division, by the votes of the whole area, gives every party
  that much. A law can make the claim smaller (the mean of the two numbers, rounded up) and
  leave a number of unit seats out of the count, which then stay as overhang.

## In the code

`wahlwerk.rules.SetSeatsToApportion`, `DeductUnitSeats`, `RaiseChamberSize`, for the claim
of a first division `SetLeastSeatsPerList` and `RaiseUntilLeastSeats`, and three loops,
one for each way a law raises the chamber:

| Loop | How the new size is found |
| --- | --- |
| `RaiseByOverhang` | By a number of seats per seat of overhang, again and again while overhang is left. |
| `RaiseUntilBalanced` | Seat by seat, until no overhang is left or a limit is reached. |
| `RaiseInProportion` | Once, by a formula: the size at which the seats of a party are what its votes are worth. |

## In Germany

Overhang is the *Mehrsitze* of Sachsen-Anhalt and the *Überhangmandate* of Berlin and
Mecklenburg-Vorpommern; the seats that level it are *Ausgleichsmandate*.
