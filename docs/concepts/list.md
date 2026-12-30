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
- Who stood with a list per unit is a record, because the counts do not show it. A law that
  needs it stops when the record is missing.

## In the code

`wahlwerk.model.ListsPerUnit`, read by `wahlwerk.io.read_bundle` from `[[lists]]` in
`election.toml` ([bundle.md](../bundle.md)). The steps are `wahlwerk.rules.ApportionToLists`
and `wahlwerk.rules.DeductUnitSeatsPerList`. A law that uses them names the fact `LISTS` among
its inputs, and `get_election_inputs(bundle, law.inputs)` hands it over.

## In Germany

In Berlin a party chooses between one *Landesliste* and *Bezirkslisten*. In 2026 the CDU, the
SPD and Die Linke chose *Bezirkslisten*. Mecklenburg-Vorpommern and Sachsen-Anhalt know the
*Landesliste* only.
