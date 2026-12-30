# de.be.lwahlg.1995: Landeswahlgesetz (LWahlG) of Berlin, 1995

- Governs: `de.be.abgeordnetenhaus`
- Text: Gesetz über die Wahlen zum Abgeordnetenhaus und zu den Bezirksverordnetenversammlungen
  vom 25. September 1987 (GVBl. S. 2370) as it stood on 22 October 1995; Landeswahlordnung (LWO)
  as changed on 25 September 1990 (GVBl. S. 2079).
- Source: https://www.wahlrecht.de/wahlpruefung/20030321.htm (VerfGH 175/01 of 21 March 2003,
  which describes the law as it stood in 2001), retrieved 2026-12-30
- In force: 1995-07-03 to 1999-01-31, both days unverified. The first is the date of the last act
  that changed the law before the election, the second the day before the LWO was changed.

The text of this version was not found. The gazette of those years is not online, and the bills
could not be fetched. Read on 2026-12-30: the Verfassung von Berlin of 1950 (VvB,
https://www.verfassungen.de/be/verf50.htm), which held until 29 November 1995, the bill of 1990
for Sec. 17, and the decision of the Verfassungsgerichtshof. The rest is taken from the final
report (`landeswahlleiter_ah_bvv_4j-95_bea.pdf`, pages 62 to 64, at
https://www.berlin.de/wahlen/historie/berliner-wahlen/ergebnisberichte), which
prints the whole calculation. A row below with "report" or "court" is a rule that the report
applies or the court describes, and whose text was not read.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Art. 25 (2) VvB | The Abgeordnetenhaus has at least 150 members (act of 2 April 1992, GVBl. S. 111, from the next election on). 90 of them are elected in Wahlkreise (report). | `SetChamberSize(seats=150)` | 2026-12-30 |
| count | Sec. 16 | The Erststimmen are counted per Wahlkreis and candidate. | `SumVotes` | no |
| count | Sec. 17 (1) S. 1 | The votes for the lists of a party are added up. | `SumVotes` | no, report |
| count | Sec. 18 | The 5 % are those of all Zweitstimmen cast. | `SumCastVotes` | no, report |
| qualify | Sec. 16 | The candidate with the most Erststimmen wins the Wahlkreis. | `ElectOnePerUnit` | no |
| qualify | Sec. 18, Art. 26 (2) VvB | A party takes part with 5 % of the votes cast in Berlin or with one Wahlkreis seat. | `ApplyThreshold(counts_invalid=True, number_unit_seats=1)` | 2026-12-30, the VvB only |
| allocate | Sec. 17 (1) S. 2 | Seats won outside the division are taken off the seats. | `SetSeatsToApportion` | no |
| allocate | Sec. 17 (2) | Seats go to the parties by Hare/Niemeyer. | `ApportionSeats(compute_largest_remainder)` | 2026-12-30, Drucksache 11/1033 |
| allocate | Sec. 17 (3) | A Landesliste gets all seats of its party, Bezirkslisten divide them by the same method. | `ApportionToLists(keeps_held=False)` | 2026-12-30, Drucksache 11/1033 |
| allocate | Sec. 17 (4), 19 (1) | Wahlkreis seats count against the list of their Bezirk. What exceeds it stays with the party. | `DeductUnitSeatsPerList` | no, court |
| allocate | Sec. 19 (2) | Überhang raises the number of seats once, to the size at which it is covered. The LWO sets the details. | `RaiseInProportion` | no, court |
| allocate | Sec. 73 (6) LWO | The seats a party gains go to its Bezirkslisten by the votes they have left after the Wahlkreis seats. | `RaiseListsByVotesLeft` | no, report (Tab. 1.8.4) |
| form | Sec. 16 to 19 | No provision of its own: the results of the above are put together. | `FormChamber` | no |

## Readings

- The report divides by the votes left, a rule that came into the LWO only in 1999. It divides
  all seats of a party that are not Wahlkreis seats anew. The run gives only the gained seats and
  leaves the others where they were, as the court read the rule in 2003. In 1995 both ways give
  the same seats in every Bezirk.
- The step is the one of [de.be.lwahlg.1999](lwahlg.1999.md), where the rule is explained.
- No party stood between 5 % of the votes cast and 5 % of the valid ones, so the election does
  not show which of the two counted.

## Not modelled

- A list with fewer names than seats.
- A tie between two Bezirkslisten of one party. The run stops.

## Elections it is tested against

The election of 22 October 1995 comes out as published
(`tests/golden/de/be/test_abgeordnetenhaus.py`): the seats per party, those of each party in each
of the 23 Bezirke, the Überhangmandate and the Ausgleichsmandate.
