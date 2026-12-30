# de.be.lwahlg.2025: Landeswahlgesetz (LWahlG) of Berlin, since 30 April 2025

- Governs: `de.be.abgeordnetenhaus`
- Text: Gesetz über die Wahlen zum Abgeordnetenhaus und zu den Bezirksverordnetenversammlungen
  vom 25. September 1987 (GVBl. S. 2370), zuletzt geändert durch Artikel 1 des Gesetzes vom
  17. April 2025 (GVBl. S. 210).
- Source: https://gesetze.berlin.de/perma?d=jlr-NNLBE000049D9, retrieved 2026-12-30
- In force: from 2025-04-30.

The statute was read on 2026-12-30 in the version named above, and the note of the
Landeswahlamt on how it divides the seats, as of 7 January 2026
(https://www.berlin.de/wahlen/organisation/landeswahlleitung/information---sitzverteilung-agh-und-bt.pdf).
Both are recorded in `wahlwerk-data/laws/de/be/lwahlg.2025/source.toml`.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 7 (2) | The Abgeordnetenhaus has at least 130 members, 78 of them elected in Wahlkreise. | `SetChamberSize(seats=130)` | 2026-12-30 |
| count | Sec. 16 | The Erststimmen are counted per Wahlkreis and candidate. | `SumVotes` | 2026-12-30 |
| count | Sec. 17 (1) S. 1 | The valid votes for the Bezirkslisten or the Landesliste of a party are added up. | `SumVotes` | 2026-12-30 |
| qualify | Sec. 16 | The candidate with the most Erststimmen wins the Wahlkreis, a tie is decided by lot. | `ElectOnePerUnit` | 2026-12-30 |
| qualify | Sec. 18 | A party takes part with 5 % of the valid Zweitstimmen or with one Wahlkreis seat. | `ApplyThreshold(number_unit_seats=1)` | 2026-12-30 |
| allocate | Sec. 17 (1) S. 2 | Seats won outside the division are taken off the 130. | `SetSeatsToApportion` | 2026-12-30 |
| allocate | Sec. 17 (2) | Seats go to the parties by Hare/Niemeyer, a tie is decided by lot. | `ApportionSeats(compute_largest_remainder)` | 2026-12-30 |
| allocate | Sec. 17 (3) | A party with Bezirkslisten divides its seats among them by the same method. | `ApportionToLists(keeps_held=False)` | 2026-12-30 |
| allocate | Sec. 17 (4), 19 (1) | Wahlkreis seats are deducted from the Landesliste, or from the Bezirksliste of their Bezirk. What exceeds it stays with the party. | `DeductUnitSeatsPerList` | 2026-12-30 |
| allocate | Sec. 19 (2) | With Überhang the number of seats rises by as many as are needed for the proportion of the Zweitstimmen. The statute gives no formula. | `RaiseInProportion` | 2026-12-30 |
| allocate | Sec. 17 (3), 19 (1) | In the raised chamber no list loses a seat it had. | `ApportionToLists(keeps_held=True)` | 2026-12-30 |
| form | Sec. 16 to 19 | No provision of its own: the results of the above are put together. | `FormChamber` | 2026-12-30 |

## What changed against [de.be.lwahlg.2006](lwahlg.2006.md)

- Sec. 18: the 5 % are now those of the valid Zweitstimmen.
- Sec. 19 (2) leaves the details to the Landeswahlordnung. Until 2025 its Sec. 73 (6) had the
  formula. The new LWO of 2 September 2025 (GVBl. S. 442) is reported to have none
  (https://www.wahlrecht.de/news/2026/abgeordnetenhauswahl-berlin-2026.html); that text was not
  read here, so this is unverified.

## Readings

**How large the Abgeordnetenhaus has to become is disputed.** The run follows the
Landeswahlamt. Its note of January 2026 gives the formula of the old LWO: the seats of the
party, times the Zweitstimmen of all, divided by those of the party. It then divides the new
number of seats again, first among the parties and then among the lists. For 2026 this gives
153 seats, the number the Landeswahlausschuss determined on 12 October 2026. Other ways to
read Sec. 19 (2) give other sizes and are argued in public. They are not on record here.

The note speaks of the party with the most seats, the old LWO of the highest number that any
party with Überhang asks for. The run takes the highest number.

The other readings are those of [de.be.lwahlg.2006](lwahlg.2006.md).

## Not modelled

- Sec. 17 (4): a list with fewer names than seats leaves the seat empty.
- A tie between two Bezirkslisten of one party. The run stops.

## Elections it is tested against

The election of 2026 comes out as published, seat for seat per party
(`tests/golden/de/be/test_abgeordnetenhaus.py`). A published division among the Bezirkslisten
was not at hand, so that part is not compared.
