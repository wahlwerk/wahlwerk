# de.bund.gg.1949.art63: Grundgesetz, Artikel 63

- Governs: `de.bund.bundestag`, matter `election-of-head-of-government`
- Text: Grundgesetz für die Bundesrepublik Deutschland vom 23. Mai 1949 (BGBl. S. 1).
  Art. 63, 67 and 121 have had one wording since 24 May 1949.
- Source: https://www.gesetze-im-internet.de/gg/, retrieved 2026-12-30
- In force: 24 May 1949 to today

The articles were read on 2026-12-30 on the pages of the source, which are recorded in
`wahlwerk-data/laws/de/bund/gg.1949/`. That they were never amended is taken from
https://lexetius.com/GG/63, read the same day, which lists the versions of each article
and shows one, in force since 24 May 1949 (Art. 145 (2) GG). The Bundesgesetzblatt of
1949 was not read.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| ballot | Art. 63 (1) | The Bundestag elects the Bundeskanzler on the proposal of the Bundespräsident, without debate. | `CountBallot`, `RepeatBallots(number_ballots=1)` | 2026-12-30 |
| ballot | Art. 63 (2) S. 1 | Elected is who gets the votes of the majority of the members of the Bundestag. | `DecideByMajority(of="members")` | 2026-12-30 |
| ballot | Art. 121 | The majority of the members is the majority of the number of members the law sets. | the same step | 2026-12-30 |
| ballot | Art. 63 (3) | If the proposed person is not elected, the Bundestag can elect a Bundeskanzler within fourteen days, with more than half of its members. | `RepeatBallots(number_first=2, number_ballots=None)`, `DecideByMajority(of="members")` | 2026-12-30 |
| | Art. 63 (4) S. 1 | If no one is elected within that time, a new ballot follows without delay, in which the most votes are enough. | not modelled | 2026-12-30 |
| | Art. 63 (2) S. 2, (4) S. 2, 3 | The Bundespräsident appoints the elected person, or after the last ballot may dissolve the Bundestag instead. | not modelled | 2026-12-30 |

## Readings

- The chamber is that of the members with a vote. Until June 1990 the members for
  Berlin had none in this election; that is taken from the Datenhandbuch zur Geschichte
  des Deutschen Bundestages 1949 bis 1999, chapter 6.1, p. 1019
  (https://www.bundestag.de/resource/blob/283210/datenhandbuch_1949_1999.zip, read
  2026-12-30), and no rule of the Grundgesetz says so. A run is handed the chamber
  without them, and their papers stand in the note of each record.
- "Mehrheit der Mitglieder" is the majority of the number of members the law sets
  (Art. 121): more than half of the seats of the chamber, vacant ones and seats beyond the
  regular number included. The votes the Datenhandbuch names as needed follow from the
  seats published for the election before each vote.
- "Mit mehr als der Hälfte seiner Mitglieder" in Art. 63 (3) is read as the same majority
  as in Art. 63 (2).
- Art. 63 (3) sets no number of ballots, so the rule covers every ballot on record after
  the first.
- A ballot is a vote of yes or no on one person. In the ballots of Art. 63 (3) the
  Bundestag may vote on persons of its own choice; a record with several persons runs,
  and each of them needs the majority of the members.

## Not modelled

- Art. 63 (4): the ballot after the fourteen days, in which the most votes are enough,
  and what the Bundespräsident may do after it. A record does not say whether the
  fourteen days are over, so such a ballot would be decided by the majority of the
  members like the others. No election has reached it.
- The fourteen and the seven days, and "without delay".
- Who may propose a person in the ballots of Art. 63 (3); the Geschäftsordnung of the
  Bundestag says so and was not read.

## Votes it is tested against

Every election of a Bundeskanzler from 15 September 1949 to 6 May 2025, 24 in all: the
21 after an election to the Bundestag and the three in the middle of a term (1963, 1966,
1974). Each was decided in the first ballot, but that of 6 May 2025: 310 votes, six short
of the 316 that 630 members ask for, then 325 in the second ballot, which falls under
Art. 63 (3) (`tests/golden/de/bund/test_bundeskanzler.py`). The counts are from the
Datenhandbuch of the Bundestag, recorded with their pages in
`wahlwerk-data/divisions/de/bund/bundestag/`.

The chamber of each run is the one the election before the vote gives when it is run under
the law of its day, without the members for Berlin. Its size must be the number of seats the
Bundeswahlleiterin publishes for that election.

Further ballots are tested on invented counts (`tests/systems/de/bund/test_gg.py`).
