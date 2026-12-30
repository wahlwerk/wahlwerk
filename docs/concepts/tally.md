# Tally

A tally is the counts of one popular vote at the lowest units they were recorded for.
One row is one count: at one unit, of one kind, for one section of the paper, by one
channel, and, for votes, for one option.

## Rules that always hold

- A count is a whole number and never negative.
- Only votes are cast for an option. Every other kind counts people or papers.
- A tally holds each count once.
- A sum over a kind or a section that the tally does not hold is refused. It would
  look like a result of zero.
- The tally says nothing about parties or about where a unit lies. Those are the
  options and the hierarchies beside it.

## In the code

`wahlwerk.model.Tally` and `TallyRow`. The file format is in `docs/bundle.md`, the
tests in `tests/io/test_bundle.py`.

## In Germany

The kinds in the archive are the *Wahlberechtigte* (`eligible`), the *Wähler*
(`voters`), the *ungültige Stimmen* (`invalid`) and the votes. The sections are the
*Erststimme* and the *Zweitstimme*, the channels *Urne* and *Brief*.
