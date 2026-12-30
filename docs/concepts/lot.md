# Lot

A lot is a draw that was held because the votes left a tie. It is part of the record of
an election, like the counts.

## Rules that always hold

- Nothing is drawn here. A tie without a recorded lot stops the run, and the error names
  the fields to record.
- A lot settles only the tie it was held for: the same section, the same names, and the
  same unit or the same number of seats divided. A chamber that is raised divides its
  seats again, and a tie at another size needs a lot of its own.
- A lot names some of those who were tied as winners, never all and never none. The seat
  of a unit has one winner. In a division there are as many winners as seats left.
- A lot that no tie asks for changes nothing. This happens when a reform is run on an
  election with a lot, and the reform leaves no tie.
- The trace shows where a lot decided: `UnitResult.lot` for the seat of a unit, the fact
  `lot_entitlement` for a division.

## In the code

`wahlwerk.model.Lot`, read by `wahlwerk.io.read_bundle` from `[[lots]]` in
`election.toml` ([bundle.md](../bundle.md)) and used by `wahlwerk.rules.ElectOnePerUnit`
and `ApportionSeats`.

## In Germany

The *Los* is drawn by the *Kreiswahlleitung* for a *Wahlkreis* and by the
*Landeswahlleitung* for equal *Zahlenbruchteile*: Sec. 33 (2) and Sec. 35 (5) S. 5 LWG
LSA, Sec. 57 S. 3 and Sec. 58 (3) S. 5 LKWG M-V. No election on record needed one, so
the tests use invented counts.
