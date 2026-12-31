# de.bund.bwahlg.2020: Bundeswahlgesetz, 2020 to 2023

- Governs: `de.bund.bundestag`
- Text: Bundeswahlgesetz in der Fassung der Bekanntmachung vom 23. Juli 1993 (BGBl. I S. 1288, 1594),
  geändert durch das Fünfundzwanzigste Gesetz zur Änderung des Bundeswahlgesetzes vom
  14. November 2020 (BGBl. I S. 2395).
- Source: https://media.offenegesetze.de/bgbl1/2020/bgbl1_2020_52.pdf, retrieved 2026-12-30
- In force: 2020-11-19 to 2023-06-13. The first day is the day after the gazette was issued (Artikel 2 (1)),
  worked out and not stated in a source. The last is the day the gazette with the law of
  8 June 2023 (BGBl. 2023 I Nr. 147) was issued. Later laws of 2021 were not checked for a
  change of Sec. 6.

The law of 2020 kept the two divisions of 2013 and made the Bundestag grow less. A Landesliste is
no longer sure of all it got in the first division, but of the mean of that and its Wahlkreis
seats, rounded up, or of the Wahlkreis seats where these are more. And up to three Wahlkreis seats
beyond the seats by votes stay without a balance for the other parties.

The change of Sec. 6 (5) and (6) was read on 2026-12-31 in the text of the gazette, which is
printed text; the rest of Sec. 6 is that of 2013. Sec. 1 and 5 are those of 1993 with 598
seats, taken from the text recognition of a scan. The files are recorded in
`wahlwerk-data/laws/de/bund/bwahlg.2020/source.toml`.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 1 (1) | The Bundestag has 598 members, 299 of them elected in Wahlkreise. | `SetChamberSize(seats=598)` | no; text recognition of the gazette of 1993 |
| count | Sec. 5 | One member is elected in each Wahlkreis; the Erststimmen are counted per candidate. | `SumVotes` | no; text recognition of the gazette of 1993 |
| count | Sec. 6 (1) S. 1 | The Zweitstimmen of each Landesliste are added up. | `SumVotes` | 2026-12-31 |
| qualify | Sec. 5 | Elected is the candidate with the most votes, a tie is decided by lot. | `ElectOnePerUnit` | no; text recognition of the gazette of 1993 |
| qualify | Sec. 6 (3) | A party takes part with 5 % of the valid Zweitstimmen of the whole country or with three Wahlkreis seats. Lists of parties of national minorities are free of it. | `ApplyThreshold(number_unit_seats=3, exempt=("ssw",))` | 2026-12-31 |
| allocate | Sec. 6 (2) S. 1 | First division: the 598 seats go to the Länder by their share of the population, by the divisor method with standard rounding. | `ApportionSeatsToUnits(compute_sainte_lague, kind="population")` | 2026-12-31 |
| allocate | Sec. 6 (1) S. 3, (2) | In each Land the seats of winners outside the division are taken off, and the rest is divided among the Landeslisten by their Zweitstimmen there. | `ApportionSeatsPerUnit(compute_sainte_lague)` | 2026-12-31 |
| allocate | Sec. 6 (5) S. 2, 3 | A Landesliste is sure of its Wahlkreis seats, or of the mean of these and its seats of the first division, rounded up, where that is more. A party gets at least the seats of its lists in the first division. | `SetLeastSeatsPerList(takes_mean=True)` | 2026-12-31 |
| allocate | Sec. 6 (5), (6) S. 1 | The number of seats is raised until the division among the parties of the whole country gives every party what its lists are sure of. Up to three Wahlkreis seats beyond that division are left out of the count. | `RaiseUntilLeastSeats(compute_sainte_lague, number_ignored=3)` | 2026-12-31 |
| allocate | Sec. 6 (6) S. 2 | The seats of a party are divided among its Landeslisten by their Zweitstimmen; each list gets at least what it is sure of. | `ApportionToLists(compute_sainte_lague, keeps_held=True, allows_short=True)` | 2026-12-31 |
| allocate | Sec. 6 (6) S. 3 to 5 | The Wahlkreis seats are taken off the number of the list. Wahlkreis seats beyond it stay with the party, the Bundestag grows by them, and nothing is divided again. | `DeductUnitSeatsPerList` | 2026-12-31 |
| form | Sec. 5, 6 | No provision of its own: the results of the above are put together. | `FormChamber` | no; text recognition of the gazette of 1993 |

## Readings

- "Bevölkerungsanteil (Sec. 3 (1))" is taken as the German population of each Land, as the
  Bundeswahlleiter does in the seat calculation. The numbers are rows of the kind `population`
  in the bundle, with the day they are of. Sec. 3 (1) itself was not read.
- CDU and CSU are two parties. Each has its own claim and is divided by itself.
- The only party that has stood as one of a national minority is the SSW, which the object names.
- The number of seats is raised one at a time, and the whole country is divided anew each time.
  The law names no way of finding the number; the smallest that meets the condition is taken.
- The three seats are counted over all parties together: the raising stops as soon as not more
  than three Wahlkreis seats in all lie beyond the seats by votes. In 2021 all three were of
  the CSU.
- A party whose lists are sure of more seats than it has keeps them (`allows_short`): Sec. 6 (6)
  S. 2 gives every Landesliste what Sec. 6 (5) S. 2 found for it, and S. 4 and 5 let the
  Wahlkreis seats stay and the Bundestag grow by the difference. So every list has what it is
  sure of. Which list then holds a seat without a balance is not in the law. The seat calculation
  of 2021 (Der Bundeswahlleiter, Bundestagswahl 2021, Heft 3, 6.1.7, kept in the bundle of
  2021-09-26 under `official/`) names it: of the lists with more Wahlkreis seats than seats of
  the first division, the one with the smallest quotient of its Zweitstimmen and its least seats
  less 0,5 (then 1,5 and 2,5). The step follows that. In 2021 only the CSU was short, with one
  list, so this was not needed; on the votes of 2017 the CDU is short by one seat, which lies
  in Sachsen-Anhalt.

## Not modelled

- Sec. 6 (1) S. 2: the Zweitstimmen of voters whose Erststimme elected a candidate of no party, or of
  a party without a Landesliste in the Land, are not counted. The tally does not say how a
  voter combined the two votes. The seat calculations of the Bundeswahlleiter for these
  elections name no such votes, and every winner was of a party in the division.
- Sec. 6 (7): a party with more than half of the Zweitstimmen and not more than half of the
  seats gets further seats. It has never applied.
- A list with fewer names than seats, which needs the nominations.
- A tie. The law decides it by lot; the run stops and asks for the lot.

## Elections it is tested against

The election of 26 September 2021 comes out as published (`tests/golden/de/bund/test_bundestag.py`): the seats of every party
in every Land and how many of them were won in a Wahlkreis, 736 seats in all, three of them of
the CSU without a balance. The result after the repeat in parts of Berlin on 11 February 2024
comes out too, with 735 seats; it was worked out by this law, which was no longer in force on
the day of the repeat, as the seat calculation of the Bundeswahlleiterin after the repeat
shows. That the law says so was not read.
