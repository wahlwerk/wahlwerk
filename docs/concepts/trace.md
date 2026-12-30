# Trace

A trace is the record of one run: the facts it started with and, for every step, what
the step read, what it wrote and which provision told it to. The result of a run is
the last state of its trace, never a value on its own.

## Rules that always hold

- A trace only grows. An entry is never changed or removed.
- A step cannot read a fact that nothing has written.
- A step that writes nothing says why.
- The state after any step can be rebuilt from the inputs and the entries before it.
- An input that came out of an earlier run points to the trace of that run. A decision
  of a chamber therefore leads back to the tally of the election that formed it.

## In the code

`wahlwerk.trace.Trace` and `wahlwerk.trace.Entry`. Tests are in `tests/engine/test_trace.py`.

## In Germany

Nothing here is specific to a country.
