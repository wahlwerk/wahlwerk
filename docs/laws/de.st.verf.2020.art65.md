# de.st.verf.2020.art65: Verfassung des Landes Sachsen-Anhalt, Artikel 65

- Governs: `de.st.landtag`, matter `election-of-head-of-government`
- Text: Verfassung des Landes Sachsen-Anhalt vom 16. Juli 1992 (GVBl. LSA S. 600),
  zuletzt geändert durch Artikel 1 des Gesetzes vom 20. März 2020 (GVBl. LSA S. 64).
- Source: https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/Gesetze_8.WP/2022_07_Landesverfassung_LV.pdf
- In force: the first day is not on record.

Art. 65 was read on 2026-12-30 in the version named above, from the file kept in
`wahlwerk-data/laws/de.st.verf.2020/as_found/`.

It was also compared with the version last amended on 4 May 2026 (GVBl. LSA S. 178),
which governed the vote of 8 December 2026: Art. 65 (1) and (2) have the same wording.
Art. 65 (3), on the ministers and the deputy, was changed and is not modelled, so one
law object governs both votes.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| ballot | Art. 65 (1) | The Landtag elects the Ministerpräsident without debate, by secret vote. | `CountBallot` | 2026-12-30 |
| ballot | Art. 65 (2) S. 1 | Elected in the first ballot is who gets the votes of the majority of the members. | `DecideByMajority(of="members")` | 2026-12-30 |
| ballot | Art. 65 (2) S. 2, 3 | If nobody does, a new ballot follows within seven days, decided by the same majority. | `RepeatBallots(number_ballots=2)` | 2026-12-30 |

## Readings

- "Mehrheit der Mitglieder des Landtages" is read as more than half of the seats of the
  chamber the election formed. A seat that is vacant on the day of the vote is not
  taken off, since the engine has no events between election and vote yet.

## Not modelled

- Art. 65 (2) S. 3 to 5: after a second ballot without a result the Landtag decides
  within fourteen days on ending the term early; if it does not end it, a further
  ballot follows, decided by the majority of the votes cast. A third ballot on record
  stops the run.
- The seven and fourteen days.
- Art. 65 (3): the ministers.

## Votes it is tested against

The election of 8 December 2026, with three candidates: 41, 26 and 10 votes and 6
abstentions in the first ballot, one short of the 42 that 83 members ask for; 44, 25
and 9 votes and 5 abstentions in the second
(`tests/golden/test_de_st_ministerpraesident_2026.py`). The counts are from two
secondary sources that agree; the record of the Landtag itself is not retrieved yet.
The test also derives, from the chamber the election of 6 September 2026 formed, that
the winner got at least 2 and 5 votes from outside his own party, which has 39 seats.

The election of 16 September 2021: 48 votes for and 49 against in the first ballot,
one short of the 49 that 97 members ask for; 53 for, 43 against and one abstention in
the second (`tests/golden/test_de_st_ministerpraesident.py`). The counts are from the
Landtag's magazine ZwischenRuf 03/2021, recorded in
`wahlwerk-data/divisions/de.st.landtag/2021-09-16-ministerpraesident/`.
