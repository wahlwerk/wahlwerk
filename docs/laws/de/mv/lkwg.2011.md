# de.mv.lkwg.2011: Landes- und Kommunalwahlgesetz (LKWG M-V)

- Governs: `de.mv.landtag`
- Text: LKWG M-V vom 16. Dezember 2010 (GVOBl. M-V S. 690), Fassung gültig vom
  1. September 2026 bis 31. Dezember 2028, zuletzt geändert durch Artikel 12 des
  Gesetzes vom 8. Juli 2026 (GVOBl. M-V S. 719, 731).
- Source: https://www.landesrecht-mv.de/bsmv/document/jlr-LKWGMVrahmen
- In force: from 2011-01-01.

Sec. 57 and 58 were read on 2026-12-30 in the version named above, and Art. 20 (2) of
the Verfassung in the version in force since 21 February 2025. The files are recorded
in `wahlwerk-data/laws/de/mv/lkwg.2011/source.toml` and
`wahlwerk-data/laws/de/mv/verf.2025/source.toml`.

One law object covers the elections of 2011, 2016, 2021 and 2026, because the rules it
is built from have not changed since the law came into force:

- Sec. 57 and 58: the table of contents of the text named above gives the day from which
  each section is valid in its present wording. For both it is 1 January 2011. Sections
  that were amended carry a later day there (Sec. 46 and 55: 17 January 2015).
- Art. 20 (2) of the Verfassung: the edition of 2025 lists all seven amendments since
  1993 with the articles they changed. Art. 20 is not among them.

The wording of Sec. 57 and 58 was also compared with the version last amended on
28 January 2021 and is the same. The texts as they stood in 2011 and 2016 were not read
themselves; the two lists were read on 2026-12-30.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Art. 20 (2) Verf. M-V | The Landtag has at least 71 seats. | `SetChamberSize(seats=71)` | 2026-12-30 |
| count | Sec. 57 | The Erststimmen are counted per Wahlkreis and option. | `SumVotes` | 2026-12-30 |
| count | Sec. 58 (2) S. 1 | The Zweitstimmen are counted in the Land per party. | `SumVotes` | 2026-12-30 |
| qualify | Sec. 57 | The candidate with the most Erststimmen wins the Wahlkreis. | `ElectOnePerUnit` | 2026-12-30 |
| qualify | Sec. 58 (1) | Only parties with 5 % of the Zweitstimmen take part. | `ApplyThreshold` | 2026-12-30 |
| allocate | Sec. 58 (2) S. 3 | Seats won outside the division are taken off the 71. | `SetSeatsToApportion` | 2026-12-30 |
| allocate | Sec. 58 (3), (4) | Seats go by Hare/Niemeyer, with a majority clause. | `ApportionSeats(compute_majority_first)` | 2026-12-30 |
| allocate | Sec. 58 (5) | Wahlkreis seats are deducted from a party's seats. | `DeductUnitSeats` | 2026-12-30 |
| allocate | Sec. 58 (6) | Überhang raises the chamber seat by seat, with at most twice as many Ausgleichsmandate, and to an odd size. | `RaiseUntilBalanced(limit=2, has_odd_size=True)` | 2026-12-30 |
| form | Sec. 57, 58 | No provision of its own: the results of the above are put together. | `FormChamber` | 2026-12-30 |

## Readings

- Sec. 58 (1): "fünf Prozent der abgegebenen gültigen Stimmen" is read as the valid
  Zweitstimmen in the Land.
- Sec. 58 (4): the list with the majority takes one seat first, and the seats left then
  go by the highest fractions of all lists, that list included.
- Sec. 58 (3), (4): if the list with the majority is itself among those tied for the last
  seats, the clause gives it its seat first, and the lot is drawn for the seats left.
  The text can also be read so that the lot comes first.
- Sec. 57 S. 3, Sec. 58 (3) S. 5: a tie is decided by the lot on record. Without one the
  run stops ([lot](../../../concepts/lot.md)).
- Sec. 58 (6): the chamber is raised one seat at a time until no Überhang is left. The
  Ausgleichsmandate are counted as the seats the chamber gains beyond its first size
  plus the first Überhang, and a size that would need more than twice the Überhang is
  not taken. The text gives the limit but not this way of counting; it is taken over
  from the first engine and gives the published result of 2021.

## Not modelled

- Sec. 58 (2) S. 2: the Zweitstimmen of voters whose Erststimme elected an
  Einzelbewerber, or a candidate of a party without a Landesliste, are not counted.
- Sec. 58 (5) S. 4: a list with fewer names than seats.

## Elections it is tested against

The Landtag elections of 2011, 2016, 2021 and 2026 come out as published: per party,
split into Wahlkreis and list seats, and Wahlkreis by Wahlkreis
(`tests/golden/test_de_landtag.py`). 2021 is the case for Sec. 58 (6): 71 seats rise
to 79.
