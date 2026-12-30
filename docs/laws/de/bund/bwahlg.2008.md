# de.bund.bwahlg.2008: Bundeswahlgesetz, 2008 to 2011

- Governs: `de.bund.bundestag`
- Text: Bundeswahlgesetz in der Fassung der Bekanntmachung vom 23. Juli 1993 (BGBl. I S. 1288, 1594),
  geändert durch Artikel 1 des Gesetzes zur Änderung des Wahl- und Abgeordnetenrechts vom
  17. März 2008 (BGBl. I S. 394).
- Source: https://media.offenegesetze.de/bgbl1/2008/bgbl1_2008_10.pdf, retrieved 2026-12-30
- In force: 2008-03-21 to 2011-12-02. The first day is the day after the gazette was issued, worked out and
  not stated in a source. The last is the day the gazette with the law of 25 November 2011
  (BGBl. I S. 2313) was issued, unverified: its commencement clause was not read.

The law of 2008 put a divisor with standard rounding in the place of the largest remainders. It
names no method: the words Sainte-Laguë and Schepers are not in the text. Its change of Sec. 6
was read on 2026-12-30 in the gazette, which is printed text. Everything else is the text of
1993 with 598 seats, taken from the text recognition of a scan and not yet read against the page
image by a person. The files are recorded in `wahlwerk-data/laws/de/bund/bwahlg.2008/source.toml`.

On 3 July 2008 the Bundesverfassungsgericht held that Sec. 7 (3) S. 2 with Sec. 6 (4) and (5)
breaks the Grundgesetz where more Zweitstimmen can cost a party seats, and gave the lawmaker
until 30 June 2011 (2 BvC 1/07 and 7/07, BGBl. I S. 1286). The election of 2009 was held under
this text all the same.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 1 (1) | The Bundestag has 598 members, 299 of them elected in Wahlkreise. | `SetChamberSize(seats=598)` | no; text recognition of the gazette |
| count | Sec. 5 | One member is elected in each Wahlkreis; the Erststimmen are counted per candidate. | `SumVotes` | no; text recognition of the gazette |
| count | Sec. 6 (1) S. 1 | The Zweitstimmen of each Landesliste are added up. | `SumVotes` | no; text recognition of the gazette |
| qualify | Sec. 5 | Elected is the candidate with the most votes, a tie is decided by lot. | `ElectOnePerUnit` | no; text recognition of the gazette |
| qualify | Sec. 6 (6) | A party takes part with 5 % of the valid Zweitstimmen of the whole country or with three Wahlkreis seats. Lists of parties of national minorities are free of it. | `ApplyThreshold(number_unit_seats=3, exempt=("ssw",))` | no; text recognition of the gazette |
| allocate | Sec. 6 (1) S. 3 | Winners of no party, of a party without a Landesliste in the Land, and of a party below the threshold are taken off the number of seats. | `SetSeatsToApportion` | no; text recognition of the gazette |
| allocate | Sec. 6 (2) S. 2 to 7; Sec. 7 (2) | The Zweitstimmen of a list are divided by a divisor and rounded at 0.5; the divisor is set so that all seats are given. Connected lists count as one list. | `ApportionSeats(compute_sainte_lague)` | 2026-12-30, the law of 2008; Sec. 7 (2) no |
| allocate | Sec. 7 (3) S. 1 | The seats of connected lists are divided among them by their Zweitstimmen, by the same method. | `ApportionToLists(compute_sainte_lague, keeps_held=False)` | no; text recognition of the gazette |
| allocate | Sec. 6 (4), (5); Sec. 7 (3) S. 2 | The Wahlkreis seats a party won in the Land are taken off its list. Seats beyond the number of the list stay with the party, the Bundestag grows by them, and nothing is divided again. | `DeductUnitSeatsPerList` | no; text recognition of the gazette |
| form | Sec. 5 to 7 | No provision of its own: the results of the above are put together. | `FormChamber` | no; text recognition of the gazette |

## Readings

- The run takes every Landesliste of a party as connected with the others (Sec. 7). Landeslisten of one party count as connected unless it says otherwise. Whether a party ever declared otherwise was not looked up; the published seats of every Land come out.
- CDU and CSU are two parties. Each is divided by itself.
- The lists of parties of national minorities are free of the threshold. The only party that has stood as one is the SSW, which the object names.
- Sec. 7 (3) S. 1 sends the lists of one party to Sec. 6 (2), so they are divided by the new
  method too.

## Not modelled

- Sec. 6 (1) S. 2: the Zweitstimmen of voters whose Erststimme elected a candidate of no party, or of
  a party without a Landesliste in the Land, are not counted. The tally does not say how a
  voter combined the two votes.
- Sec. 6 (3): a party with more than half of the votes and not more than half of the seats gets a
  further seat. It has never applied.
- A list with fewer names than seats, which needs the nominations.
- A tie. The law decides it by lot; the run stops and asks for the lot.

## Elections it is tested against

The election of 27 September 2009 comes out as published (`tests/golden/de/bund/test_bundestag.py`): the seats of every
party in every Land and how many of them were won in a Wahlkreis, 622 seats in all.
