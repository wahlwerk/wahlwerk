# References

Four kinds of source, each cited in its own way.

| Kind | Where it is recorded | How it is cited |
| --- | --- | --- |
| Literature (books, papers) | `docs/references.bib`, an export from Zotero | By its key, `Pukelsheim.ProportionalRepresentationApportionment.2017`. |
| Laws and court decisions | The law's page in `docs/laws/` | By hand, provision and short name: `Sec. 35 (8) LWG LSA`. |
| Data (results, recorded votes) | The `[source]` of the bundle in wahlwerk-data | Under the result it fed, with the attribution the publisher asks for. |
| Other tools (programs and the papers on them) | `docs/tools.bib` | By its key, from [the landscape page](landscape.md). |

## Literature

- `references.bib` is the export of the project's own Zotero collection, with Zotero's
  citation keys. It is replaced whole by a new export and never edited by hand; a
  correction is made in Zotero.
- The collection holds only works wahlwerk cites. It shares nothing with any other
  project.
- The export carries no attached files, abstracts or notes.
- A formula in `calc` cites the work it follows and the equation or page.

## Laws

A law is never a BibTeX entry. It changes by amendment, and what matters is the
version and the provision, which a bibliography cannot hold.

- **The version is the law id.** `de.st.lwg.2021` names one version of one law. Its
  page gives the full title, the version with its gazette reference, the URL of the
  text and the day it was retrieved.
- **A citation is a law id and a provision.** In text and in code it is written in the
  form of its own system, in English prose: `Sec. 35 (8) LWG LSA`, `Art. 63 (2) GG`,
  `Sec. 32 S. 2 LWG LSA` for a sentence. German text uses `§ 35 Abs. 8 LWG LSA`.
  A British statute is cited by section, or by schedule and rule: `s. 1 (1) PCA 1986`,
  `Sch. 1 r. 49 RPA 1983`.
- **A law that is cited but not built** has a row in the table of cited laws in
  `docs/laws/README.md`, with its short name, its version and its URL.
- **A court decision** is written by hand where it is used: court, date, file number
  and, if it has one, the place in the official collection.

## Data

Every bundle records publisher, title, URL, licence, attribution, the day it was
retrieved and the checksum of the published file.

## Other tools

`tools.bib` holds the programs named in [landscape.md](landscape.md) and the papers that
describe them. It is written by hand and is apart from `references.bib`, which is replaced
whole by each export from Zotero. A program is cited with its version or the day it was read.
