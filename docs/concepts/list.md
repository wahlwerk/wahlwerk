# List

A list is the order of names from which a party fills the seats its votes are worth. A party
stands with one list for the whole, or, where the law allows it, with a list per unit: one in
each region or district.

## Rules that always hold

- The votes of all lists of a party are added up first. Whether it has one list or many does
  not change how many seats it is worth in the first division.
- Seats won in a unit count against the list of the place they lie in. With a list per unit a
  party can therefore win more seats than one list is owed and still fill seats from another.
  It then has [overhang](entitlement.md) where a single list would have none.
- A law can give every unit seats of its own and divide them there, by the votes of that unit
  alone. A party then has a list in every unit, and no vote counts in another unit.
- The seats of the units need not stand in the law. A law can divide the seats of the chamber
  among the units by a count the vote brings with it, such as the people who live there.
- A law can seat the winners of a party in the units of one list only as far as that list
  is owed seats, the winner with the largest share of the votes of the unit first. The
  others get no seat, their units send nobody, and the party holds no overhang.
- When a chamber is raised, a party can gain seats, and the law says which of its lists get
  them. Three ways are on record. They can differ by a seat in one place.
- Who stood with a list per unit is a record, because the counts do not show it. A law that
  needs it stops when the record is missing.

## In the code

`wahlwerk.model.ListsPerUnit`, read by `wahlwerk.io.read_bundle` from `[[lists]]` in
`election.toml` ([bundle.md](../bundle.md)). The steps are `wahlwerk.rules.ApportionToLists`
and `wahlwerk.rules.DeductUnitSeatsPerList`, or `wahlwerk.rules.CoverUnitSeatsPerList` where
the list has to cover the winners. Seats of their own the units get from
`wahlwerk.rules.SetChamberSizePerUnit` or, by a count, from
`wahlwerk.rules.ApportionSeatsToUnits`, and `wahlwerk.rules.ApportionSeatsPerUnit` divides them. A law that uses them names the fact `LISTS` among
its inputs, and `get_election_inputs(bundle, law.inputs)` hands it over.

In a raised chamber one of three steps divides the seats among the lists:

| Step | What a list keeps | How the rest is divided |
| --- | --- | --- |
| `ApportionToLists(keeps_held=True)` | all it holds | by the votes of the lists that would not lose a seat |
| `RaiseListsFromUnitSeats` | its unit seats | by the votes of all lists, with the unit seats as the least quota |
| `RaiseListsByVotesLeft` | all it holds | only the gained seats, by the votes left after the unit seats |

## In Germany

In Berlin a party chooses between one *Landesliste* and *Bezirkslisten*. In 2026 the CDU, the
SPD and Die Linke chose *Bezirkslisten*. In a
raised chamber the law of 1990 used the second way of the table, that of 1995 to 2001 the third,
and that since 2006 the first. Mecklenburg-Vorpommern and Sachsen-Anhalt know the
*Landesliste* only.
