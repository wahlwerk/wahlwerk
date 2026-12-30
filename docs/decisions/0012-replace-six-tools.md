# 0012 wahlwerk is to replace six other tools in full

- Date: 2026-12-30
- Status: settled; stage 7 with the first four tools built on 2026-12-30. Replaces decisions 0005 and 0006 of the first engine (in the
  private notebook) in one point: there, ranked and approval methods were left to other
  tools until a law needs one.

## Context

The comparison in [landscape.md](../landscape.md) found no tool that wahlwerk replaces in
full. The maintainer wants this for six of them: apportionment, powerindex, electoral,
poli-sci-kit, voting and votelib.

## Decision

- A tool counts as replaced when each of its calculations has a counterpart in wahlwerk,
  and a test shows the same numbers on the same input. Where we differ on purpose, such as
  a tie that the tool settles by itself, the test and the page say so.
- The functions are written from the literature and the laws, not from the code of the
  tools. voting is under the AGPL-3.0, and its code would bring that licence with it.
- The tools are no dependency of wahlwerk. A test runs one as a development dependency or
  reads numbers stored with the version they came from.
- Formulas go to `calc` and `indices`, steps to `rules`. The laws of Iceland and Norway go
  to `systems/`, each with its page and its text read.
- Everything else holds as before: exact numbers, and a tie is a result.
- The order is that of stages 7 to 10 in [plan.md](../plan.md).

The connectors to pref_voting, VoteKit and abcvoting stay planned. They have more methods
for ranked and approval ballots than votelib, and those are not written again.

## What it costs

Ranked, approval and scored ballots need a record of their own, because a tally row holds
one option and a count. The archive needs a format for it, and an example with a published
result. Methods come in that no law on record uses, so they are tested against the tools
and the literature only.
