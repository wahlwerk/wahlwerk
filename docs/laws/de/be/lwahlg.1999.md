# de.be.lwahlg.1999: Landeswahlgesetz (LWahlG) of Berlin, 1999 to 2006

- Governs: `de.be.abgeordnetenhaus`
- Text: Gesetz über die Wahlen zum Abgeordnetenhaus und zu den Bezirksverordnetenversammlungen
  vom 25. September 1987 (GVBl. S. 2370) as it stood in 1999 and 2001; Landeswahlordnung (LWO)
  with the Sechste Verordnung of 1 February 1999 (GVBl. S. 64).
- Source: https://www.wahlrecht.de/wahlpruefung/20030321.htm (VerfGH 175/01 of 21 March 2003),
  retrieved 2026-12-30
- In force: 1999-02-01 to 2006-03-08. The first day is the date of the Sechste Verordnung; the
  day it came into force was not read. The last is the day before the LWO was published anew.

The text of this version was not found as a whole. Read on 2026-12-30: the decision of the
Verfassungsgerichtshof, which quotes the rule on the lists in full and describes Sec. 7, 17 and 19,
and the Verfassung von Berlin of 1995 (VvB, https://www.verfassungen.de/be/verf95.htm). The
decision is recorded in `wahlwerk-data/laws/de/be/lwahlg.1999/source.toml`. The rest is taken
from the final reports (`landeswahlleiterbericht_ah1999.pdf`, pages 113 to 117, and
`landeswahlleiterbericht_ah2001.pdf`, pages 97 to 100, at
https://www.berlin.de/wahlen/historie/berliner-wahlen/ergebnisberichte). A row
below with "report" or "court" is a rule that a report applies or the court describes, and
whose text was not read. The law was changed twice in July 2001 (GVBl. S. 219 and S. 260); what
these acts changed was not read either.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 7 (2), Art. 38 (2) VvB | The Abgeordnetenhaus has at least 130 members. 78 of them are elected in Wahlkreise (Sec. 9 (1), report). | `SetChamberSize(seats=130)` | 2026-12-30, the VvB only |
| count | Sec. 16 | The Erststimmen are counted per Wahlkreis and candidate. | `SumVotes` | no |
| count | Sec. 17 (1) S. 1 | The votes for the lists of a party are added up. | `SumVotes` | no, report |
| count | Sec. 18 | The 5 % are those of all Zweitstimmen cast. | `SumCastVotes` | no, report |
| qualify | Sec. 16 | The candidate with the most Erststimmen wins the Wahlkreis. | `ElectOnePerUnit` | no |
| qualify | Sec. 18, Art. 39 (2) VvB | A party takes part with 5 % of the votes cast in Berlin or with one Wahlkreis seat. | `ApplyThreshold(counts_invalid=True, number_unit_seats=1)` | 2026-12-30, the VvB only |
| allocate | Sec. 17 (1) S. 2 | Seats won outside the division are taken off the seats. | `SetSeatsToApportion` | no |
| allocate | Sec. 17 (2) | Seats go to the parties by Hare/Niemeyer. | `ApportionSeats(compute_largest_remainder)` | 2026-12-30, Drucksache 11/1033 |
| allocate | Sec. 17 (3) | A Landesliste gets all seats of its party, Bezirkslisten divide them by the same method. | `ApportionToLists(keeps_held=False)` | 2026-12-30, Drucksache 11/1033 |
| allocate | Sec. 17 (4), 19 (1) | Wahlkreis seats count against the list of their Bezirk. What exceeds it stays with the party. | `DeductUnitSeatsPerList` | no, court |
| allocate | Sec. 19 (2) | Überhang raises the number of seats once, to the size at which it is covered. The LWO sets the details. | `RaiseInProportion` | no, court |
| allocate | Sec. 73 (6) d) S. 6 LWO | The seats a party gains go to its Bezirkslisten by their Zweitstimmen, less those its Wahlkreis seats are worth at the average of the party. | `RaiseListsByVotesLeft` | 2026-12-30, quoted by the court |
| form | Sec. 16 to 19 | No provision of its own: the results of the above are put together. | `FormChamber` | no |

## Readings

- In 2001 the Landeswahlausschuss read Sec. 73 (6) d) S. 6 LWO as a new division of all seats of
  a party. The CDU's list in Treptow-Köpenick then had one seat less than before the raise. The
  Verfassungsgerichtshof held in 2003 that the law does not cover this: the first division stays,
  and the rule only says where the additional seats go. The run follows the court.
- The order, as the court walks it: the votes left are divided by Hare/Niemeyer. A list gets a
  seat for its whole number, and then for its fraction, only if it has more seats with it than
  before.
- The court decided on the CDU alone. The one seat it gained goes to Steglitz-Zehlendorf, as in
  the report. Treptow-Köpenick keeps its two seats, where the report has one, and
  Tempelhof-Schöneberg its four, where the report has five. The golden test names both rows.
- In 1999 both ways give the same seats in every Bezirk.

## Not modelled

- A list with fewer names than seats.
- A tie between two Bezirkslisten of one party. The run stops.

## Elections it is tested against

The election of 10 October 1999 comes out as published, and the one of 21 October 2001 as
published with the correction of the court (`tests/golden/de/be/test_abgeordnetenhaus.py`): the
seats per party, those of each party in each Bezirk, the Überhangmandate and the
Ausgleichsmandate.
