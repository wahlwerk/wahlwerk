# Plan

Written on 2026-12-30 for the fresh start. The state before it is in `old/` beside
this repository and in `docs/check-2026-12-30.md`. Building started when the maintainer had
agreed to this page.

## The four principles

Every choice below is measured against these, in this order when they pull apart:
guided by the law, precise, understandable, flexible.

1. **Flexible.** A law is data, a reform is one changed step, and a new system is a
   new folder.
2. **Understandable.** Every concept and every law has a page, and every run can be
   read step by step from its trace.
3. **Precise.** Exact arithmetic, ties as results, official results reproduced seat
   for seat.
4. **Guided by the law.** Every step cites its provision, and the order of the steps
   is the order of the law.

## 1. What it does

wahlwerk turns a law into a protocol that can be run, and keeps every state of the run.
It is used by its maintainers in code and notebooks, and later by readers of the website.

| Feature | Done when |
| --- | --- |
| A run keeps every state from the tally to the chamber. | For any seat of a golden election, the trace names the steps, the provisions and the tally rows it rests on. |
| A run keeps every state from the chamber to a decision. | A recorded roll-call vote gives its official outcome, and its trace leads back to the election. |
| A law is data with a version. | The same votes run under two versions of a law, and the differing step is the only difference between the two law objects. |
| A reform is one changed step. | A law with one number changed runs against a real election in one call. |
| Every part works by itself. | `examples/parts.py` uses each one on numbers typed in by hand, without a law or an archive, and a test runs it. |
| Nothing fails silently. | Each error class in `wahlwerk.errors` has a test that provokes it, and ruff forbids bare and blind `except`. |
| Every concept and every law has a page. | A test fails when a public model class or a registered law has no page, or a step cites a provision the page does not list. |
| A second country needs no change to the core. | The change that adds it touches only `systems/<country>/`, data and docs. |

Not in this version: predictions and polls, a server, parameter sweeps.

Planned for after stage 6: biproportional methods, ballots that rank, approve or score, and
a page to set up an election in the browser. They come with the replacement of six other
tools, stages 7 to 10 (`docs/decisions/0012-replace-six-tools.md`).

## 2. What it is built on

| Area | Choice | Why |
| --- | --- | --- |
| Kind of program | A library of pure functions and data classes. Files are read and written only in `io`. | It is a scientific package, and nothing needs a server. |
| Repositories | Four (agreed 2026-12-30): `wahlwerk` (engine, docs, examples, drawings of a result), `wahlwerk-data` (bundles and the makers that build them), `wahlwerk-execute` (analyses and their figures), `wahlwerk-site`. | One developer kept six code repositories in step by hand, and their docs drifted apart. Data stays apart because of its size and its licences. |
| Numbers | `int` for counts and seats, `fractions.Fraction` for shares. `calc` also takes floats, decimals and arrays and makes them exact first. | A float must never decide a seat. |
| Data classes | Frozen dataclasses in the core. Validation happens once, where data enters. | In the old engine pydantic checked every tally row and took most of the loading time. |
| Tooling | uv, ruff, mypy in strict mode, pytest, hypothesis. | These are already in use. |
| References | Literature in `docs/references.bib`, the export of the project's own Zotero collection. Laws are cited by hand from their page (`docs/references.md`). | A law has versions and provisions, which a bibliography cannot hold, and the literature is a few dozen works at most. |
| Docs | Markdown in `docs/`, built later with Sphinx. | The pages have to exist before the build does. |

Open decisions, each for the maintainers:

- The licence. Every `LICENSE` file is GPL-3.0, and the old README said Apache-2.0.
- Whether pydantic comes back at the edges, for laws as JSON. Today the engine does not use it.

## The five design questions

Asked of the structure above, after ArjanCodes, "5 Software Design Concepts Every
(Vibe) Coder Needs to Know" (YouTube, 2026-12-04).

