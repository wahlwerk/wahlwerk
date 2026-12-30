# de.st.lwg.2025.sec40: Wahlgesetz des Landes Sachsen-Anhalt (LWG), Sec. 40

- Governs: `de.st.landtag`, matter `succession`
- Text: LWG in der Fassung der Bekanntmachung vom 18. Februar 2010 (GVBl. LSA S. 80),
  zuletzt geändert durch Gesetz vom 7. Februar 2025 (GVBl. LSA S. 316).
- Source: Landesrecht Sachsen-Anhalt, document produced by juris; the address is not on
  record.
- In force: Sec. 40 from 21 February 2025, as the table in the document says. No last
  day was found; the document is the version available on 26 September 2026.

The provisions below were read on 2026-12-30 from
`wahlwerk-data/laws/de.st.lwg.2021/as_found/WahlG_ST_2010.pdf`, which is kept on disk
only. Sec. 7, 8, 40 (1), (2), (4), 43 and 47 have the same wording as in
[de.st.lwg.2021.sec40](de.st.lwg.2021.sec40.md). Its readings and gaps hold here too.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| succession | Sec. 7 (1) Nr. 2, 4, 5 | A member leaves by losing the capacity for public office, by resignation, or by losing eligibility. | `VacateSeat(reasons=...)` | 2026-12-30 |
| succession | Sec. 40 (1) | If a member elected from a list dies or leaves, the seat goes to the next person of that list who is not yet declared elected. | `VacateSeat`, `FillFromReserve` | 2026-12-30 |
| succession | Sec. 40 (2) | The same holds for a member elected in a Wahlkreis. | the same steps | 2026-12-30 |
| succession | Sec. 40 (3) | Passed over is who left the party or was expelled after the candidates were chosen (Sec. 19). | `FillFromReserve(left_party_since="nomination")` | 2026-12-30 |
| succession | Sec. 40 (4) | If nobody is left on the list, the seat stays empty until the end of the term. | `FillFromReserve` | 2026-12-30 |
| succession | Sec. 47 (1), (4) | Who declines, is passed over or gets a seat in a Wahlkreis is no longer on the list. | `FillFromReserve` | 2026-12-30 |
| succession | Sec. 43 (1) | If a member who won a Wahlkreis without a list behind him or her leaves before two thirds of the term are over, the Wahlkreis votes again. After that the seat stays empty. | `CallByElection(months=40)` | 2026-12-30 |

## Tested against

Three changes in the 8th Landtag, from April 2025 to February 2026: the person the law
names is the one the Landeswahlleiterin named each time (Drs. 8/5382, 8/6546, 8/6593,
`tests/golden/test_de_st_landtag_term_2021.py`). None of them turns on the changed
Sec. 40 (3). Also invented departures (`tests/test_timeline.py`), one of which has another
successor under each of the two versions.
