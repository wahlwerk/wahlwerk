# Law

A law is one version of a set of rules, written as a protocol: an ordered list of
steps, each of which cites the provision it follows. A law has an id, the body it
governs, the text it follows and the dates it was in force. A reform is the same law
with one step or one number replaced, under a new id.

## Rules that always hold

- Every step of a law as enacted names the provision it follows. Only a
  counterfactual, which records the law it changes, may hold a step without one.
- A protocol in which a step reads a fact that no earlier step writes is refused when
  the law is created, not during a run.
- A body is governed by several laws at once: one elects it, another says how it
  decides. A law is therefore looked up by body, day and the fact it produces.
- Two laws that produce the same fact for the same body are never in force on the same
  day. If the dates on record overlap, the lookup refuses to choose.

## In the code

`wahlwerk.law.Law` and `wahlwerk.law.LawRegistry`. The tests are in
`tests/test_law.py`, a complete example in `examples/toy_law.py`.

## In Germany

A law has kinds such as *Bundeswahlgesetz*, *Landeswahlgesetz* and
*Kommunalwahlgesetz* for elections, and *Grundgesetz*, *Landesverfassung* and
*Geschäftsordnung* for what a chamber decides and how.

## In other systems

To be written with the second system (stage 5).
