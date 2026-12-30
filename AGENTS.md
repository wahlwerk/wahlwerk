# AGENTS.md

Rules for anyone, person or tool, who changes this repository. The plan is in
`docs/plan.md`; this file only says how to work.

The four principles, in the order that decides when they pull apart: guided by the
law, precise, understandable, flexible. They are spelled out in `docs/plan.md`.

## Before a change

- Read `docs/plan.md` and the concept or law page the change touches.
- Do what was asked. Do not add modules, fields or options ahead of it.

## Layers

Imports go downwards only. A layer never imports from one above it.

```
systems/   laws of one country, built from rules (de/st/, de/mv/, later others)
draw/      drawings of a chamber; reads the model, imported by no other layer
law        Law, versions, registry
timeline   the chamber of a body from day to day, from the traces of runs
io/        reads and writes files; the only place that does: bundles, divisions, terms
engine     runs a protocol and writes the trace
rules/     steps that know no country: election/ (a file per phase), ballot, membership
model/     the records: tally, units, lots, chamber, events, division
calc/      functions on plain numbers: apportionment/, indices/, majorities, thresholds;
           imports nothing of wahlwerk
core       errors, facts, trace
```

- A name, a number or a term of one country stands only in `systems/<country>/`, in
  data and in docs. If a core, calc, model, rules or engine file needs a German word,
  the design is wrong.
- A new country is a new folder in `systems/`. If it needs a change below `systems/`,
  that change is a general one and gets its own concept page.

A part with several concepts is a folder with one file per concept, and its `__init__.py`
says what is public. Import from the folder (`from wahlwerk.model import Chamber`), so that
a file can be split later without a change elsewhere. A part with one concept stays one
file. The tests have the same folders.

## Every part works by itself

- A formula takes plain numbers of any kind, by name or in a list, a step runs alone with `run_protocol`, and a chamber, a
  vote or a timeline can be typed in by hand. None of them needs a law, an archive or an
  election.
- A new part gets its few lines in `examples/parts.py`, which a test runs.

## Nothing fails silently

- Raise an error from `wahlwerk.errors`. No bare `except`, no fallback value, no
  `dict.get(key, 0)` that hides a missing key.
- Every step records what it read and wrote in the trace. A step that does not apply
  records why.
- Counts and seats are `int`, shares are `fractions.Fraction`. No float decides a seat:
  `calc` takes floats and makes them exact before it computes.
- A tie is a result. It is settled by a recorded lot or it stops the run.

## Docs are part of the change

- A new concept comes with its page in `docs/concepts/`.
- A new law version comes with its page in `docs/laws/<country>/<land>/`, named by its
  id. Every step cites a provision, and every provision row says whether the text was read.
- Literature is in `docs/references.bib`, an export from Zotero that is replaced whole
  and never edited by hand. A law is never a BibTeX entry;
  it is cited from its page, as `docs/references.md` says.
- A claim about a law carries the statute, the version and a URL. A claim from memory
  is marked unverified.

## Code

- Python with `uv`, never pip.
- Names, files and docstrings follow `docs/conventions.md`: PEP 8, quantity first
  (`size_chamber`), `get_` for what is stored and `compute_` for a calculation,
  classes as nouns and steps as verbs.
- Docstrings in NumPy style with `Parameters`, `Returns` and `Raises`. Short plain
  comments above a block, so that someone who knows the law can follow the code.
- Type hints everywhere. `mypy` in strict mode runs with the tests.
- English in code and docs. Terms of a legal system stay in their language.
- Run `uv run pytest`, `uv run ruff check src tests examples` and `uv run mypy` before a commit.

## Git

- Commits carry the project identity (`wahlwerk`), no personal name, no co-author
  trailer, no session link and no "generated with" line.
- No personal names, employers or other projects of the maintainers in code, docs or
  commit messages.