| Question | Answer in this design | Where it stops |
| --- | --- | --- |
| Coupling: what else changes when this changes? | Imports go downwards only. A step is handed its facts by the trace and never reads a file, a registry or another step. An amendment changes one file in `systems/` and one law page. | No plugin mechanism for countries. A country is a folder until a second one shows what a mechanism would need. |
| Cohesion: does everything here do one job? | One module per concept, the steps in three parts that do not import each other (`rules/election`, `rules/ballot`, `rules/membership`), one file per law with its versions side by side, formulas only in `calc`. | Concepts that always change together stay in one module. |
| Abstraction: what does this part need to know? | `calc` sees plain numbers. A step sees the names of the facts it reads and writes. Drawing sees a trace. Nothing below `systems/` sees a country. | No general type for a case that no law on the list has yet. |
| Encapsulation: which rules must always hold, and who enforces them? | Four places: the trace (it only grows, nothing reads an unwritten fact), the tally (totals add up, checked once when read), the chamber (every mandate once), the law (protocol checked when created, versions never overlap). | Plain records without a rule stay plain data. |
| Separation of concerns: can each kind of decision change alone? | Computing (`calc`, `rules`), storing (`io`), showing (`draw`, site) and the law itself (data in `systems/`) are apart. | No layer that only passes calls on. |

## 3. How it flows

```
bundle --read--> tally --law.protocol--> trace(election) --> chamber
chamber + motion + votes --law.protocol--> trace(division) --> decision --> event
event --> next state of the body (new chamber, vacant office, new election)
```

What goes wrong, and where it ends:

| Failure | Raised as | The message names |
| --- | --- | --- |
| A bundle file is missing, malformed or does not add up. | `InputError` | The file, the row and the column. |
| A law reads a fact no step writes. | `MissingFactError`, when the law is created | The step and the fact. |
| A step cannot work on its facts. | `StepError` | The step, the provision and the values. |
| A tie that only a lot settles, with no lot on record. | `UnresolvedTieError` | The tied options and where to record the draw. |

A run that raised leaves its trace up to the failing step, so the state before the
failure can be looked at.

## 4. How it looks

The package has no interface; the page of stage 10 belongs to the site. `wahlwerk.draw` draws a chamber, shares and disproportionality, in the style of the first ui
([drawing.md](drawing.md)), and the steps of a law. It has no dependencies. Figures with axes are made in
`wahlwerk-execute` with matplotlib, in the same inks and party colours.

## 5. What it stores

| Record | Fields | Comes from |
| --- | --- | --- |
| Tally row | unit, level, kind, section, channel, option, count | A bundle. |
| Option | option, party, kind (candidate, list, answer) | A bundle. |
| Unit tree | unit, level, parent, one file per hierarchy | A bundle. |
| Lot | what was tied, who won, the source | A bundle. |
| Law | id, body, title, text version, source, in force from and until, protocol | Code in `systems/`. |
| Trace entry | index, step, provision, reads, writes, reason if skipped | A run. |
| Mandate | id, holder, party, how won (unit or list), the unit | A run. |
| Chamber | body, date, mandates, caucuses | A run. |
| Motion | what is decided, the rule it is decided by | A bundle or code. |
| Division | one choice per mandate, or counts if the vote was secret | A bundle. |
| Decision | outcome, majority reached, quorum met | A run. |

The published file in `as_found/` is the raw data. Nothing writes to it.

Bundles have one layout (schema 5, `docs/bundle.md`):

```
wahlwerk-data/
  parties/<country>/
  elections/<country>/<land>/<body>/<day>/
                                election.toml, tally.csv, options.csv,
                                units/<hierarchy>.csv, official/, as_found/
  divisions/<country>/<land>/<body>/<day>-<slug>/
                                division.toml, ballots.csv or choices.csv
  terms/<country>/<land>/<body>/<day>/
                                term.toml, holders.csv, departures.csv, reserves.csv
  laws/<country>/<land>/<law and version>/
                                source.toml, as_found/
  makers/                       the code that builds a bundle
```

A folder follows the key of the body and the day of the election, not the year,
because a body can be elected twice in a year.

### Phases

A law runs in phases, and a step may stand only in the phases it belongs to: nothing
is apportioned before the counting is closed, and no vote is counted after the chamber
is formed. Each step type names its phases, a law lists its steps phase by phase, and
a step in a wrong phase is refused when the law is created. The trace records the
phase of every entry. The phases of an election are frame, count, qualify, allocate
and form (`docs/decisions/0011-phases.md`).

