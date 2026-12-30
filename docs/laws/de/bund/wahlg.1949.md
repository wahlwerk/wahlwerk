# de.bund.wahlg.1949: Wahlgesetz zum ersten Bundestag und zur ersten Bundesversammlung

- Governs: `de.bund.bundestag`
- Text: Wahlgesetz zum ersten Bundestag und zur ersten Bundesversammlung der Bundesrepublik
  Deutschland vom 15. Juni 1949 (BGBl. S. 21), geändert durch das Gesetz vom 5. August 1949
  (BGBl. S. 25).
- Source: https://media.offenegesetze.de/bgbl1/1949/bgbl1_1949_2.pdf and
  https://media.offenegesetze.de/bgbl1/1949/bgbl1_1949_3.pdf, retrieved 2026-12-30
- In force: 1949-08-05 to 1953-07-10. The first day is the day the changing law was issued,
  which is the version the election was held under; the law itself came into force with the
  Grundgesetz (Sec. 27). The last day is unverified: it is the day before the Wahlgesetz of
  8 July 1953 came into force.

Both gazettes are scans. The provisions were taken from their text recognition on 2026-12-30,
and the numbers of Sec. 8 (1) agree with a transcription (verfassungen.de) and with the table
of the Statistisches Amt des Vereinigten Wirtschaftsgebietes of 1 August 1949 (Statistische
Berichte VIII/5/1, p. 1), which was read on its page image. No row was read against the scan of
the gazette by a person yet, so every row says no. The files are recorded in
`wahlwerk-data/laws/de/bund/wahlg.1949/source.toml`.

The law of 5 August 1949 replaced Sec. 10 nine days before the election. Before it, the seats
of a Land with Überhang were divided once more on the larger number; after it they are not.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | Sec. 8 (1) | The Bundestag has at least 400 members. Each of the eleven Länder elects a number the law names, from 4 in Bremen to 109 in Nordrhein-Westfalen. | `SetChamberSizePerUnit` | no; text recognition of the gazette |
| count | Sec. 9, 13 | Every voter has one vote, for a candidate in the Wahlkreis. | `SumVotes` | no; text recognition of the gazette |
| count | Sec. 10 (1) | The votes of each party in the Land are added up. | `SumVotes(hierarchy="laender_1949")` | no; text recognition of the gazette |
| qualify | Sec. 9 | Elected is the candidate with the most votes. | `ElectOnePerUnit` | no; text recognition of the gazette |
| qualify | Sec. 10 (4), (5) | A party takes part in a Land with 5 % of the valid votes of that Land or with one Wahlkreis seat there. | `ApplyThresholdPerUnit(number_unit_seats=1)` | no; text recognition of the gazette |
| allocate | Sec. 10 (1) | In each Land the seats of winners who are attached to no list of the Land are taken off its number, and the rest is divided among the parties by their votes in the Land, by d'Hondt. | `ApportionSeatsPerUnit(compute_d_hondt)` | no; text recognition of the gazette |
| allocate | Sec. 10 (2), (3) | The Wahlkreis seats of a party in the Land are taken off its number there. Seats beyond it stay with the party, the Land has that many seats more, and nothing is divided again. | `DeductUnitSeatsPerList` | no; text recognition of the gazette |
| form | Sec. 9, 10 | No provision of its own: the results of the above are put together. | `FormChamber` | no; text recognition of the gazette |

## Readings

- The Länder are those of 1949. Baden, Württemberg-Baden and Württemberg-Hohenzollern became
  Baden-Württemberg in 1952, and the publisher gives the result for that one Land. The bundle
  has a second hierarchy, `laender_1949`, that puts each Wahlkreis in the Land it lay in, and
  the steps of this law name it.
- A winner is "attached to no list" (Sec. 10 (1)) when the bundle gives the option no party
  or when the party does not take part in the Land. Parties that were not admitted for the whole
  of a Land, such as the Notgemeinschaft in Württemberg-Baden, are in the bundle among the
  candidates of no party, as the publisher has them.
- A party below 5 % that won a Wahlkreis in the Land takes part there with all its votes.
- The eight members of Berlin (Sec. 26) had no vote and are no part of the run.

## Not modelled

- Sec. 8 (2): how many of the seats of a Land are Wahlkreise is a matter of the Land; the run
  takes the Wahlkreise of the bundle.
- A list with fewer names than seats, which needs the nominations.
- A tie. The run stops and asks for the lot.

## Elections it is tested against

The election of 14 August 1949 comes out as published (`tests/golden/de/bund/test_bundestag.py`): the seats of every party in
every Land and how many of them were won in a Wahlkreis, 402 seats in all. Two of them are
Überhang, one of the CDU in Baden and one of the SPD in Bremen. For Baden-Württemberg the
published file has one line, so the three Länder of the run are added up before they are
compared. Each of the three alone agrees with the provisional table of 15 August 1949
(Statistische Berichte VIII/5/2, p. 2: Baden 12, Württemberg-Baden 33, Württemberg-Hohenzollern
10), which is not part of the test.

In Wahlkreis Göppingen the publisher's file gives one sum for all candidates of no party,
which is larger than the votes of the winner. The maker writes it as the two groups it was
made of, after a volume of the Statistisches Landesamt of 1953; the bundle says so.
