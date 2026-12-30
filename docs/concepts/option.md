# Option and party

An option is what a vote can be cast for: a candidate, a list, an answer to a
question. A party may stand behind an option, and one party can stand behind many
options (its list, and its candidate in each constituency).

## Rules that always hold

- Every option that got votes is listed once, with its party or with none.
- An option without a party is an independent candidate or an answer.
- Votes are counted per option. Adding them up per party is a step of a law, not a
  property of the data.

## In the code

`wahlwerk.io.Bundle.options`, a mapping from option to party. The file format is in
`docs/bundle.md`.

## In Germany

A candidate without a party is an *Einzelbewerber*.
