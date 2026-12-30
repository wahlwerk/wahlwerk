# de.st.verf.2020.art65: Verfassung des Landes Sachsen-Anhalt, Artikel 65

- Governs: `de.st.landtag`, matter `election-of-head-of-government`
- Text: Verfassung des Landes Sachsen-Anhalt vom 16. Juli 1992 (GVBl. LSA S. 600),
  zuletzt geändert durch Artikel 1 des Gesetzes vom 20. März 2020 (GVBl. LSA S. 64).
- Source: https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/Gesetze_8.WP/2022_07_Landesverfassung_LV.pdf
- In force: the first day is not on record.

Art. 65 was read on 2026-12-30 in the version named above, from the file kept in
`wahlwerk-data/laws/de/st/verf.2020/as_found/`.

It was also compared with the version last amended on 4 May 2026 (GVBl. LSA S. 178),
which governed the vote of 8 December 2026: Art. 65 (1) and (2) have the same wording.
Art. 65 (3), on the ministers and the deputy, was changed and is not modelled, so one
law object governs both votes. Art. 51, which says what a vote cast is, was read in both
versions on the same day and is the same in both.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| ballot | Art. 65 (1) | The Landtag elects the Ministerpräsident without debate, by secret vote. | `CountBallot` | 2026-12-30 |
| ballot | Art. 65 (2) S. 1 | Elected in the first ballot is who gets the votes of the majority of the members. | `DecideByMajority(of="members")` | 2026-12-30 |
| ballot | Art. 65 (2) S. 2, 3 | If nobody does, a new ballot follows within seven days, decided by the same majority. | `RepeatBallots(number_ballots=2)` | 2026-12-30 |
| ballot | Art. 65 (2) S. 3, 4 | If that fails too, the Landtag decides within a further fourteen days on ending the term early, by the majority of its members. | `DecideEndOfTerm(after=2)` | 2026-12-30 |
| ballot | Art. 65 (2) S. 4 | If the term is not ended, a further ballot follows without delay. | `RepeatBallots(number_first=3, number_ballots=1)` | 2026-12-30 |
| ballot | Art. 65 (2) S. 5 | Elected is who gets the majority of the votes cast. | `DecideByMajority(of="votes_without_abstentions")` | 2026-12-30 |
| ballot | Art. 51 (1) S. 2, (1a) | Abstentions count as votes not cast, also in elections by the Landtag. | the same step | 2026-12-30 |
| ballot | Art. 51 (2) | The Landtag has a quorum if more than half of its members are present, and keeps it until the lack is established. | `CheckQuorum(is_presumed=True)`, third ballot only | 2026-12-30 |

## Readings

- "Mehrheit der Mitglieder des Landtages" is read as more than half of the seats of the
  chamber. A seat that is vacant on the day of the vote is not taken off. The Verfassung
  does not say so; Sec. 75 (1) GO.LT (version of 6 October 2026, Drs. 9/48, read
  2026-12-30) speaks of the "gesetzliche Zahl der Mitglieder", which the reading follows.
- "Mehrheit der abgegebenen Stimmen" is read as more than half of the votes cast, not
  as the most votes. Art. 65 (2) S. 5 asks for "die Mehrheit", and with several
  candidates a third ballot can end without a result. The text names no fourth ballot,
  so one on record stops the run.
- A vote of "no" is a vote cast, an abstention is not (Art. 51 (1) S. 2, (1a)). The text
  does not say whether an invalid ballot paper is a vote cast; the votes on record had
  none.
- The quorum is checked for the third ballot only. In the first two the winner has the
  votes of more than half of the members, so a quorum was there; a ballot without a
  winner is taken as recorded.
- The vote on ending the term under Art. 65 (2) S. 3, 4 needs the majority of the
  members. Art. 60 (1) asks for two thirds of the members when the Landtag ends its
  term on its own motion; Art. 65 is read as the special rule.

## Open before the court

Whether the members must be able to vote "no" in a third ballot with several candidates
is not decided. The Landesverfassungsgericht ordered on 6 December 2026 (LVG 27/26,
interim order) that a third ballot with several candidates waits for its judgment
unless a "no" can be cast. It called the outcome open (Rn. 17) and left the first two
ballots alone (Rn. 10). The order was read on 2026-12-30:
https://verfassungsgericht.sachsen-anhalt.de/fileadmin/Bibliothek/Politik_und_Verwaltung/MJ/MJ/lvg/LVerfG-LSA_20261206_26-27_eA-ber-mGr_ANONYM.pdf
The hearing set for 15 December 2026 was postponed (press release 005/2026 of
11 December 2026); no judgment was found on 2026-12-30.

The engine takes the options as recorded and does not ask for a "no". A run of a third
ballot with several candidates and without one therefore rests on this open question.

## Not modelled

- The seven and fourteen days, and "without delay".
- Art. 65 (3): the ministers.

## Votes it is tested against

No election has gone past the second ballot on record here. The vote on ending the term
and the third ballot are tested on invented counts (`tests/systems/de/st/test_verf_art65.py`).

The election of 8 December 2026, with three candidates: 41, 26 and 10 votes and 6
abstentions in the first ballot, one short of the 42 that 83 members ask for; 44, 25
and 9 votes and 5 abstentions in the second
(`tests/golden/de/st/test_ministerpraesident_2026.py`). The counts are
from the record of the Landtag, Stenografischer Bericht 9/5, pp. 8-9 and 13, read on
2026-12-30; it also gives 83 papers cast and none invalid in each ballot, and 42 votes
as the majority of the members.
The test also derives, from the chamber the election of 6 September 2026 formed, that
the winner got at least 2 and 5 votes from outside his own party, which has 39 seats.

The election of 16 September 2021: 48 votes for and 49 against in the first ballot,
one short of the 49 that 97 members ask for; 53 for, 43 against and one abstention in
the second (`tests/golden/de/st/test_ministerpraesident_2021.py`). The counts are from the
Landtag's magazine ZwischenRuf 03/2021, recorded in
`wahlwerk-data/divisions/de/st/landtag/2021-09-16-ministerpraesident/`.
