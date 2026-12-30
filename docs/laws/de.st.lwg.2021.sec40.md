# de.st.lwg.2021.sec40: Wahlgesetz des Landes Sachsen-Anhalt (LWG), Sec. 40

- Governs: `de.st.landtag`, matter `succession`
- Text: LWG in der Fassung der Bekanntmachung vom 18. Februar 2010 (GVBl. LSA S. 80),
  zuletzt geändert durch Artikel 2 des Gesetzes vom 19. März 2021 (GVBl. LSA S. 98).
- Source: https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/Gesetze_8.WP/2021_Wahlgesetz_LWG.pdf
- In force: until 20 February 2025. The first day is not on record.

The provisions below were read on 2026-12-30 from the file kept in
`wahlwerk-data/laws/de.st.lwg.2021/as_found/2021_Wahlgesetz_LWG.pdf`. The version after
it is [de.st.lwg.2025.sec40](de.st.lwg.2025.sec40.md); they differ in Sec. 40 (3).

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| succession | Sec. 7 (1) Nr. 2, 4, 5 | A member leaves by losing the capacity for public office, by resignation, or by losing eligibility. | `VacateSeat(reasons=...)` | 2026-12-30 |
| succession | Sec. 40 (1) | If a member elected from a list dies or leaves, the seat goes to the next person of that list who is not yet declared elected. | `VacateSeat`, `FillFromReserve` | 2026-12-30 |
| succession | Sec. 40 (2) | The same holds for a member elected in a Wahlkreis. | the same steps | 2026-12-30 |
| succession | Sec. 40 (3) | Passed over is who left the party or was expelled after the election. | `FillFromReserve(left_party_since="election")` | 2026-12-30 |
| succession | Sec. 40 (4) | If nobody is left on the list, the seat stays empty until the end of the term. | `FillFromReserve` | 2026-12-30 |
| succession | Sec. 47 (1), (4) | Who declines, is passed over or gets a seat in a Wahlkreis is no longer on the list. | `FillFromReserve` | 2026-12-30 |

## Readings

- "Nach der Wahl" is read as after the day of the election.
- A vacant seat still counts as a seat where a majority of the members is asked for. The
  Verfassung does not say so. Sec. 75 (1) GO.LT (version of 6 October 2026, Drs. 9/48,
  read 2026-12-30) speaks of the "gesetzliche Zahl der Mitglieder", which the reading
  follows.

## Not modelled

- Sec. 43: the seat of a member who was elected in a Wahlkreis without a list behind him
  or her is filled by a by-election, and stays empty in the last third of the term. The
  engine leaves the seat vacant and says that no list fills it.
- Sec. 7 (1) Nr. 1, 3, 6 and 7, and Sec. 39 and 44: forfeited rights, an invalid
  election, a lost ground for following, a banned party. A departure for one of these
  reasons stops the run.
- Sec. 40 (1): a person who declines the election before taking the seat.
- Sec. 8 (3): when a resignation takes effect. The day is taken from the record.

## Tested against

Five changes in the 8th Landtag, from October 2021 to September 2023: the person the law
names is the one the Landeswahlleiterin named each time (Drs. 8/245 neu, 8/246, 8/2978,
8/3083, `tests/golden/test_de_st_landtag_term_2021.py`). Drs. 8/2978 says that who
declines is out for the rest of the term, as Sec. 47 (1) is read here. Also invented
departures (`tests/test_timeline.py`).
