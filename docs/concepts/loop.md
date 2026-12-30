# Loop

A loop is a step that holds a block of steps and runs it as often as the law asks:
once more for a larger chamber, until an overhang is balanced.

## Rules that always hold

- Every step of every round is in the trace, with the number of its round.
- A round is tried first and then kept or dropped. A dropped round changes nothing and
  leaves an entry that says why.
- A loop that runs no round leaves an entry that says so.
- The block is written once in the law, however often it runs.

## In the code

`wahlwerk.engine.Loop` and `Rounds`; the loops of the laws on record are
`RaiseByOverhang`, `RaiseUntilBalanced` and `RaiseInProportion` in `wahlwerk.rules`.

## In Germany

Sec. 35 (8) LWG LSA raises the chamber by twice the *Mehrsitze* and divides again.
Sec. 58 (6) LKWG M-V raises it seat by seat until the *Überhang* is levelled.
Sec. 19 (2) LWahlG of Berlin raises it once, to a size worked out from the *Zweitstimmen*.
