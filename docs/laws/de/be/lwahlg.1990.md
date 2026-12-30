# de.be.lwahlg.1990: Landeswahlgesetz (LWahlG) of Berlin, 1990

- Governs: `de.be.abgeordnetenhaus`
- Text: Gesetz über die Wahlen zum Abgeordnetenhaus und zu den Bezirksverordnetenversammlungen
  vom 25. September 1987 (GVBl. S. 2370), changed by the acts of 3 September 1990 (GVBl. S. 1881)
  and of 6 October 1990 (GVBl. S. 2140); Landeswahlordnung (LWO) as changed on 25 September 1990
  (GVBl. S. 2079).
- Source: the bills behind the two acts, Drucksachen 11/1033, 11/1039, 11/1225 and 11/1226 of
  the Abgeordnetenhaus, https://pardok.parlament-berlin.de/starweb/adis/citat/VT/11/DruckSachen/d11-1226.pdf
  and the same address with the other numbers, retrieved 2026-12-30
- In force: from 1990-10-09. The last day, 1995-07-02, is not read; it is the day before the
  version of 1995 starts here.

The gazette itself was not at hand. Read on 2026-12-30: the four Drucksachen, and the Verfassung von
Berlin of 1950 (VvB) at https://www.verfassungen.de/be/verf50.htm. The files are recorded in
`wahlwerk-data/laws/de/be/lwahlg.1990/source.toml`. The rest is taken from the final report of
the Landeswahlleiter (`landeswahlleiter_bt_1990_bea.pdf`, pages 4 and 52 to 55, at
https://www.berlin.de/wahlen/historie/berliner-wahlen/ergebnisberichte), which
prints the whole calculation. A row below with "report" is a rule the report applies and
whose text was not read.

This was the first election in all of Berlin since 1946. Two things held for it alone: the
threshold in one half of the city, and 200 seats with 120 Wahlkreise, 71 in the west and 49 in
the east (Sec. 9 (1), Drucksache 11/1033).

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Art. 25 (2) VvB | The Abgeordnetenhaus has at least 200 members. | `SetChamberSize(seats=200)` | 2026-12-30 |
| count | Sec. 16 | The Erststimmen are counted per Wahlkreis and candidate. | `SumVotes` | no |
| count | Sec. 17 (1) S. 1 | The votes for the lists of a party are added up. | `SumVotes` | no, report |
| count | Sec. 32a (3) | The Zweitstimmen are also added up for the western and for the eastern Bezirke, the invalid ones included. | `SumVotes(level="stadthaelfte")`, `SumCastVotesPerUnit` | 2026-12-30, Drucksache 11/1226 |
| qualify | Sec. 16 | The candidate with the most Erststimmen wins the Wahlkreis. | `ElectOnePerUnit` | no |
| qualify | Sec. 32a (3) | In deviation from Sec. 18, a party takes part with 5 % of the Zweitstimmen cast in the western Bezirke or in the eastern ones, or with one Wahlkreis seat anywhere. | `ApplyThresholdPerPart` | 2026-12-30, Drucksache 11/1226 |
| allocate | Sec. 17 (1) S. 2 | Seats won outside the division are taken off the 200. | `SetSeatsToApportion` | no |
| allocate | Sec. 17 (2) | Seats go to the parties by Hare/Niemeyer: whole numbers first, then the largest fractions, a tie is decided by lot. | `ApportionSeats(compute_largest_remainder)` | 2026-12-30, Drucksache 11/1033 |
| allocate | Sec. 17 (3) | A Landesliste gets all seats of its party, Bezirkslisten divide them by the same method. | `ApportionToLists(keeps_held=False)` | 2026-12-30, Drucksache 11/1033 |
| allocate | Sec. 17 (4), 19 (1) | Wahlkreis seats count against the list of their Bezirk. What exceeds it stays with the party. | `DeductUnitSeatsPerList` | no, report |
| allocate | Sec. 19 (2) | Überhang raises the number of seats once, to the size at which it is covered. | `RaiseInProportion` | no, report |
| allocate | Sec. 73 LWO | In the raised chamber the calculated number of a Bezirksliste is at least the number of its Wahlkreis seats. | `RaiseListsFromUnitSeats` | no, report (page 53) |
| form | Sec. 16 to 19 | No provision of its own: the results of the above are put together. | `FormChamber` | no |

## Readings

- The threshold decided the election. In Berlin as a whole Grüne/AL had 4.95 % of the
  Zweitstimmen cast and Bündnis 90/Grüne 4.31 %. In its own half of the city the first had
  6.79 % and the second 9.69 %.
- A party is divided anew among its Bezirkslisten only if the raise gave it more seats than its
  lists held. The SPD got 76 seats, which its lists held already with their Überhang, and the
  report leaves its lists as they were.
- Under the rule of 2006 the CDU would have one seat more in Tiergarten and one less in
  Wilmersdorf than the report gives.

## Not modelled

- The list alliances of Sec. 32a. Each stands in the archive as one party.
- A list with fewer names than seats.
- A tie between two Bezirkslisten of one party. The run stops.

## Elections it is tested against

The election of 2 December 1990 comes out as published
(`tests/golden/de/be/test_abgeordnetenhaus.py`): the seats per party, those of each party in each
of the 23 Bezirke, the Überhangmandate and the Ausgleichsmandate. The published file of 1990 has
no Erststimmen. The winners of the Wahlkreise stand in `winners.csv` of the bundle, typed in
from the report, and the two steps that would find them are left out.
