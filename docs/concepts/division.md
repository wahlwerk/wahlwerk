# Division

A division is the recorded vote of a chamber on one question: what was voted on, what
could be voted for, and the votes of each ballot.

## Rules that always hold

- What can be voted for is not limited. The options are the names the record uses: yes,
  no and abstain, or several persons.
- The candidates are the options that can win. Votes against and abstentions are
  counted, never chosen.
- A ballot never holds more votes than the chamber has members.
- A secret vote is recorded as counts. A named vote, with one choice per mandate, is
  not built yet.

## In the code

`wahlwerk.model.Division`, read by `wahlwerk.io.read_division`. The file format is in
`docs/bundle.md`, the tests in `tests/test_division.py`.

## In Germany

A division with several ballots is an election in *Wahlgängen*. A named vote is a
*namentliche Abstimmung*.
