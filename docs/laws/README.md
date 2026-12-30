# Laws

One page per law version, sorted by country and its part: the Land in Germany, with `bund`
for the whole country, and `union` for the United Kingdom as a whole. The
page lies where its id says: `de.st.lwg.2021` is `de/st/lwg.2021.md`. The `Law` object in
the code, in `systems/de/st/lwg.py`, has the same id.

## Template

```markdown
# <id>: <title>

- Governs: <body>
- Text: <version and last amendment>
- Source: <URL>, retrieved <date>
- In force: <from> to <until>

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |

## Not modelled
## Elections it is tested against
```

"Text read" is yes with a date, or no. A row with no is unverified.

## Pages

| Law | Body | State |
| --- | --- | --- |
| [de.st.lwg.2021](de/st/lwg.2021.md) | Landtag of Sachsen-Anhalt | Built, two elections reproduced. Text read on 2026-12-30. |
| [de.st.lwg.2021.sec40](de/st/lwg.2021.sec40.md) | Landtag of Sachsen-Anhalt, who follows a member who leaves, until 20 February 2025 | Built, five changes reproduced. Text read on 2026-12-30. |
| [de.st.lwg.2025.sec40](de/st/lwg.2025.sec40.md) | The same, since 21 February 2025 | Built, three changes reproduced. Text read on 2026-12-30. |
| [de.st.lwg.2021.sec43](de/st/lwg.2021.sec43.md) | Landtag of Sachsen-Anhalt, by-elections | Built, no by-election on record. Text read on 2026-12-30. |
| [de.mv.lkwg.2011](de/mv/lkwg.2011.md) | Landtag of Mecklenburg-Vorpommern | Built, four elections reproduced. Text read on 2026-12-30; the versions for 2011 and 2016 not. |
| [de.st.verf.2020.art65](de/st/verf.2020.art65.md) | Landtag of Sachsen-Anhalt, election of the Ministerpräsident | Built, two votes reproduced; the third ballot has no vote on record. Text read on 2026-12-30. |
| [de.st.verf.2020.art43](de/st/verf.2020.art43.md) | Landtag of Sachsen-Anhalt, when its term ends | Built, one term reproduced. Text read on 2026-12-30. |
| [de.st.verf.2020.art47](de/st/verf.2020.art47.md) | Landtag of Sachsen-Anhalt, who forms a Fraktion and who joins | Built, the Fraktionen of the 8th Landtag reproduced. Text read on 2026-12-30. |
| [de.st.verf.2020.art51](de/st/verf.2020.art51.md) | Landtag of Sachsen-Anhalt, a motion | Built, one vote reproduced. Text read on 2026-12-30. |
| [de.st.verf.2020.art78](de/st/verf.2020.art78.md) | Landtag of Sachsen-Anhalt, a change of the Verfassung | Built, one vote reproduced. Text read on 2026-12-30. |
| [de.be.lwahlg.1990](de/be/lwahlg.1990.md) | Abgeordnetenhaus von Berlin, 1990 | Built, one election reproduced down to the Bezirke. Threshold and division read in the bills on 2026-12-30, the rest taken from the final report. |
| [de.be.lwahlg.1995](de/be/lwahlg.1995.md) | Abgeordnetenhaus von Berlin, 1995 | Built, one election reproduced down to the Bezirke. Text not found; taken from the final report. Dates unverified. |
| [de.be.lwahlg.1999](de/be/lwahlg.1999.md) | Abgeordnetenhaus von Berlin, 1999 to 2006 | Built, two elections reproduced down to the Bezirke, 2001 as corrected by the court. Read in part, in the decision VerfGH 175/01, on 2026-12-30. |
| [de.be.lwahlg.2006](de/be/lwahlg.2006.md) | Abgeordnetenhaus von Berlin, 2006 to 2025 | Built, five elections reproduced down to the Bezirke. Text read on 2026-12-30 as of 2022; the versions for 2006 to 2016 not. |
| [de.be.lwahlg.2025](de/be/lwahlg.2025.md) | Abgeordnetenhaus von Berlin, since 30 April 2025 | Built, one election reproduced. Text read on 2026-12-30; the size of the raised chamber is disputed. |
| [uk.union.rpa.2010](uk/union/rpa.2010.md) | House of Commons, since the constituencies of 2010 | Built, five elections reproduced. Text read on 2026-12-30; the Orders in Council that describe the constituencies not. |
| [de.bund.gg.1949.art63](de/bund/gg.1949.art63.md) | Deutscher Bundestag, election of the Bundeskanzler | Built, 24 elections reproduced; the ballot of Art. 63 (4) is not modelled. Text read on 2026-12-30. |
| [de.bund.gg.1949.art67](de/bund/gg.1949.art67.md) | Deutscher Bundestag, constructive vote of no confidence | Built, two votes reproduced. Text read on 2026-12-30. |
| [de.bund.wahlg.1949](de/bund/wahlg.1949.md) | Deutscher Bundestag, the election of 1949 | Built, one election reproduced in every Land. Taken from text recognition of the gazette; not read against the scan by a person. Last day unverified. |
| [de.bund.wahlg.1953](de/bund/wahlg.1953.md) | Deutscher Bundestag, the election of 1953 | Built, one election reproduced in every Land. Taken from text recognition of the gazette; not read against the scan by a person. |
| [de.bund.bwahlg.1956](de/bund/bwahlg.1956.md) | Deutscher Bundestag, 1957 to 1964 | Built, two elections reproduced in every Land. Taken from text recognition of the gazette. First day unverified. |
| [de.bund.bwahlg.1964](de/bund/bwahlg.1964.md) | Deutscher Bundestag, 1964 to 1985 | Built, six elections reproduced in every Land. Taken from text recognition of the gazette; the amending laws of those years not all read. |
| [de.bund.bwahlg.1985](de/bund/bwahlg.1985.md) | Deutscher Bundestag, 1985 to 1990 | Built, one election reproduced in every Land. Taken from text recognition of the gazette. |
| [de.bund.bwahlg.1990](de/bund/bwahlg.1990.md) | Deutscher Bundestag, the election of 1990 | Built, one election reproduced in every Land. Taken from text recognition of the gazette. |
| [de.bund.bwahlg.1993](de/bund/bwahlg.1993.md) | Deutscher Bundestag, 1993 to 1998 | Built, two elections reproduced in every Land. Taken from text recognition of the gazette. |
| [de.bund.bwahlg.1998](de/bund/bwahlg.1998.md) | Deutscher Bundestag, 1998 to 2008 | Built, two elections reproduced in every Land. Taken from text recognition of the gazette. |
| [de.bund.bwahlg.2008](de/bund/bwahlg.2008.md) | Deutscher Bundestag, 2008 to 2011 | Built, one election reproduced in every Land. The change of 2008 read on 2026-12-30, the rest taken from text recognition. Last day unverified. |
| [de.bund.bwahlg.2013](de/bund/bwahlg.2013.md) | Deutscher Bundestag, 2013 to 2020 | Built, two elections reproduced in every Land. Sec. 6 read on 2026-12-31, the rest taken from text recognition. |
| [de.bund.bwahlg.2020](de/bund/bwahlg.2020.md) | Deutscher Bundestag, 2020 to 2023 | Built, the election of 2021 reproduced in every Land, as held and after the repeat of 2024. The change of Sec. 6 read on 2026-12-31. |
| [de.bund.bwahlg.2024](de/bund/bwahlg.2024.md) | Deutscher Bundestag, since 30 July 2024 | Built, one election reproduced in every Land. Text read on 2026-12-30; changes after 7 March 2024 not checked. |
| de.st.lwg.2016 | Landtag of Sachsen-Anhalt | Note in `.github-private/notes/laws/`, no code. |
| de.mv.lwg.1994 | Landtag of Mecklenburg-Vorpommern | Note in `.github-private/notes/laws/`, text missing. |

