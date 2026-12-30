# de.st.verf.2020.art47: Verfassung des Landes Sachsen-Anhalt, Artikel 47

- Governs: `de.st.landtag`, matter `caucus`
- Text: Verfassung des Landes Sachsen-Anhalt vom 16. Juli 1992 (GVBl. LSA S. 600),
  zuletzt geändert durch Artikel 1 des Gesetzes vom 20. März 2020 (GVBl. LSA S. 64).
- Source: https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/Gesetze_8.WP/2022_07_Landesverfassung_LV.pdf
- In force: the first day is not on record.

Art. 47 was read on 2026-12-30 in the version named above and in the version last amended
on 4 May 2026 (GVBl. LSA S. 178), from the files kept in
`wahlwerk-data/laws/de/st/verf.2020/as_found/`. The wording is the same, so one law object
governs both.

Sec. 2 of the rules of procedure (GO.LT) was read on the same day in three printings, with
the same wording: Drs. 8/1 of 6 July 2021
(https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Drucksachen/d0001van.pdf),
Drs. 8/2558 of 26 April 2023
(https://www.landtag.sachsen-anhalt.de/fileadmin/files/drs/wp8/drs/d2558vun.pdf) and
Drs. 9/48 of 20 October 2026
(https://padoka.landtag.sachsen-anhalt.de/files/drs/wp9/drs/d0048vun.pdf).

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| caucus | Art. 47 (1) S. 1 | Members who belong to one party, or were put up by one party, may form a Fraktion if the party has the share of the votes the electoral law asks for. | `MoveToCaucus` | 2026-12-30 |
| caucus | Sec. 2 (1) GO.LT | The same, and nobody may be in two Fraktionen. | `MoveToCaucus` | 2026-12-30 |
| caucus | Sec. 2 (3) GO.LT | Three members or more who do not reach the Fraktionsmindeststärke may be recognised as a Gruppe. | the size, not the Gruppe | 2026-12-30 |
| caucus | Sec. 35 (8a) LWG | How the number of members a Fraktion needs is worked out. | `SetCaucusSizeFromAllVotes`, in the run of the election | 2026-12-30 |

## Readings

- Art. 47 names a share of the votes and no number of members. That a Fraktion also needs a
  number is read from Sec. 2 (3) GO.LT, which speaks of a "Fraktionsmindeststärke", and from
  Sec. 35 (8a) LWG, which says how to work one out. The Landtag did the same: in the 8th
  term the "Mindestfraktionsstärke" was five members (Drs. 8/7461, p. 4, read 2026-12-30,
  https://padoka.landtag.sachsen-anhalt.de/files/drs/wp8/drs/d7461vun.pdf), and the engine
  finds five.
- The number is asked for when a Fraktion is formed. No text says what happens when one
  becomes smaller later, so it stays a Fraktion.
- The share the electoral law asks for is the five per cent of Sec. 35 (3) LWG.
- Leaving needs nobody's consent, so it is always carried out.

## Not modelled

- A member who was put up by one party and belongs to another now. Art. 47 lets him or her
  join the other Fraktion, but the party somebody belongs to is not on record, so the run
  stops.
- The Gruppe of Sec. 2 (3) GO.LT, which the Landtag has to recognise.
- Guests of a Fraktion, who count for its strength (Sec. 2 (1), 3 GO.LT).
- That the President is told, and may forbid a name (Sec. 2 (2) GO.LT).

## Tested against

The 8th Landtag: six Fraktionen at the beginning, thirteen changes, and the sizes at the
end (Drs. 8/7461, pp. 4 to 13, `tests/golden/de/st/test_term_2021.py`). Also
invented members (`tests/systems/de/st/test_verf_art47.py`).
