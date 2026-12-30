# de.st.lwg.2021.sec43: Wahlgesetz des Landes Sachsen-Anhalt (LWG), Sec. 43

- Governs: `de.st.landtag`, matter `by-election`
- Text: LWG in der Fassung der Bekanntmachung vom 18. Februar 2010 (GVBl. LSA S. 80),
  zuletzt geändert durch Artikel 2 des Gesetzes vom 19. März 2021 (GVBl. LSA S. 98).
- Source: https://www.landtag.sachsen-anhalt.de/fileadmin/Downloads/Rechtsgrundlagen/Gesetze_8.WP/2021_Wahlgesetz_LWG.pdf
- In force: the first day is not on record.

Sec. 43 was read on 2026-12-30 in the version named above and in the one last amended on
7 February 2025 (GVBl. LSA S. 316), from the files kept in
`wahlwerk-data/laws/de/st/lwg.2021/as_found/`. The wording is the same, so one law object
governs both. Sec. 45 was read on the same day in the later version only.

When a by-election is due is decided when the member leaves, by Sec. 43 (1) in
[de.st.lwg.2021.sec40](lwg.2021.sec40.md). This law is the vote itself.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| count | Sec. 45 (2) | The rules of the election hold for a by-election too. | `SumVotes` | 2026-12-30 |
| qualify | Sec. 43 (2) | Elected is who has the most Erststimmen. A tie is decided by lot. | `ElectOnePerUnit` | 2026-12-30 |
| succession | Sec. 43 (1) | The vote is held in the Wahlkreis of the seat. | `FillByElection` | 2026-12-30 |
| succession | Sec. 43 (3) | The seats are not divided again under Sec. 35. | `FillByElection` changes no other seat | 2026-12-30 |

## Not modelled

- Sec. 43 (3), the exception: if by-elections in more than three Wahlkreise are held
  together with Nachwahlen, the seats are divided again.
- Sec. 43 (1): a by-election because the winner declines the election or died before it.
- Sec. 44: the seat of a member of a banned party.
- Sec. 45 (1): who sets the day.

## Tested against

Invented votes only (`tests/systems/de/st/test_lwg_sec43.py`). No by-election to the Landtag is on
record in the archive.