## 6. In which order

Each stage works on its own and ends with something that can be run.

| Stage | What it gives | How it is tested |
| --- | --- | --- |
| 1. Spine (built 2026-12-30) | Errors, trace, facts with declared types, the protocol check, `run`, `Law` and its registry. Ids for units, options and mandates come in stage 2 with the data that uses them. | `uv run python examples/toy_law.py` runs a toy law of three steps and prints every state. |
| 2. Data (built 2026-12-30) | Schema 5 (`docs/bundle.md`), a reader that raises with file and row, all twelve bundles in the new format. They were converted from the old bundles and compared count by count, not rebuilt from the published files; the old makers are ported when a bundle is next built from its source. | Every bundle loads with `read_bundle`, and its counts equal those of the old bundle. |
| 3. Tally to chamber (built 2026-12-30) | Phases, loops, the formulas the two laws need, the general steps, the laws of Sachsen-Anhalt 2021 and Mecklenburg-Vorpommern 2011. Built after it on the same day: the law of Berlin in the versions of 2006 and 2025, with lists per Bezirk. The versions of 1990, 1995 and 1999 followed. Also built on the same day: recorded lots, eight divisor methods, and the indices of `wahlwerk.calc.indices`. This stage is finished. | Sixteen elections come out as published, seat for seat (`tests/golden`), those of Berlin from 1990 to 2023 down to the Bezirk, and a step in a wrong phase is refused when the law is created. |
| 4. Chamber to decision (built 2026-12-30) | Built: the division with any options and several candidates, the decision, majorities of the members or of the votes cast, ballots in a loop, the lookup of a law by body, day and matter, and Art. 65 (1) and (2) of the Verfassung of Sachsen-Anhalt with the vote on ending the term and the third ballot, the quorum and the majority of a motion (Art. 51) and two thirds of the members (Art. 78), a member who leaves and the successor (Sec. 40 LWG LSA in two versions), and the timeline of a body. Also built: holders of mandates with placeholders, caucuses, and named votes added up per caucus. Also built: the record of a term in the archive, with the days a seat was vacant, and `LAWS.run_term`. Also built: who may form a caucus and who joins or leaves one (Art. 47), the end of the term (Art. 43), and by-elections (Sec. 43 LWG LSA). This stage is finished. | The elections of the Ministerpräsident of 16 September 2021 and of 8 December 2026 come out as recorded, ballot by ballot, and each trace leads back to the election that formed the Landtag. In the 8th Landtag all eight successors are the ones the Landeswahlleiterin named, its Fraktionen have the published sizes at the beginning and the end, and a vote by name of May 2026 leads back over all of them to the election of 2021. |
| 5. A second system (built 2026-12-30) | The House of Commons of the United Kingdom under the Representation of the People Act 1983: every seat is the seat of a constituency, and nothing is divided among parties. One general change went before it: a chamber can be formed from the seats of units alone ([chamber](concepts/chamber.md)). | Five general elections, 2010 to 2024, come out as published, constituency by constituency (`tests/golden/uk`). The change that adds the country touches only `systems/uk/`, data, docs and tests. |
| 6. Drawing and site (drawings built 2026-12-30) | Drawings from a trace, the site rebuilt on them. Open: the site. | The law page of the site shows the same steps as the trace. |
| 7. The small formulas (built 2026-12-30) | Four more quotas, the quota method, a minimum and a bonus, the contested garment rule, checks of a division, the Banzhaf index, the scores of party systems, diversity, the weight of a vote, a pie and bars of disproportionality. | apportionment, powerindex, electoral and poli-sci-kit are replaced: `tests/tools/test_tools.py` meets their numbers on the same input and names each difference. electoral is written in R and was not run; its published examples are worked out by hand. |
| 8. Seats in two directions (planned) | Biproportional apportionment by alternating scaling, the simpler methods voting compares it with, the entropy of a result, votes drawn at random around a real election, and the laws of Iceland and Norway. | An election of each country comes out as published, seat for seat, and a test meets the numbers of voting. |
| 9. Other ballots (planned) | A record for ballots that rank, approve or score, with its place in the archive. The transferable vote, runoffs, Condorcet, positional, approval and score methods, open lists, and the thresholds still missing. | With stages 7 and 8, votelib is replaced: the elections in its `tests/real` come out the same, each checked against the published result, and a test meets its numbers for every method. |
| 10. In the browser (planned) | A page of the site on which votes and a law are set up, methods compared and the result saved as a table. The engine itself runs in the page. | voting is replaced: what its web interface does can be done on the page, and the page shows the numbers of the engine. |

