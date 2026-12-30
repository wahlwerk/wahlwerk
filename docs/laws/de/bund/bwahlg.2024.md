# de.bund.bwahlg.2024: Bundeswahlgesetz, since the judgment of 30 July 2024

- Governs: `de.bund.bundestag`
- Text: Bundeswahlgesetz in der Fassung der Bekanntmachung vom 23. Juli 1993 (BGBl. I S. 1288,
  1594), zuletzt geändert durch Artikel 1 des Gesetzes vom 7. März 2024 (BGBl. 2024 I Nr. 91).
  Sec. 4 (2) S. 2 Nr. 2 holds as the Bundesverfassungsgericht read it on 30 July 2024
  (2 BvF 1/23 and others).
- Source: https://www.recht.bund.de/bgbl/1/2023/147/VO.html (the law of 8 June 2023, BGBl. 2023 I
  Nr. 147, which wrote Sec. 1 and 4 to 6 anew), retrieved 2026-12-30 from a copy of the Internet
  Archive
- In force: from 2024-07-30, the day of the judgment. A last day is not on record: the text of the
  Bundeswahlleiterin names a change of 3 July 2026 (BGBl. 2026 I Nr. 199), which was not read.

Sec. 1 and 4 to 6 were read on 2026-12-30 in the text as changed on 7 March 2024, a file of
printed text that is recorded in `wahlwerk-data/laws/de/bund/bwahlg.2024/source.toml`. It carries
the reading of the court as a note to Sec. 4. The tenor was read in a copy of the court's own
page; its print in the gazette (BGBl. 2024 I Nr. 281) could not be fetched. Whether the law was
changed between the judgment and the election of 23 February 2025 was not checked.

From 14 June 2023 to the judgment the law asked 5 % and nothing else. No election fell in that
time, and no object stands for it.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 1 (1) | The Bundestag has 630 members. | `SetChamberSize(seats=630)` | 2026-12-30 |
| count | Sec. 6 (1) S. 1, (2) | The Erststimmen are counted per Wahlkreis and candidate. | `SumVotes` | 2026-12-30 |
| count | Sec. 4 (2) S. 1 | The Zweitstimmen for the Landeslisten of a party in the whole country are added up. | `SumVotes` | 2026-12-30 |
| qualify | Sec. 6 (1) S. 1, (2) | Who has the most Erststimmen of a Wahlkreis. A candidate of no party is elected by that; one of a party needs a seat by cover as well. | `ElectOnePerUnit` | 2026-12-30 |
| qualify | Sec. 4 (2) S. 2 Nr. 2, S. 3 | A party below 5 % of the valid Zweitstimmen is left out, by the court's reading only if its candidates have the most Erststimmen in fewer than three Wahlkreise. Lists of parties of national minorities are free of it. | `ApplyThreshold(number_unit_seats=3, exempt=("ssw",))` | 2026-12-30 |
| allocate | Sec. 4 (1) S. 2 | The winners of no party are taken off the 630. | `SetSeatsToApportion(keeps_party_seats=False)` | 2026-12-30 |
| allocate | Sec. 4 (2) S. 1, Sec. 5 | The seats are divided among the parties by their Zweitstimmen: divided by a divisor and rounded at 0.5, the divisor set so that all seats are given (Oberverteilung). | `ApportionSeats(compute_sainte_lague)` | 2026-12-30 |
| allocate | Sec. 4 (3), Sec. 5 | The seats of a party are divided among its Landeslisten by their Zweitstimmen, in the same way (Unterverteilung). | `ApportionToLists(compute_sainte_lague, keeps_held=False)` | 2026-12-30 |
| allocate | Sec. 6 (1) S. 2 to 4 | In each Land the winners of a party are put in the order of their share of the valid Erststimmen of their Wahlkreis, and the seats of the Landesliste go to them in that order (Zweitstimmendeckung). | `CoverUnitSeatsPerList` | 2026-12-30 |
| allocate | Sec. 6 (4) | The seats of a list that are left after its winners go to the list in its order. | the same step | 2026-12-30 |
| form | Sec. 4 to 6 | No provision of its own: the results of the above are put together. | `FormChamber` | 2026-12-30 |

## Readings

- A winner whom the seats of the list do not cover gets no seat, and the Wahlkreis has no member
  of its own. The run names these winners in the fact `winners_without_seat`.
- For the three Wahlkreise of the threshold the most Erststimmen count, with a seat or without.
  That is what the tenor says in words; how the Bundeswahlleiterin applied it was not looked up,
  and in 2025 no party stood between the two readings.
- A party can stand in a Wahlkreis only where it has a Landesliste (Sec. 20 (2)), so no winner of
  a party stands outside the division.
- The only party that has stood as one of a national minority is the SSW, which the object names.

## Not modelled

- Sec. 4 (2) S. 2 Nr. 1: the Zweitstimmen of voters whose Erststimme elected a candidate of no
  party are not counted. The tally does not say how a voter combined the two votes.
- Sec. 4 (4): a party with more than half of the votes and not more than half of the seats gets
  further seats. It has never applied.
- A list with fewer names than seats (Sec. 6 (4) S. 3), which needs the nominations.
- A tie, also one between two winners with the same share (Sec. 6 (3)). The run stops and asks
  for the lot.

## Elections it is tested against

The election of 23 February 2025 comes out as published (`tests/golden/de/bund/test_bundestag.py`): the seats of every party
in every Land and how many of them were won in a Wahlkreis, 630 seats in all. 23 winners of a
Wahlkreis have no seat.
