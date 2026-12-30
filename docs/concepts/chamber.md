# Chamber

A chamber is the mandates of a body at one time.

## Rules that always hold

- A chamber holds each mandate once.
- The mandates are the truth about the seats; a number of seats is always counted
  from them.
- A vacant mandate stays a seat. It has no holder, no caucus and no vote.

## How it is formed

After an election the chamber is put together from the seats the units gave and the seats
each party fills from its list. A law may know only one of the two. Where every seat is the
seat of a unit, no step divides seats among parties, and the chamber is formed from the
winners of the units alone (`has_list_seats=False`).

## In the code

`wahlwerk.model.Chamber`, made by `wahlwerk.rules.FormChamber`. How it
changes between two elections is said in [event.md](event.md) and
[timeline.md](timeline.md).

## In Germany

The chambers on record are the *Landtag* of Sachsen-Anhalt and of
Mecklenburg-Vorpommern and the *Abgeordnetenhaus* of Berlin.
