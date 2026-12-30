# de.st.verf.2020.art78: Verfassung des Landes Sachsen-Anhalt, Artikel 78

- Governs: `de.st.landtag`, matter `amendment-of-constitution`
- Text: Verfassung des Landes Sachsen-Anhalt vom 16. Juli 1992 (GVBl. LSA S. 600),
  zuletzt geändert durch Artikel 1 des Gesetzes vom 20. März 2020 (GVBl. LSA S. 64).
- Source: https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/Gesetze_8.WP/2022_07_Landesverfassung_LV.pdf
- In force: the first day is not on record.

Art. 78 was read on 2026-12-30 in the version named above and in the version last
amended on 4 May 2026 (GVBl. LSA S. 178), from the files kept in
`wahlwerk-data/laws/de/st/verf.2020/as_found/`. The wording is the same, so one law object
governs both.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| ballot | Art. 78 (2) | A law that changes the Verfassung needs a majority of two thirds of the members of the Landtag. | `CountBallot`, `DecideByMajority(of="members", is_share_enough=True)` | 2026-12-30 |
| ballot | Art. 51 (2) | The Landtag has a quorum if more than half of its members are present, and keeps it until the lack is established. | `CheckQuorum(is_presumed=True)` | 2026-12-30 |

## Readings

- "Mehrheit von zwei Dritteln" is read as at least two thirds: 66 of 99 members are
  enough. A majority of one half has to be exceeded.

## Not modelled

- Art. 78 (1): the law has to change the wording of the Verfassung expressly.
- Art. 78 (3): the principles of Art. 2 and 4 cannot be changed.
- The two thirds of the members present that other articles ask for (Art. 50 (2)). They
  need the members present on record and a second minimum, the majority of the members.
- Art. 60 (1), ending the term by two thirds of the members.

## Votes it is tested against

The law on the reform of the parliament of 23 April 2026: 72 to 22 of 97 members, 65 needed
(Stenografischer Bericht 8/112, p. 24, read 2026-12-30,
`tests/golden/de/st/test_term_2021.py`). The President named the same 65. The
record says that three votes not cast were registered as abstentions; that changes
nothing under a majority of the members. Also invented counts
(`tests/systems/de/st/test_verf_art51_art78.py`).
