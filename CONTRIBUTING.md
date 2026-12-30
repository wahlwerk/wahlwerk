# Contributing

wahlwerk starts with Germany, and it is built so that any other system can be added
without touching the core. That only becomes true when people who know other systems
add them.

## We are looking for people

We are actively looking for people who know the electoral law and the parliamentary
rules of one of these, and want to write them down as code:

- France
- the United Kingdom
- Italy
- the United States
- Canada
- the Netherlands
- Spain
- the European Parliament
- any other country, region or body

You do not have to be a programmer. Someone who can read the law and say what each
provision does, step by step, is as useful as someone who can write the step. If you
are one of the two, open an issue that names the system, and we find the other half.

German law is not finished either: the Bundestag, most Länder and all local elections
are still open.

## What every contribution follows

1. **Flexible.** A new system is a new folder in `src/wahlwerk/systems/`. If it needs
   a change below that folder, the change is a general one and is discussed first.
2. **Understandable.** Every concept has a page in `docs/concepts/` and every law a
   page in `docs/laws/`. A reader who knows the law but not Python can follow a run
   from its trace.
3. **Precise.** Counts and seats are whole numbers, shares are exact fractions, a tie
   is a result. A run reproduces a published official result seat for seat, or it is
   not done.
4. **Guided by the law.** Every step cites the provision it follows. A claim about a
   law carries the statute, its version and a link to the text. What was written from
   memory is marked unverified until someone has read the text.

Nothing fails silently: code raises an error from `wahlwerk.errors` and never returns
a fallback value.

## How to add a system

1. Open an issue with the body (a parliament, a council, an office), the law and its
   version, and where the official results are published.
2. Write the law page from the template in `docs/laws/README.md`: one row per
   provision, in the order the law applies them.
3. Add the published result as a bundle to
   [wahlwerk-data](https://github.com/wahlwerk/wahlwerk-data), with its source, the
   day it was retrieved and its licence.
4. Write the law in `src/wahlwerk/systems/<country>/<land>/` from the general steps. A step
   that is missing is proposed as a general step with its own concept page.
5. Add a test that runs the law on the bundle and compares every seat with the
   official result.

## Practical

- Set up with `uv sync`. Run `uv run pytest`, `uv run ruff check src tests examples` and
  `uv run mypy` before you open a pull request.
- Code and docs are in English. Terms of a legal system stay in their own language.
- Names, files and docstrings follow `docs/conventions.md`: type hints everywhere,
  docstrings in NumPy style, short plain comments.
- A commit names the people who wrote it and nothing else.
- Contributions come under the licence in `LICENSE`.