## Cited, not built

| Law id | Short name | Title | Version cited | Source |
| --- | --- | --- | --- | --- |
| de.bund.gg | GG | Grundgesetz für die Bundesrepublik Deutschland | the version in force on the day of what is cited | https://www.gesetze-im-internet.de/gg/ |
| de.mv.verf.2025 | Verf. M-V | Verfassung des Landes Mecklenburg-Vorpommern | Stand: Siebte Änderung, in Kraft am 21. Februar 2025 | file recorded in wahlwerk-data, address not on record |
| de.st.golt.2021 | GO.LT | Geschäftsordnung des Landtages von Sachsen-Anhalt | vom 6. Juli 2021 (Drs. 8/15), zuletzt geändert am 21. April 2023 (GVBl. LSA S. 208), printed as Drs. 8/2558 | https://www.landtag.sachsen-anhalt.de/fileadmin/files/drs/wp8/drs/d2558vun.pdf |
| de.st.golt.2026 | GO.LT | Geschäftsordnung des Landtages von Sachsen-Anhalt | vom 6. Oktober 2026 (Drs. 9/17), zuletzt geändert am 6. Oktober 2026 (Drs. 9/18), printed as Drs. 9/48 | https://padoka.landtag.sachsen-anhalt.de/files/drs/wp9/drs/d0048vun.pdf |
| de.bund.gobt | GO-BT | Geschäftsordnung des Deutschen Bundestages | the version in force on the day of what is cited | https://www.gesetze-im-internet.de/btgo_1980/ |

## The text of a law

- The page links the official text. The file itself (the PDF as published) is kept in
  wahlwerk-data as `laws/<country>/<land>/<law and version>/as_found/`, with its URL, the day it was retrieved
  and its checksum in `source.toml`. The layout is in `wahlwerk-data/laws/README.md`.
- A text that exists only as a scan is read by a person against the scan. Text
  recognition may help to search it, but a provision row is marked as read only after
  the scan itself was read.

How laws are cited is in `../references.md`.
