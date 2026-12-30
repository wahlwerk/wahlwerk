# de.st.verf.2020.art51: Verfassung des Landes Sachsen-Anhalt, Artikel 51

- Governs: `de.st.landtag`, matter `motion`
- Text: Verfassung des Landes Sachsen-Anhalt vom 16. Juli 1992 (GVBl. LSA S. 600),
  zuletzt geändert durch Artikel 1 des Gesetzes vom 20. März 2020 (GVBl. LSA S. 64).
- Source: https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/Gesetze_8.WP/2022_07_Landesverfassung_LV.pdf
- In force: the first day is not on record.

Art. 51 was read on 2026-12-30 in the version named above and in the version last
amended on 4 May 2026 (GVBl. LSA S. 178), from the files kept in
`wahlwerk-data/laws/de/st/verf.2020/as_found/`. The wording is the same, so one law object
governs both.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| ballot | Art. 51 (1) S. 1 | The Landtag decides by the majority of the votes cast, unless the Verfassung, a law or its rules of procedure say otherwise. | `CountBallot`, `DecideByMajority` | 2026-12-30 |
| ballot | Art. 51 (1) S. 2 | Abstentions count as votes not cast. | `DecideByMajority(of="votes_without_abstentions")` | 2026-12-30 |
| none | Art. 51 (1a) | (1) also holds for elections by the Landtag. | used by `de.st.verf.2020.art65` | 2026-12-30 |
| ballot | Art. 51 (2) | The Landtag has a quorum if more than half of its members are present, and keeps it until the lack is established. | `CheckQuorum(is_presumed=True)` | 2026-12-30 |

## Readings

- A tie is a rejection, since half of the votes cast is not a majority. The rules of
  procedure say so too: Sec. 73 (2) GO.LT, version of 6 October 2026 (Drs. 9/48), read
  2026-12-30, https://padoka.landtag.sachsen-anhalt.de/files/drs/wp9/drs/d0048vun.pdf
- A record that counts fewer members present than the quorum asks for is taken as the
  lack being established. Nothing is decided then. Under Sec. 70 (4) GO.LT the
  vote then goes on the agenda of the next session.

## Not modelled

- Rules in other laws or in the rules of procedure that ask for another majority.

## Votes it is tested against

A motion on 20 May 2026, by name: 16 to 60, rejected (Stenografischer Bericht 8/113,
pp. 178 to 180, read 2026-12-30, `tests/golden/de/st/test_term_2021.py`). Also
invented counts (`tests/systems/de/st/test_verf_art51_art78.py`).
