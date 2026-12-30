# de.bund.bwahlg.1998: Bundeswahlgesetz, 1998 to 2008

- Governs: `de.bund.bundestag`
- Text: Bundeswahlgesetz in der Fassung der Bekanntmachung vom 23. Juli 1993 (BGBl. I S. 1288, 1594),
  geändert durch Artikel 1 Nr. 1 des Dreizehnten Gesetzes zur Änderung des Bundeswahlgesetzes
  vom 15. November 1996 (BGBl. I S. 1712).
- Source: https://media.offenegesetze.de/bgbl1/1996/bgbl1_1996_58.pdf and https://media.offenegesetze.de/bgbl1/1998/bgbl1_1998_76.pdf, retrieved 2026-12-30
- In force: 1998-10-26 to 2008-03-20. The first day is stated in the notice of 13 November 1998
  (BGBl. I S. 3431). The last is the day the gazette with the law of 17 March 2008 was issued.

The law of 1996 changed two numbers, 656 to 598 and 328 to 299, from a day that a later notice
named. Everything else is the text of 1993, which is a scan: its provisions were taken from the
text recognition on 2026-12-30 and not yet read against the page image by a person. The amending
laws between 1998 and 2005 were searched for a change of Sec. 6 or 7 and none was found; they
were not read in full. The files are recorded in
`wahlwerk-data/laws/de/bund/bwahlg.1998/source.toml`.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 1 (1) | The Bundestag has 598 members, 299 of them elected in Wahlkreise. | `SetChamberSize(seats=598)` | no; text recognition of the gazette |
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

## Not modelled

- Sec. 6 (1) S. 2: the Zweitstimmen of voters whose Erststimme elected a candidate of no party, or of
  a party without a Landesliste in the Land, are not counted. The tally does not say how a
  voter combined the two votes.
- Sec. 6 (3): a party with more than half of the votes and not more than half of the seats gets a
  further seat. It has never applied.
- A list with fewer names than seats, which needs the nominations.
- A tie. The law decides it by lot; the run stops and asks for the lot.

## Elections it is tested against

The elections of 22 September 2002 and 18 September 2005 come out as published (`tests/golden/de/bund/test_bundestag.py`):
the seats of every party in every Land and how many of them were won in a Wahlkreis, 603 seats
in 2002 and 614 in 2005.
