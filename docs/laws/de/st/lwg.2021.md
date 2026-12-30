# de.st.lwg.2021: Wahlgesetz des Landes Sachsen-Anhalt (LWG)

- Governs: `de.st.landtag`
- Text: LWG in der Fassung der Bekanntmachung vom 18. Februar 2010 (GVBl. LSA S. 80),
  zuletzt geändert durch Artikel 2 des Gesetzes vom 19. März 2021 (GVBl. LSA S. 98).
- Source: https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/Gesetze_8.WP/2021_Wahlgesetz_LWG.pdf
- In force: the first day is not on record.

The provisions below were read on 2026-12-30 in the version named above, from the file
kept in `wahlwerk-data/laws/de/st/lwg.2021/as_found/2021_Wahlgesetz_LWG.pdf`.

They were also compared with the version last amended on 7 February 2025 (GVBl. LSA
S. 316), which governed the election of 2026: Sec. 1 (1), 31 to 33 and 35 (1) to (8a)
have the same wording, apart from two spellings ("im Lande" and "im Land", "nach
Absätzen" and "nach den Absätzen").

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 1 (1) | The Landtag has at least 83 seats. | `SetChamberSize(seats=83)` | 2026-12-30 |
| count | Sec. 31, 32 | The Erststimmen are counted per Wahlkreis and option. | `SumVotes` | 2026-12-30 |
| count | Sec. 35 (2) | The Zweitstimmen are counted in the Land per party. | `SumVotes` | 2026-12-30 |
| qualify | Sec. 33 | The candidate with the most Erststimmen wins the Wahlkreis. | `ElectOnePerUnit` | 2026-12-30 |
| qualify | Sec. 35 (3) | Only parties with 5 % of the Zweitstimmen take part. | `ApplyThreshold` | 2026-12-30 |
| allocate | Sec. 35 (4) | Seats won outside the division are taken off the chamber size. | `SetSeatsToApportion` | 2026-12-30 |
| allocate | Sec. 35 (5), (6) | Seats go by Hare/Niemeyer, with a majority clause. | `ApportionSeats(compute_majority_first)` | 2026-12-30 |
| allocate | Sec. 35 (7) | Wahlkreis seats are deducted from a party's seats. | `DeductUnitSeats` | 2026-12-30 |
| allocate | Sec. 35 (8a) | The size a Fraktion needs is measured after each division. | `SetCaucusSizeFromAllVotes` | 2026-12-30 |
| allocate | Sec. 35 (8) | Mehrsitze raise the chamber by twice their number, and Sec. 35 (4) to (7) run again: twice for any Mehrsitze, after that only for more than half a Fraktion. | `RaiseByOverhang(number_rounds_full=2)` with `RaiseChamberSize(factor=2)` | 2026-12-30 |
| form | Sec. 33, 35 | No provision of its own: the results of the above are put together. | `FormChamber` | 2026-12-30 |

## Readings

Where the text leaves room, this is how the code reads it.

- Sec. 35 (6): the list with the majority takes one seat first, and the seats left then
  go by the highest fractions of all lists, that list included. The text excludes no
  list from them.
- Sec. 35 (5), (6): if the list with the majority is itself among those tied for the last
  seats, the clause gives it its seat first, and the lot is drawn for the seats left.
  The text can also be read so that the lot comes first.
- Sec. 33 (2), Sec. 35 (5) S. 5: a tie is decided by the lot on record. Without one the
  run stops ([lot](../../../concepts/lot.md)).
- Sec. 35 (8) S. 8: a further distribution takes place when the Mehrsitze left to one
  party are more than half the size of a Fraktion. The text speaks of "der Partei", so
  the largest overhang of a single party is compared, not the sum over parties.
- Sec. 35 (8a): the text does not say how the fictitious party enters the count. It is
  added to the parties the seats are divided among, with five per cent of all valid
  Zweitstimmen, and gets the whole seats of that share. This reading is taken over from
  the first engine and gives the published results of 2021 and 2026.

## Not modelled

- Sec. 32 S. 2: the Zweitstimmen of voters whose Erststimme elected an Einzelbewerber
  are not counted. The tally cannot express this yet.
- Sec. 35 (7) S. 3, 4 and (9): which persons of a list are elected and who is next.
  This needs the nominations. Who follows a member who leaves is a law of its own,
  [de.st.lwg.2021.sec40](lwg.2021.sec40.md).

## Elections it is tested against

The Landtag elections of 2021 and 2026 come out as published, per party and split into
Wahlkreis and list seats (`tests/golden/de/test_landtag.py`). 2021 is the case for
Sec. 35 (8): 83 seats rise to 97 in two rounds.
