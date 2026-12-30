# de.bund.bwahlg.1990: Bundeswahlgesetz, the election of 2 December 1990

- Governs: `de.bund.bundestag`
- Text: Bundeswahlgesetz in der für die Wahl zum 12. Deutschen Bundestag geltenden Fassung der
  Bekanntmachung vom 21. September 1990 (BGBl. I S. 2059), geändert durch das Zehnte Gesetz zur
  Änderung des Bundeswahlgesetzes vom 8. Oktober 1990 (BGBl. I S. 2141); Sec. 53 as printed in
  the notice of 19 October 1990 (BGBl. I S. 2218).
- Source: https://media.offenegesetze.de/bgbl1/1990/bgbl1_1990_49.pdf, https://media.offenegesetze.de/bgbl1/1990/bgbl1_1990_52.pdf and https://media.offenegesetze.de/bgbl1/1990/bgbl1_1990_56.pdf, retrieved 2026-12-30
- In force: 1990-10-11 to 1993-07-27. The first day is stated in the notice of 19 October 1990. The last is
  the day before the text of 23 July 1993 held, as that text states.

The gazette of those years is a scan. The provisions were taken from its text recognition on 2026-12-30 and not yet read against the page image by a person, so every row below says no. The files are recorded in `wahlwerk-data/laws/de/bund/bwahlg.1990/source.toml`.

The text of 3 September 1990 let parties that stood in different Länder connect their lists
(Sec. 53 (2)) and asked 5 % of the whole country. The Bundesverfassungsgericht struck both down
on 29 September 1990 (2 BvE 1/90 and others, BGBl. I S. 2423). The law of 8 October 1990 then
wrote the Sec. 53 that governed the election. No object stands for the five weeks before it.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 1 (1) | The Bundestag has 656 members, 328 of them elected in Wahlkreise. | `SetChamberSize(seats=656)` | no; text recognition of the gazette |
| count | Sec. 5 | One member is elected in each Wahlkreis; the Erststimmen are counted per candidate. | `SumVotes` | no; text recognition of the gazette |
| count | Sec. 6 (1) S. 1 | The Zweitstimmen of each Landesliste are added up. | `SumVotes` | no; text recognition of the gazette |
| count | Sec. 53 (1) | The Zweitstimmen are added up for the western Länder with the Wahlkreise 249 to 256 of Berlin, and for the eastern Länder with the Wahlkreise 257 to 261. | `SumVotes(level="wahlgebiet")` | no; text recognition of the gazette |
| qualify | Sec. 5 | Elected is the candidate with the most votes, a tie is decided by lot. | `ElectOnePerUnit` | no; text recognition of the gazette |
| qualify | Sec. 6 (6), Sec. 53 (1) | A party takes part with 5 % of the valid Zweitstimmen of the western or of the eastern part, or with three Wahlkreis seats. | `ApplyThresholdPerPart(part="wahlgebiet", number_unit_seats=3, counts_invalid=False)` | no; text recognition of the gazette |
| allocate | Sec. 6 (1) S. 3 | Winners of no party, of a party without a Landesliste in the Land, and of a party below the threshold are taken off the number of seats. | `SetSeatsToApportion` | no; text recognition of the gazette |
| allocate | Sec. 6 (2); Sec. 7 (2) | The seats left, times the Zweitstimmen of a list, are divided by the Zweitstimmen of all lists; whole numbers first, then the largest remainders. Connected lists count as one list. | `ApportionSeats(compute_largest_remainder)` | no; text recognition of the gazette |
| allocate | Sec. 7 (3) S. 1 | The seats of connected lists are divided among them by their Zweitstimmen, by the same method. | `ApportionToLists(compute_largest_remainder, keeps_held=False)` | no; text recognition of the gazette |
| allocate | Sec. 6 (4), (5); Sec. 7 (3) S. 2 | The Wahlkreis seats a party won in the Land are taken off its list. Seats beyond the number of the list stay with the party, the Bundestag grows by them, and nothing is divided again. | `DeductUnitSeatsPerList` | no; text recognition of the gazette |
| form | Sec. 5 to 7 | No provision of its own: the results of the above are put together. | `FormChamber` | no; text recognition of the gazette |

## Readings

- The run takes every Landesliste of a party as connected with the others (Sec. 7). Landeslisten of one party count as connected unless it says otherwise. Whether a party ever declared otherwise was not looked up; the published seats of every Land come out.
- CDU and CSU are two parties. Each is divided by itself.
- The two parts are a second tree of the bundle, `units/wahlgebiet.csv`, built from Sec. 53 (1).
- Only the 5 % are asked in each part. The seats are divided in the whole country (Sec. 6 (2)
  is unchanged).
- Parties of the eastern part could stand with joint lists (Listenvereinigungen, Sec. 53 (2)).
  The bundle holds each as one party.

## Not modelled

- Sec. 6 (1) S. 2: the Zweitstimmen of voters whose Erststimme elected a candidate of no party, or of
  a party without a Landesliste in the Land, are not counted. The tally does not say how a
  voter combined the two votes.
- Sec. 6 (3): a party with more than half of the votes and not more than half of the seats gets a
  further seat. It has never applied.
- Sec. 6 (6) S. 2: the lists of parties of national minorities are free of the threshold. None
  stood in 1990, and the step that asks the 5 % in each part has no such setting.
- A list with fewer names than seats, which needs the nominations.
- A tie. The law decides it by lot; the run stops and asks for the lot.

## Elections it is tested against

The election of 2 December 1990 comes out as published (`tests/golden/de/bund/test_bundestag.py`): the seats of every party
in every Land and how many of them were won in a Wahlkreis, 662 seats in all.
