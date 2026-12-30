# Caucus

A caucus is a group of mandates that act together in a chamber. Who forms one is the
members' own declaration, under the rules of procedure of the chamber; it does not
follow from the election.

## Rules that always hold

- A mandate is in at most one caucus. A mandate in none is a member without a caucus.
- A caucus is never empty and holds only mandates of its chamber.
- Caucuses by party are the usual case and a shortcut, not a rule: the engine offers
  them, and a record of the real caucuses replaces them.

## In the code

`wahlwerk.model.Caucus`, `Chamber.with_caucuses_by_party`, `get_caucus_of` and
`get_seats_by_caucus`. A named ballot is added up per caucus by
`wahlwerk.rules.CountBallotByCaucus`. The tests are in
`tests/test_caucus_and_named_votes.py`.

## In Germany

A caucus is a *Fraktion*; a smaller group may be a *Gruppe*, a member in none is
*fraktionslos*. The size a Fraktion needs is set by the *Geschäftsordnung* of each
chamber, which is not read yet.
