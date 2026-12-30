# de.st.verf.2020.art43: Verfassung des Landes Sachsen-Anhalt, Artikel 43

- Governs: `de.st.landtag`, matter `term`
- Text: Verfassung des Landes Sachsen-Anhalt vom 16. Juli 1992 (GVBl. LSA S. 600),
  zuletzt geändert durch Artikel 1 des Gesetzes vom 20. März 2020 (GVBl. LSA S. 64).
- Source: https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/Gesetze_8.WP/2022_07_Landesverfassung_LV.pdf
- In force: the first day is not on record.

Art. 43 was read on 2026-12-30 in the version named above and in the version last amended
on 4 May 2026 (GVBl. LSA S. 178), from the files kept in
`wahlwerk-data/laws/de/st/verf.2020/as_found/`. Sentences 1 to 3 have the same wording. The
later version adds who sets the day of the election, which is not built, so one law object
governs both.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| none | Art. 43 S. 1 | The Landtag is elected for five years. | used by Sec. 43 LWG for the length of the term | 2026-12-30 |
| term | Art. 43 S. 2 | Its term ends when the new Landtag first meets. | `EndTerm` | 2026-12-30 |

## Readings

- The day of the first meeting belongs to the new Landtag. The text names the meeting and
  not an hour, and the engine counts in days. The report of the 8th Landtag counts that day
  as its last (Drs. 8/7461, p. 1: "06.07.2021 bis 06.10.2026").

## Not modelled

- Art. 43 S. 3: the months in which the next election has to be held.
- Art. 60: the Landtag ends its term early with two thirds of its members. The term then
  also ends when the new Landtag meets, if Art. 43 S. 2 is read to cover this case.

## Tested against

The end of the 8th Landtag on 6 October 2026, when the 9th first met
(`tests/golden/test_de_st_landtag_term_2021.py`). Also an invented term
(`tests/test_term.py`).
