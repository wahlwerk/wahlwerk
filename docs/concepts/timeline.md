# Timeline

A timeline is the states of one body between two elections, in order: the chamber the
election formed, and the chamber after each [event](event.md).

## Rules that always hold

- The first state is the run of the election, from the day the body first met.
- Every later state is the run of one event, and it starts from the state before it.
- It ends when the law says the term is over. From that day on it has no chamber, and
  nothing can change it any more.
- The days never go back. Several events can fall on one day; the last one counts.
- What the runs leave behind, such as who passed the threshold and who can still follow,
  the next one starts from. Other values are refused.
- A vote is held by the chamber of its day, and leads back through every event to the
  election and its tally.

## In the code

`wahlwerk.timeline.Timeline`, with `add`, `states`, `facts`, `day_end` and
`get_state(day)`. A run is given
the last run as the origin of its chamber:

```python
last = timeline.states[-1]
trace = law.run(
    {CHAMBER: last.chamber, EVENT: departure, RESERVES: reserves},
    origins={"chamber": last.trace},
)
timeline.add(trace)
```

For a term in the archive ([format](../bundle.md)) one call does all of it, each
event under the law of its day:

```python
timeline = LAWS.run_term(read_term(folder), election)
timeline.get_state(date(2021, 10, 6)).chamber.vacant
timeline.get_state(date(2025, 1, 1)).chamber.get_seats_by_caucus()
```

`states` holds one state per run, with the seat filled again. `get_state(day)` also knows
the days on which a seat was still vacant. Tested on the 8th Landtag of Sachsen-Anhalt
(`tests/golden/test_de_st_landtag_term_2021.py`).

The end of the term is an event like the others, `wahlwerk.model.NextChamberMeets`. The
step `EndTerm` works out the day, under the law found by the matter `term`.

## In Germany

The time between two elections is the *Wahlperiode*. In Sachsen-Anhalt it ends when the
new Landtag first meets (Art. 43 Verf. LSA, read 2026-12-30,
[page](../laws/de/st/verf.2020.art43.md)).