Stages 7 to 9 can be built in any order, and votelib is replaced in full when all three are
done. Stage 10 needs stages 6 and 8.

The riskiest part is the general model of facts in stage 1, because every later stage
stands on it. Stage 5 was the test of it. The facts held: a law without lists and without a
division of seats is four of the existing steps. One step had assumed that every chamber has
seats from lists, which is the general change named in the table.

## 7. Where it stands and what comes next

As of 2026-12-30, stages 1 to 5 and 7 are finished, and of stage 6 the drawings of a chamber and of a law.
The archive has 48 elections: ten of the Abgeordnetenhaus von Berlin, nine of the Landtag of
Mecklenburg-Vorpommern, two of the Landtag of Sachsen-Anhalt, five of the House of Commons and
the 21 of the Bundestag from 1949 to 2025, that of 2021 also as it stood after the repeat in
parts of Berlin. All ten of Berlin and all five of the House of Commons can be run.
Seventeen of the Bundestag run under the law of their day and give the published seats of every
Land: 1953 under the Wahlgesetz of that year, 1957 to 2009 under seven versions of the
Bundeswahlgesetz, and 2025 under the law of 2023. Four are on record only. 1949 needs the three
Länder of the south-west, which the bundle holds as one. 2013, 2017 and 2021 need the population
of each Land and steps that raise the Bundestag as the laws of 2013 and 2020 did.
The 24 elections of a Bundeskanzler and the two constructive votes of no confidence run under
Art. 63 and 67 GG, on a chamber typed in as a number of seats.
The texts of its law before 2006 were found in part only, which its pages say row by row.

The website still shows the first engine. Its `build.py`
imports modules that no longer exist. The new site grows beside it in `web/` of `wahlwerk-site`
and is not online yet.

Order. 6a and 6b are done, and 6c has begun:

| Step | What it gives | Done when |
| --- | --- | --- |
| 6d. Seating plans (built 2026-12-30) | A chamber can be drawn as a semicircle, a horseshoe, a circle, opposing benches or a classroom, and in a plan of one's own. Later: subtypes, and blocks of seats given to parties by rules. | Every plan holds every number of seats, with no seat on another. |
| 6a. The drawing of a law (built 2026-12-30) | `draw_protocol` shows a protocol: its phases, its steps and the provision of each. | The drawing of each law on record lists the steps of its trace, in the same order. |
| 6b. A plan for the site (agreed 2026-12-30, `PLAN.md` in `wahlwerk-site`) | One page on who reads it, which pages it has, and what each one shows. | The maintainer has agreed to it. |
| 6c. The site on the trace (all sixteen elections built 2026-12-30) | One election from the votes to the chamber, step by step, then all elections, the laws, the concepts with a demo each, and the formulas. | The site builds from this engine, and nothing in it imports the first one. |
| 10a. Change a law (built 2026-12-30) | A page on which a real election runs again with its law changed: a number, a step or a phase switched off, moved or added. The result stands beside the published one. Several laws can be run on the same votes, and one law on several elections. | The page gives the seats that the same change gives in Python. |
| 8. Seats in two directions | The laws of Norway and Iceland. | As in the table above. |

Stage 9 can be done at any time in between.

The engine needs nothing but Python itself from version 3.11 on, and it runs in a browser
through Pyodide. Tried on 2026-12-30 with version 314.0.8: it starts in about two seconds on the
machine of the maintainer, and one election takes 20 to 80 milliseconds. Votes of one's own, which
stage 10 also asks for, are not built yet.

Decided by the maintainer on 2026-12-30: the site is mainly for understanding, and also for
using, with links to these docs. It is in English with a switch to German, and other languages
can follow. The direction of the first design stays, and the design is worked out anew in
`DESIGN.md` of `wahlwerk-site`.
