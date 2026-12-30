# Quorum

A quorum is the number of members who have to be there for a chamber to decide. It is
about who is present, the majority is about who votes for something.

## Rules that always hold

- The quorum is taken of the members of the chamber.
- Without a quorum nothing is decided, however the votes fell. The votes stay on record.
- The run says what the quorum rests on: members counted as present, the votes cast
  where they alone are enough, or a presumption of the law.
- A law that presumes no quorum needs one shown by the record, or the run stops.

## In the code

`wahlwerk.model.Quorum`, made by `wahlwerk.rules.CheckQuorum` and read by
`DecideByMajority(needs_quorum=True)`. The members present are `present` in
`division.toml` (`docs/bundle.md`). The tests are in
`tests/systems/de/st/test_verf_art51_art78.py`.

## In Germany

The quorum is the *Beschlussfähigkeit*. In Sachsen-Anhalt it is more than half of the
members, and it lasts until its lack is established (Art. 51 (2) Verf. LSA, read
2026-12-30).
