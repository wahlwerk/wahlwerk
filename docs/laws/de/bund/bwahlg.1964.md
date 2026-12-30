# de.bund.bwahlg.1964: Bundeswahlgesetz, 1964 to 1985

- Governs: `de.bund.bundestag`
- Text: Bundeswahlgesetz vom 7. Mai 1956 (BGBl. I S. 383), geändert durch das Gesetz zur Änderung des
  Bundeswahlgesetzes vom 14. Februar 1964 (BGBl. I S. 61); published anew on 3 July 1972
  (BGBl. I S. 1100) and on 1 September 1975 (BGBl. I S. 2325).
- Source: https://media.offenegesetze.de/bgbl1/1964/bgbl1_1964_7.pdf, https://media.offenegesetze.de/bgbl1/1972/bgbl1_1972_62.pdf and https://media.offenegesetze.de/bgbl1/1975/bgbl1_1975_105.pdf, retrieved 2026-12-30
- In force: 1964-02-22 to 1985-03-15. The first day is the day after the gazette was issued (Artikel III of
  the law), worked out and not stated in a source. The last is the day before the law of
  8 March 1985 came into force.

The gazette of those years is a scan. The provisions were taken from its text recognition on 2026-12-30 and not yet read against the page image by a person, so every row below says no. The files are recorded in `wahlwerk-data/laws/de/bund/bwahlg.1964/source.toml`.

One object stands for 21 years, because the rules the run follows did not change in them. The
provisions are cited as numbered until 1975. In the text of 1 September 1975 the rule on Berlin
is Sec. 53, and the candidate of no party stands in Sec. 20 (3) where it was Sec. 21 (3). The
amending laws between 1964 and 1972, of 1979 and of 1982 were not all read.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 1 (1), Sec. 54 Nr. 1 | The Bundestag has 518 members, 259 of them elected in Wahlkreise. As long as the law cannot hold in Berlin in full, the numbers are 496 and 248, and Berlin sends 22 members more. | `SetChamberSize(seats=496)` | no; text recognition of the gazette |
| count | Sec. 5 | One member is elected in each Wahlkreis; the Erststimmen are counted per candidate. | `SumVotes` | no; text recognition of the gazette |
| count | Sec. 6 (1) S. 1 | The Zweitstimmen of each Landesliste are added up. | `SumVotes` | no; text recognition of the gazette |
| qualify | Sec. 5 | Elected is the candidate with the most votes, a tie is decided by lot. | `ElectOnePerUnit` | no; text recognition of the gazette |
| qualify | Sec. 6 (4) | A party takes part with 5 % of the valid Zweitstimmen of the whole country or with three Wahlkreis seats. Lists of parties of national minorities are free of it. | `ApplyThreshold(number_unit_seats=3, exempt=("ssw",))` | no; text recognition of the gazette |
| allocate | Sec. 6 (1) S. 3 | Winners of no party, of a party without a Landesliste in the Land, and of a party below the threshold are taken off the number of seats. | `SetSeatsToApportion` | no; text recognition of the gazette |
| allocate | Sec. 6 (1) S. 4; Sec. 7 (2) | The seats left are divided among the Landeslisten by their Zweitstimmen, by d'Hondt. Connected lists count as one list. | `ApportionSeats(compute_d_hondt)` | no; text recognition of the gazette |
| allocate | Sec. 7 (3) S. 1 | The seats of connected lists are divided among them by their Zweitstimmen, by the same method. | `ApportionToLists(compute_d_hondt, keeps_held=False)` | no; text recognition of the gazette |
| allocate | Sec. 6 (2), (3); Sec. 7 (3) S. 2 | The Wahlkreis seats a party won in the Land are taken off its list. Seats beyond the number of the list stay with the party, the Bundestag grows by them, and nothing is divided again. | `DeductUnitSeatsPerList` | no; text recognition of the gazette |
| form | Sec. 5 to 7 | No provision of its own: the results of the above are put together. | `FormChamber` | no; text recognition of the gazette |

## Readings

- The run takes every Landesliste of a party as connected with the others (Sec. 7). Until 2 July 1975 a party could connect its lists; since then they count as connected unless it says otherwise (law of 24 June 1975, BGBl. I S. 1593). Whether a party ever declared otherwise was not looked up; the published seats of every Land come out.
- CDU and CSU are two parties. Each is divided by itself.
- The lists of parties of national minorities are free of the threshold. The only party that has stood as one is the SSW, which the object names.
- The 22 members of Berlin were elected by the Abgeordnetenhaus and are no part of the run.

## Not modelled

- Sec. 6 (1) S. 2: the Zweitstimmen of voters whose Erststimme elected a candidate of no party, or of
  a party without a Landesliste in the Land, are not counted. The tally does not say how a
  voter combined the two votes.
- A list with fewer names than seats, which needs the nominations.
- A tie. The law decides it by lot; the run stops and asks for the lot.

## Elections it is tested against

The six elections from 19 September 1965 to 6 March 1983 come out as published (`tests/golden/de/bund/test_bundestag.py`):
the seats of every party in every Land and how many of them were won in a Wahlkreis. The
Bundestag had 496 seats four times, 497 in 1980 and 498 in 1983.
