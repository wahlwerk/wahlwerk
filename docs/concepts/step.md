# Step and protocol

A step is the smallest piece of a law that can be carried out: it reads some facts,
writes others and cites the provision it follows. A protocol is the ordered sequence
of steps that carries out a law.

## Rules that always hold

- A step declares the facts it reads and the facts it writes. It is handed the facts
  it declared and nothing else.
- A step returns exactly the facts it declared, or says in words why it does not
  apply. Both end up in the trace.
- A step is a frozen record of its settings (a share, a number of seats). Changing a
  setting makes a new step, which is how a reform is written.
- A protocol is checked before it runs: an empty one, one in which a step reads a fact
  that nothing provides, and one in which a name has two types are refused.
- A run that fails hands over the trace up to the failing step with its error.

## In the code

`wahlwerk.engine.Step`, `Skipped`, `check_protocol` and `run`. The tests are in
`tests/engine/test_engine.py`, a complete example in `examples/toy_law.py`.

## In Germany

Nothing here is specific to a country. A step usually follows one *Absatz* of a
*Paragraph*, and its provision is written as `Sec. 35 (4)`.
