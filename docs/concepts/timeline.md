# Timeline

A timeline is the states of one body between two elections, in order: the chamber the
election formed, and the chamber after each [event](event.md).

## Rules that always hold

- The first state is the run of the election, from the day the body first met.
- Every later state is the run of one event, and it starts from the state before it.
- The days never go back. Several events can fall on one day; the last one counts.
- What one run hands on, such as the persons who can still follow, the next one starts
  from. Other values are refused.
- A vote is held by the chamber of its day, and leads back through every event to the
  election and its tally.

## In the code

`wahlwerk.timeline.Timeline`, with `add`, `states` and `get_state(day)`. A run is given
the last run as the origin of its chamber:

```python
state = timeline.get_state(day)
trace = law.run(
    {CHAMBER: state.chamber, EVENT: departure, RESERVES: reserves},
    origins={"chamber": state.trace},
)
timeline.add(trace)
```

The end of a term is not an event yet, and events have no file format in the archive.

## In Germany

The time between two elections is the *Wahlperiode*. In Sachsen-Anhalt it ends when the
new Landtag first meets (Art. 43 Verf. LSA, read 2026-12-30).
