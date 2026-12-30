# de.bund.bwahlg.1956: Bundeswahlgesetz, 1957 to 1964

- Governs: `de.bund.bundestag`
- Text: Bundeswahlgesetz vom 7. Mai 1956 (BGBl. I S. 383), geändert durch § 14 des Gesetzes über die
  Eingliederung des Saarlandes vom 23. Dezember 1956 (BGBl. I S. 1011).
- Source: https://media.offenegesetze.de/bgbl1/1956/bgbl1_1956_21.pdf and https://media.offenegesetze.de/bgbl1/1956/bgbl1_1956_54.pdf, retrieved 2026-12-30
- In force: 1957-01-01 to 1964-02-21. The first day is that on which the Saarland joined, unverified: the
  commencement clause of the law of 23 December 1956 was not read. The last is the day before the
  law of 14 February 1964 came into force.

The gazette of those years is a scan. The provisions were taken from its text recognition on 2026-12-30 and not yet read against the page image by a person, so every row below says no. The files are recorded in `wahlwerk-data/laws/de/bund/bwahlg.1956/source.toml`.

The law of 7 May 1956 came into force fourteen days after it was published (Sec. 57), with 484
seats outside Berlin. No election fell in the months before the Saarland joined, and no object
stands for them.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 1 (1), Sec. 54 Nr. 1 | The Bundestag has 516 members, 258 of them elected in Wahlkreise. As long as the law cannot hold in Berlin in full, the numbers are 494 and 247, and Berlin sends 22 members more. | `SetChamberSize(seats=494)` | no; text recognition of the gazette |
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

- The run takes every Landesliste of a party as connected with the others (Sec. 7). Until 1975 a party could connect its lists; it did not have to. Whether a party ever declared otherwise was not looked up; the published seats of every Land come out.
- CDU and CSU are two parties. Each is divided by itself.
- The lists of parties of national minorities are free of the threshold. The only party that has stood as one is the SSW, which the object names.
- The 22 members of Berlin were elected by the Abgeordnetenhaus (Sec. 54 Nr. 2) and are no part
  of the run.
- In 1957 the CSU stood in the Saarland too. Its list there got two seats, which the publisher's
  file books under the CDU in the Saarland. The run gives them to the CSU.

## Not modelled

- Sec. 6 (1) S. 2: the Zweitstimmen of voters whose Erststimme elected a candidate of no party, or of
  a party without a Landesliste in the Land, are not counted. The tally does not say how a
  voter combined the two votes.
- A list with fewer names than seats, which needs the nominations.
- A tie. The law decides it by lot; the run stops and asks for the lot.

## Elections it is tested against

The elections of 15 September 1957 and 17 September 1961 come out as published (`tests/golden/de/bund/test_bundestag.py`):
the seats of every party in every Land and how many of them were won in a Wahlkreis, 497 seats
in 1957 and 499 in 1961. For 1957 the test moves the two seats named above before it compares.
