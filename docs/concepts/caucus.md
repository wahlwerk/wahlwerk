# Caucus

A caucus is a group of mandates that act together in a chamber. Who forms one is the
members' own declaration, under the rules of procedure of the chamber; it does not
follow from the election.

## Rules that always hold

- A mandate is in at most one caucus. A mandate in none is a member without a caucus.
- A caucus is never empty and holds only mandates of its chamber.
- Joining and leaving are events with a day. Forming a caucus is the same event: its first
  members join it.
- Whoever leaves a caucus keeps the seat, and the party the seat was won for stays on
  record.
- A law may say who can form a caucus. Then every change is checked against it, and one
  that the law does not allow stops the run.
- Caucuses by party are the usual case and a shortcut, not a rule: the engine offers
  them, and a record of the real caucuses replaces them.

## In the code

`wahlwerk.model.Caucus`, `Chamber.with_caucuses_by_party`, `get_caucus_of` and
`get_seats_by_caucus`. A named ballot is added up per caucus by
`wahlwerk.rules.CountBallotByCaucus`. The tests are in
`tests/rules/test_caucus_and_named_votes.py`.

A change is a `wahlwerk.model.CaucusChange`, carried out by the step
`wahlwerk.rules.MoveToCaucus` in the phase `caucus`. A law for it is found under the matter
`caucus`, and what it needs of the election (who passed the threshold, how many members a
caucus needs) comes from the [timeline](timeline.md). The tests are in
`tests/systems/de/st/test_verf_art47.py`.

## In Germany

A caucus is a *Fraktion*; a smaller group may be a *Gruppe*, a member in none is
*fraktionslos*. In Sachsen-Anhalt the Verfassung says who may form a Fraktion (Art. 47,
[page](../laws/de/st/verf.2020.art47.md)); the *Geschäftsordnung* repeats it and adds the
Gruppe, which is not built.
