# Fact

A fact is one named, typed value that a run passes from step to step: the tally, the
votes per list, the size of the chamber, the chamber itself. A fact is declared once,
with its name, its type and a sentence that says what it is.

## Rules that always hold

- The set of facts is open. The engine knows no fact by name, and a new system
  declares the facts its laws need.
- One name has one type within a protocol.
- A value that does not have the declared type is refused: as an input before the run
  starts, as the output of a step when the step returns it.

## In the code

`wahlwerk.facts.Fact`. The checks are in `wahlwerk.engine`, the tests in
`tests/engine/test_engine.py`.

## In Germany

Nothing here is specific to a country. The facts of German laws (for example the
*Überhang* of a party) are declared with those laws in `systems/de/`.
