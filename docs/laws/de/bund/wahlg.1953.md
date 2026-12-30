# de.bund.wahlg.1953: Wahlgesetz zum zweiten Bundestag und zur Bundesversammlung

- Governs: `de.bund.bundestag`
- Text: Wahlgesetz zum zweiten Bundestag und zur Bundesversammlung vom 8. Juli 1953
  (BGBl. I S. 470).
- Source: https://media.offenegesetze.de/bgbl1/1953/bgbl1_1953_32.pdf, retrieved 2026-12-30
- In force: 1953-07-11 to 1956-05-22. The first day is the day after the gazette was issued
  (Sec. 60), worked out and not stated in a source. The last is unverified: it is the day before
  the Bundeswahlgesetz of 7 May 1956 came into force, fourteen days after it was published.

The gazette is a scan. The provisions were taken from its text recognition on 2026-12-30. The
page image of Sec. 6 to 8 (S. 471) was looked at the same day by the tool that wrote this page,
and the nine numbers of Sec. 6 (2) are as printed. No row was read against the scan by a person
yet, so every row says no. The file is recorded in
`wahlwerk-data/laws/de/bund/wahlg.1953/source.toml`.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 6 (1), (2) | The Bundestag has at least 484 members, 242 of them elected in Wahlkreise. Each of the nine Länder elects a number the law names, from 6 in Bremen to 138 in Nordrhein-Westfalen. | `SetChamberSizePerUnit` | no; text recognition of the gazette; page image seen |
| count | Sec. 7, 8 | Every voter has two votes. One member is elected in each Wahlkreis; the Erststimmen are counted per candidate. | `SumVotes` | no; text recognition of the gazette; page image seen |
| count | Sec. 9 (1) S. 1 | The Zweitstimmen of each party in the Land are added up. | `SumVotes` | no; text recognition of the gazette |
| qualify | Sec. 8 | Elected is the candidate with the most votes, a tie is decided by lot. | `ElectOnePerUnit` | no; text recognition of the gazette; page image seen |
| qualify | Sec. 9 (4), (5) | A party takes part with 5 % of the valid Zweitstimmen of the whole country or with one Wahlkreis seat. Lists of national minorities are free of it. | `ApplyThreshold(number_unit_seats=1, exempt=("ssw",))` | no; text recognition of the gazette |
| allocate | Sec. 9 (1) S. 3, 4 | In each Land the seats won by candidates of no party are taken off its number, and the rest is divided among the parties by their Zweitstimmen in the Land, by d'Hondt. | `ApportionSeatsPerUnit(compute_d_hondt)` | no; text recognition of the gazette |
| allocate | Sec. 9 (2), (3) | The Wahlkreis seats of a party in the Land are taken off its number there. Seats beyond it stay with the party, the Land has that many seats more, and nothing is divided again. | `DeductUnitSeatsPerList` | no; text recognition of the gazette |
| form | Sec. 8, 9 | No provision of its own: the results of the above are put together. | `FormChamber` | no; text recognition of the gazette |

## Readings

- The 5 % are those of the whole country, the division is that of each Land. A party that passes
  takes part in every Land.
- Lists of different parties cannot be connected (Sec. 10), and the lists of one party in two
  Länder have nothing to do with each other.
- The 22 members of Berlin (Sec. 6 (3), Sec. 55) were sent by the Abgeordnetenhaus and are no
  part of the run.
- The only party that has stood as one of a national minority is the SSW, which the object names.

## Not modelled

- Sec. 9 (1) S. 2: the Zweitstimmen of voters whose Erststimme elected a candidate of no party are not counted. The tally does not say how a
  voter combined the two votes.
- A list with fewer names than seats, which needs the nominations.
- A tie. The law decides it by lot; the run stops and asks for the lot.

## Elections it is tested against

The election of 6 September 1953 comes out as published (`tests/golden/de/bund/test_bundestag.py`): the seats of every party
in every Land and how many of them were won in a Wahlkreis, 487 seats in all. Three of them are
Überhang, two of the CDU and one of the DP.
