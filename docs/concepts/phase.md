# Phase

A phase is a named part of a law. A law runs phase by phase, and each kind of step
says which phases it may stand in: nothing is divided before the counting is closed.

## Rules that always hold

- A step in a phase it does not allow is refused when the law is created.
- A law names each phase once.
- The steps inside a loop stand in the phase of the loop.
- Every entry of a trace carries its phase.

## In the code

`wahlwerk.engine.Phase` and `Step.phases`. The phases of an election are listed at the
top of `wahlwerk.rules.election`: frame, count, qualify, allocate, form. The tests are in
`tests/engine/test_phases_and_loops.py`, the decision in `docs/decisions/0011-phases.md`.

## In Germany

Nothing here is specific to a country. The election laws on record use all five phases.
