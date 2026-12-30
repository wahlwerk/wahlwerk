# de.be.lwahlg.2006: Landeswahlgesetz (LWahlG) of Berlin, 2006 to 2025

- Governs: `de.be.abgeordnetenhaus`
- Text: Gesetz über die Wahlen zum Abgeordnetenhaus und zu den Bezirksverordnetenversammlungen
  vom 25. September 1987 (GVBl. S. 2370), in der bis zum 29. April 2025 geltenden Fassung;
  Landeswahlordnung (LWO) in der Fassung vom 9. März 2006 (GVBl. S. 224).
- Source: https://www.berlin.de/wahlen/wahlen/berliner-wahlen-2023/allgemeine-informationen/rechtsgrundlagen_2023_final.pdf
  (statute from page 7 on, LWO from page 16 on), retrieved 2026-12-30
- In force: from 2006-03-09 to 2025-04-29.

Both texts were read on 2026-12-30 as they stood on 16 December 2022, for the repeated
election of 2023. The file is recorded in `wahlwerk-data/laws/de/be/lwahlg.2006/source.toml`.
The day in 2006 is that of the new publication of the LWO. The day the rule of Sec. 73 (6) LWO
itself came into force was not read; it came with the Achte Verordnung vom 28. Februar 2006
(GVBl. S. 216).

One law object covers the elections of 2006, 2011, 2016, 2021 and 2023. The texts as they stood
in 2006, 2011 and 2016 were not read. For each of these elections the final report prints the
whole calculation, and the run gives the same numbers in every table.

The election of 2001 is not covered. Its report (Tab. 4.5) divides the seats of a party among
the Bezirke in another way: the Wahlkreis seats come off first, with the votes they are worth.
The seats per party of 2001 come out right under this law all the same.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 7 (2) | The Abgeordnetenhaus has at least 130 members, 78 of them elected in Wahlkreise. | `SetChamberSize(seats=130)` | 2026-12-30 |
| count | Sec. 16 | The Erststimmen are counted per Wahlkreis and candidate. | `SumVotes` | 2026-12-30 |
| count | Sec. 17 (1) S. 1 | The valid votes for the Bezirkslisten or the Landesliste of a party are added up. | `SumVotes` | 2026-12-30 |
| count | Sec. 18 | The 5 % are those of all Zweitstimmen cast. | `SumCastVotes` | 2026-12-30 |
| qualify | Sec. 16 | The candidate with the most Erststimmen wins the Wahlkreis, a tie is decided by lot. | `ElectOnePerUnit` | 2026-12-30 |
| qualify | Sec. 18, Sec. 73 (3) LWO | A party takes part with 5 % of the Zweitstimmen cast or with one Wahlkreis seat. | `ApplyThreshold(counts_invalid=True, number_unit_seats=1)` | 2026-12-30 |
| allocate | Sec. 17 (1) S. 2 | Seats won outside the division are taken off the 130. | `SetSeatsToApportion` | 2026-12-30 |
| allocate | Sec. 17 (2) | Seats go to the parties by Hare/Niemeyer, a tie is decided by lot. | `ApportionSeats(compute_largest_remainder)` | 2026-12-30 |
| allocate | Sec. 17 (3) | A party with Bezirkslisten divides its seats among them by the same method. | `ApportionToLists(keeps_held=False)` | 2026-12-30 |
| allocate | Sec. 17 (4), 19 (1) | Wahlkreis seats are deducted from the Landesliste, or from the Bezirksliste of their Bezirk. What exceeds it stays with the party. | `DeductUnitSeatsPerList` | 2026-12-30 |
| allocate | Sec. 19 (2), Sec. 73 (6) d) LWO | Überhang raises the number of seats once: the seats of the party with their Überhang, divided by its Zweitstimmen and multiplied by those of all parties. If several parties have Überhang, the highest number counts. | `RaiseInProportion` | 2026-12-30 |
| allocate | Sec. 17 (3), 19 (1), Sec. 73 (6) d) LWO | In the raised chamber no list loses a seat it had. | `ApportionToLists(keeps_held=True)` | 2026-12-30 |
| form | Sec. 16 to 19 | No provision of its own: the results of the above are put together. | `FormChamber` | 2026-12-30 |

## Readings

- Sec. 73 (6) d) LWO rounds up fractions "über 0,5". A fraction of exactly one half is
  therefore rounded down.
- Sec. 73 (6) d) LWO passes over a Bezirksliste as far as it has Überhang. The run takes such a
  list out with its votes and its seats, and repeats the division for the others until no list
  gets less than it holds. This is how the Verfassungsgerichtshof read the rule
  (VerfGH 168/06, decision of 19 February 2007, no. 39 to 44,
  https://www.wahlrecht.de/wahlpruefung/20070219168.htm, read on 2026-12-30), and how the
  reports of 2011 and 2016 calculate (Tab. 4.6, note 1). A list without Überhang that would
  lose a seat is treated in the same way.
- Because Wahlkreis seats count against the list of one Bezirk only, a party can have Überhang
  in one Bezirk and seats from the list in another. In 2023 the CDU had ten and four.
- If the raised number of seats, after rounding down, gave a party less than it holds, the run
  stops with an error. The text does not say what happens then. It has not occurred.

## Not modelled

- Sec. 17 (4): a list with fewer names than seats leaves the seat empty.
- A tie between two Bezirkslisten of one party, which Sec. 73 LWO also decides by lot. The run
  stops, because a lot between lists cannot be recorded yet.

## Elections it is tested against

The elections of 2006, 2011, 2016, 2021 and 2023 come out as published
(`tests/golden/de/be/test_abgeordnetenhaus.py`): the seats per party, those of each party in
each Bezirk, the Überhangmandate and the Ausgleichsmandate.
