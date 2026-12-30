# The bundle format (schema 5)

A bundle is a folder that holds one popular vote as published: the counts at the
lowest units, what could be voted for, how the units group upwards, and where the data
comes from. `wahlwerk.io.read_bundle` reads and checks it, `write_bundle` writes it.

```
elections/<country>/<land>/<body>/<day>/
  election.toml
  tally.csv
  options.csv
  units/<hierarchy>.csv
  winners.csv        optional
  official/          optional
  as_found/          optional
```

The folder follows the key of the body, `de.st.landtag`, and the day of the vote
(`elections/de/st/landtag/2021-06-06/`).

## election.toml

| Key | Meaning | Needed to read |
| --- | --- | --- |
| `schema` | The version of this format, `5`. | yes |
| `body` | The key of the body that was voted on. | yes |
| `date` | The day of the vote. | yes |
| `kinds` | The kinds of count the tally uses. `votes` is the one cast for an option. A kind can be a count that is no vote, such as the `population` of a unit by which a law divides seats; its rows stand at the unit they are of. | yes |
| `sections` | The votes on one paper, where a paper carries several. | yes |
| `channels` | The ways votes were cast, where recorded. | yes |
| `hierarchies` | The names of the hierarchies. Each has a file in `units/`. | yes |
| `[source]` | `publisher`, `title`, `url`, `licence`, `retrieved`, `sha256`, and the attribution the publisher asks for. | no, a missing field is logged as a warning |
| `[build]` | The maker and what the bundle was made from. | no |
| `[[lists]]` | Which parties stood with a list per unit, one table per level (below). | no, but a law that divides seats among such lists stops without it |
| `[[lots]]` | The lots that were drawn, one table each (below). | no, most votes have none |

### Lists

Where a party can stand with one list for the whole or with a list in each unit of a level, the
record says who did the second ([list](concepts/list.md)). Every party that is not named had one
list. `parties` is empty if all had one.

```toml
[[lists]]
level = "district"
parties = ["party-a", "party-c"]
source = "Table of the admitted lists, page 6 of the final report"
```

### Lots

A lot is recorded only if it was drawn. It settles the tie it was held for and no other
([lot](concepts/lot.md)).

```toml
[[lots]]                      # two candidates with the same number of votes in a unit
section = "person"
unit = "constituency-7"
tied = ["candidate-a", "candidate-b"]
winners = ["candidate-b"]
source = "Record of the constituency committee, 8 May 2026"

[[lots]]                      # two parties tied for the last of 83 seats
section = "list"
seats_to_apportion = 83
tied = ["party-a", "party-b"]
winners = ["party-a"]
source = "Record of the electoral committee, 12 May 2026"
```

`tied` and `winners` hold options for the seat of a unit and parties for a division of
seats. A missing `source` is logged as a warning.

## tally.csv

Columns `unit,kind,section,channel,option,count`. An empty cell means that the value
does not apply.

- A row of `votes` names its section and its option.
- A row of any other kind has no option.
- Each combination of unit, kind, section, channel and option appears once.
- `count` is a whole number, never negative.

## options.csv

Columns `option,party`. Every option that got votes is listed once. `party` is the
party behind the option and is empty for an independent candidate or an answer.

## units/<hierarchy>.csv

Columns `unit,level,parent`, one row per unit. `parent` is the unit it lies in and is
empty at the top. Every hierarchy holds every counted unit, so a count can be summed
up along each of them. Unit ids are plain keys: where a unit lies is said by the
hierarchy, not by its id.

## winners.csv

Only where the votes for persons were not published. Columns `within,party,count,source`: in the
unit `within`, the party won `count` of the units that lie in it. `wahlwerk.io.read_winners` reads
it and refuses it if the units won are not as many as there are. A run that starts from it leaves
out the steps that would have found the winners (`wahlwerk.rules.leave_out_section`).

## official and as_found

`official/` holds the published result the engine is compared with (the seats), and
`as_found/` the published files the bundle was made from. The published files are kept
byte for byte, and the reader does not open them. Where the seats stand in a large
published file, the maker may write them out beside it as `official/seats.csv` (unit,
option, seats, and of them those won in a unit and those from a list); the README of the
folder says what the table was taken from.

## What the reader refuses

A missing file, other columns than the ones above, a count that is not a whole number,
a kind, section or channel that `election.toml` does not declare, votes for an option
that `options.csv` does not list, a counted unit that a hierarchy lacks, a unit whose
parent is not listed, the same count twice, lists at a level no hierarchy has or of an
unknown party, a lot that names an unknown section, unit, option or party, and two lots
for one tie. The error is an `InputError` that names the file and, where there is one, the
row.

## Divisions: the votes of a chamber

```
divisions/<country>/<land>/<body>/<day>-<what>/
  division.toml
  ballots.csv
```

`division.toml` holds `schema`, `body`, `date`, `matter` (the key the law for this kind
of decision is found by), `subject` (what was voted on),
`options` (everything a vote could be cast for; an abstention is always `abstain`), `candidates` (the options that can
win), `secret` (true or false), optionally `[parties]` (the party of a candidate who is
a person), `present` (per ballot, the members counted as present) and `[source]`. `ballots.csv` has the columns
`ballot,option,count`, with the ballots numbered from 1 without a gap.
A named vote has `choices.csv` instead of `ballots.csv`, with the columns
`ballot,mandate,option` and one row per mandate and ballot; the counts are added up
from it. `wahlwerk.io.read_division` reads and checks the folder.

## Terms: the members between two elections

```
terms/<country>/<land>/<body>/<day of the election>/
  term.toml
  holders.csv        mandate,holder
  departures.csv     day,mandate,reason,day_followed
  reserves.csv       party,name,left_party_on,out_because
  caucuses.csv       day,mandate,caucus
  official/          optional: who followed, as published
```

- `term.toml` holds `schema`, `body`, `election` and `first_met` (days), `next_met`
  (the day the next chamber first met, once it has), `lists` (the
  parties whose list is on record), optionally `[nominations]` (per party, the day its
  list was chosen) and `[source]`.
- `holders.csv` says who took which mandate after the election, by the mandate ids of the
  engine. It may be incomplete.
- `departures.csv` has one row per member who left, in the order of the days. `day` is the
  first day the member no longer holds the seat, `day_followed` the first day the
  successor does; it is empty if nobody followed or the day is the same. If several leave
  on one day, the order of the rows is the order in which the lists are used.
- `reserves.csv` holds the persons who can follow, in the order of their list.
  `out_because` says why somebody can no longer follow. A party in `lists` without a row
  has a used-up list.
- `caucuses.csv` has one row per mandate that joins a caucus or leaves one, in the order of
  the days. `caucus` is empty for who is in none from then on. The caucuses the chamber
  began with are rows of the day it first met. A file with only its header says that
  nothing is on record.
- Who followed is not part of the record that is read: the law says it and the run works
  it out. The published answer lies in `official/`.

A by-election has no place in this format yet, because none is on record. It is added to
the timeline by hand, as `tests/systems/de/st/test_lwg_sec43.py` does.

`wahlwerk.io.read_term` reads and checks the folder, `write_term` writes it, and
`LAWS.run_term(term, election)` gives the [timeline](concepts/timeline.md).
