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
- A body is governed by several laws at once: one elects it, others say how it decides
  this or that. Every law names its matter (`election`,
  `election-of-head-of-government`), and a law is looked up by body, day and matter.
- An election bundle has the matter `election`. A division names its own.
- Two laws for the same matter of the same body are never in force on the same day. If
  the dates on record overlap, the lookup refuses to choose.
- One law object stands for every version whose modelled provisions read the same. A
  version gets its own object when a step changes.

## In the code

`wahlwerk.law.Law` and `wahlwerk.law.LawRegistry`. The tests are in
`tests/law/test_law.py`, a complete example in `examples/toy_law.py`.

## In Germany

A law has kinds such as *Bundeswahlgesetz*, *Landeswahlgesetz* and
*Kommunalwahlgesetz* for elections, and *Grundgesetz*, *Landesverfassung* and
*Geschäftsordnung* for what a chamber decides and how.

## In other systems

To be written with the second system (stage 5).
