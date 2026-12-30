# Event

An event changes a chamber between two elections. A member leaves, and another person may
follow; or members join or leave a [caucus](caucus.md). A law says who follows and who may
join. This page is about leaving and following.

## Rules that always hold

- An event has a day, and it counts from that day on. The successor may follow later; the
  seat is vacant in between, and both days are recorded.
- A seat whose member has left is vacant. It stays a seat of the chamber, so a majority
  of the members is still taken of it, but nobody votes for it.
- Whoever follows does so in the order of the list. Everyone passed over is on record
  with the reason, and is off the list like the successor.
- A list that is used up is not the same as a list that is not on record. The first
  leaves the seat vacant, the second stops the run.
- A seat with no list behind it may be filled by a by-election: its unit votes again. The
  winner can stand for another party than the member before. No other seat changes.
- A seat waits for a by-election only if the law says one is due. The timeline keeps the
  list of these seats, and a by-election for any other is refused.
- A successor is in no caucus until he or she joins one, which is an event of its own.

## In the code

`wahlwerk.model.Departure`, `Reserve`, `ReserveList` and `Succession`; the steps
`VacateSeat`, `FillFromReserve` and `CallByElection` in `wahlwerk.rules`, in the phase
`succession`. A law for it is found under the matter `succession`. The by-election is a
`wahlwerk.model.ByElection` with a tally of its own, under the matter `by-election`; its
last step is `FillByElection`. The chamber of a day comes from the
[timeline](timeline.md). The tests are in
`tests/law/test_timeline.py` and `tests/systems/de/st/test_lwg_sec43.py`.

## In Germany

A person who follows is a *Nachrücker*, in the electoral law of Sachsen-Anhalt an
*Ersatzperson* (Sec. 40 LWG LSA, read 2026-12-30). A member who gives up the seat
declares a *Mandatsverzicht*. A by-election is an *Ersatzwahl* (Sec. 43 LWG LSA, read
2026-12-30, [page](../laws/de/st/lwg.2021.sec43.md)).
