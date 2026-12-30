# de.bund.bwahlg.2013: Bundeswahlgesetz, 2013 to 2020

- Governs: `de.bund.bundestag`
- Text: Bundeswahlgesetz in der Fassung der Bekanntmachung vom 23. Juli 1993 (BGBl. I S. 1288, 1594),
  geändert durch das Zweiundzwanzigste Gesetz zur Änderung des Bundeswahlgesetzes vom
  3. Mai 2013 (BGBl. I S. 1082).
- Source: https://media.offenegesetze.de/bgbl1/2013/bgbl1_2013_22.pdf, retrieved 2026-12-30
- In force: 2013-05-09 to 2020-11-18. The first day is the day after the gazette was issued (Artikel 2),
  worked out and not stated in a source. The last is the day the gazette with the law of
  14 November 2020 was issued. Changes between 2013 and 2020 were not all read; a search of the
  law of 2016 (BGBl. I S. 1062) for Sec. 6 found none.

The law of 2013 wrote Sec. 6 anew, after the Bundesverfassungsgericht had struck down the
version of 2011 on 25 July 2012 (2 BvF 3/11 and others, BGBl. I S. 1769). The registry
holds no version for the time between, in which no election was held. The seats are divided twice. The first
division, by Land, says what each party must get at least. The second, for the whole country,
gives the seats, and the Bundestag grows until it meets the first.

The new Sec. 6 was read on 2026-12-31 in the text of the gazette, which is printed text.
Sec. 1 and 5 are those of 1993 with 598 seats, taken from the text recognition of a scan. The
files are recorded in `wahlwerk-data/laws/de/bund/bwahlg.2013/source.toml`.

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
| allocate | Sec. 6 (4), (5) S. 1 | A party is sure of what its Landeslisten got in the first division, and of the Wahlkreis seats of a Land where these are more. | `SetLeastSeatsPerList` | 2026-12-31 |
| allocate | Sec. 6 (5), (6) S. 1 | The number of seats is raised until the division among the parties of the whole country, by their Zweitstimmen, gives every party what it is sure of. The Bundestag grows by the difference. | `RaiseUntilLeastSeats(compute_sainte_lague)` | 2026-12-31 |
| allocate | Sec. 6 (6) S. 2 | The seats of a party are divided among its Landeslisten by their Zweitstimmen; each list gets at least the Wahlkreis seats of its Land. | `ApportionToLists(compute_sainte_lague, keeps_held=True)` | 2026-12-31 |
| allocate | Sec. 6 (6) S. 3 to 5 | The Wahlkreis seats are taken off the number of the list, the rest is filled from the list. | `DeductUnitSeatsPerList` | 2026-12-31 |
| form | Sec. 5, 6 | No provision of its own: the results of the above are put together. | `FormChamber` | no; text recognition of the gazette of 1993 |

## Readings

- "Bevölkerungsanteil (Sec. 3 (1))" is taken as the German population of each Land, as the
  Bundeswahlleiter does in the seat calculation. The numbers are rows of the kind `population`
  in the bundle, with the day they are of. Sec. 3 (1) itself was not read.
- CDU and CSU are two parties. Each has its own claim and is divided by itself.
- The only party that has stood as one of a national minority is the SSW, which the object names.
- The number of seats is raised one at a time, and the whole country is divided anew each time.
  The law names no way of finding the number; the smallest that meets the condition is taken.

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

The elections of 22 September 2013 and of 24 September 2017 come out as published (`tests/golden/de/bund/test_bundestag.py`): the seats of every
party in every Land and how many of them were won in a Wahlkreis, 631 and 709 seats in all.
The seats of the Länder in the first division and the least seats of each party (2013: CDU 242,
SPD 183, GRÜNE 61, DIE LINKE 60, CSU 56) are those of the seat calculation of the Bundeswahlleiter,
compared once by hand and not in a test.
