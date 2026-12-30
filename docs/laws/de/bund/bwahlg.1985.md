# de.bund.bwahlg.1985: Bundeswahlgesetz, 1985 to 1990

- Governs: `de.bund.bundestag`
- Text: Bundeswahlgesetz in der Fassung der Bekanntmachung vom 1. September 1975 (BGBl. I S. 2325),
  geändert durch das Siebte Gesetz zur Änderung des Bundeswahlgesetzes vom 8. März 1985
  (BGBl. I S. 521).
- Source: https://media.offenegesetze.de/bgbl1/1985/bgbl1_1985_15.pdf, retrieved 2026-12-30
- In force: 1985-03-16 to 1990-09-01. The first day is stated in the notice of 21 September 1990
  (BGBl. I S. 2059). The last is the day before the law of 29 August 1990 on the Wahlvertrag came
  into force, as the same notice states.

The gazette of those years is a scan. The provisions were taken from its text recognition on 2026-12-30 and not yet read against the page image by a person, so every row below says no. The files are recorded in `wahlwerk-data/laws/de/bund/bwahlg.1985/source.toml`.

The law of 1985 put the largest remainders in the place of d'Hondt. It names no method: the
words Hare and Niemeyer are not in the text. The whole of Sec. 6 and 7 after the change is
printed in the notice of 1990.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 1 (1), Sec. 53 Nr. 1 | The Bundestag has 518 members, 259 of them elected in Wahlkreise. As long as the law cannot hold in Berlin in full, the numbers are 496 and 248, and Berlin sends 22 members more. | `SetChamberSize(seats=496)` | no; text recognition of the gazette |
| count | Sec. 5 | One member is elected in each Wahlkreis; the Erststimmen are counted per candidate. | `SumVotes` | no; text recognition of the gazette |
| count | Sec. 6 (1) S. 1 | The Zweitstimmen of each Landesliste are added up. | `SumVotes` | no; text recognition of the gazette |
| qualify | Sec. 5 | Elected is the candidate with the most votes, a tie is decided by lot. | `ElectOnePerUnit` | no; text recognition of the gazette |
| qualify | Sec. 6 (6) | A party takes part with 5 % of the valid Zweitstimmen of the whole country or with three Wahlkreis seats. Lists of parties of national minorities are free of it. | `ApplyThreshold(number_unit_seats=3, exempt=("ssw",))` | no; text recognition of the gazette |
| allocate | Sec. 6 (1) S. 3 | Winners of no party, of a party without a Landesliste in the Land, and of a party below the threshold are taken off the number of seats. | `SetSeatsToApportion` | no; text recognition of the gazette |
| allocate | Sec. 6 (2); Sec. 7 (2) | The seats left, times the Zweitstimmen of a list, are divided by the Zweitstimmen of all lists; whole numbers first, then the largest remainders. Connected lists count as one list. | `ApportionSeats(compute_largest_remainder)` | no; text recognition of the gazette |
| allocate | Sec. 7 (3) S. 1 | The seats of connected lists are divided among them by their Zweitstimmen, by the same method. | `ApportionToLists(compute_largest_remainder, keeps_held=False)` | no; text recognition of the gazette |
| allocate | Sec. 6 (4), (5); Sec. 7 (3) S. 2 | The Wahlkreis seats a party won in the Land are taken off its list. Seats beyond the number of the list stay with the party, the Bundestag grows by them, and nothing is divided again. | `DeductUnitSeatsPerList` | no; text recognition of the gazette |
| form | Sec. 5 to 7 | No provision of its own: the results of the above are put together. | `FormChamber` | no; text recognition of the gazette |

## Readings

- The run takes every Landesliste of a party as connected with the others (Sec. 7). Landeslisten of one party count as connected unless it says otherwise. Whether a party ever declared otherwise was not looked up; the published seats of every Land come out.
- CDU and CSU are two parties. Each is divided by itself.
- The lists of parties of national minorities are free of the threshold. The only party that has stood as one is the SSW, which the object names.
- The 22 members of Berlin were elected by the Abgeordnetenhaus and are no part of the run.

## Not modelled

- Sec. 6 (1) S. 2: the Zweitstimmen of voters whose Erststimme elected a candidate of no party, or of
  a party without a Landesliste in the Land, are not counted. The tally does not say how a
  voter combined the two votes.
- Sec. 6 (3): a party with more than half of the votes and not more than half of the seats gets a
  further seat. It has never applied.
- A list with fewer names than seats, which needs the nominations.
- A tie. The law decides it by lot; the run stops and asks for the lot.

## Elections it is tested against

The election of 25 January 1987 comes out as published (`tests/golden/de/bund/test_bundestag.py`): the seats of every party
in every Land and how many of them were won in a Wahlkreis, 497 seats in all.
