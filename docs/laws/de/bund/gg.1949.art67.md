# de.bund.gg.1949.art67: Grundgesetz, Artikel 67

- Governs: `de.bund.bundestag`, matter `constructive-vote-of-no-confidence`
- Text: Grundgesetz für die Bundesrepublik Deutschland vom 23. Mai 1949 (BGBl. S. 1).
  Art. 63, 67 and 121 have had one wording since 24 May 1949.
- Source: https://www.gesetze-im-internet.de/gg/, retrieved 2026-12-30
- In force: 24 May 1949 to today

The articles were read on 2026-12-30 on the pages of the source, which are recorded in
`wahlwerk-data/laws/de/bund/gg.1949/`. That they were never amended is taken from
https://lexetius.com/GG/67, read the same day, which lists the versions of each article
and shows one, in force since 24 May 1949 (Art. 145 (2) GG). The Bundesgesetzblatt of
1949 was not read.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| ballot | Art. 67 (1) S. 1 | The Bundestag can express its lack of confidence in the Bundeskanzler only by electing a successor with the majority of its members, and asking the Bundespräsident to dismiss the Bundeskanzler. | `CountBallot`, `RepeatBallots(number_ballots=1)`, `DecideByMajority(of="members")` | 2026-12-30 |
| ballot | Art. 121 | The majority of the members is the majority of the number of members the law sets. | the same step | 2026-12-30 |
| | Art. 67 (1) S. 2 | The Bundespräsident has to dismiss the one and appoint the other. | not modelled | 2026-12-30 |
| | Art. 67 (2) | Forty-eight hours lie between the motion and the election. | not modelled | 2026-12-30 |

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
- The motion names one successor and is voted on once. The text names no further
  ballot, so a second one on record stops the run.

## Not modelled

- The forty-eight hours of Art. 67 (2).
- What follows from the vote: the dismissal and the appointment.
- Who may bring the motion; the Geschäftsordnung of the Bundestag says so and was not
  read.

## Votes it is tested against

Both votes under this article (`tests/golden/de/bund/test_bundeskanzler.py`):

- 27 April 1972, the motion to elect Rainer Barzel: 247 votes, two short of the 249 that
  496 members ask for. Counts from the Datenhandbuch 1949 bis 1999, chapter 6.14, p. 1231.
- 1 October 1982, the motion to elect Helmut Kohl: 256 votes of 249 needed, with 497
  members. Counts from the same book, chapter 6.1, p. 1023.

The chamber of these runs is a number of seats typed into the test, as on the page of
[Art. 63](gg.1949.art63.md).
