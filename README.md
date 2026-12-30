# wahlwerk

wahlwerk models electoral and parliamentary systems as rules-as-code. A law is written
as a protocol of steps, a run of that protocol keeps every state it passes through, and
a changed law can be replayed against the same votes.

Germany is the first system and the United Kingdom the second. Nothing in the core knows
either.

## What it is built for

1. **Flexible.** A law is data, a reform is one changed step, and a new system is a
   new folder.
2. **Understandable.** Every concept and every law has a page, and every run can be
   read step by step from its trace.
3. **Precise.** Exact arithmetic, ties as results, official results reproduced seat
   for seat.
4. **Guided by the law.** Every step cites its provision, and the order of the steps
   is the order of the law.

## Where things are

| Path | What it holds |
| --- | --- |
| `docs/plan.md` | What is built, on what, and in which order. Read this first. |
| `docs/concepts/` | One page per concept (tally, law, chamber, decision). |
| `docs/laws/` | One page per law version, provision by provision, sorted by country and Land. |
| `docs/calc.md` | The calculations by themselves, on lists, arrays or names. |
| `docs/conventions.md` | How names, files and docstrings are written. |
| `docs/bundle.md` | The format election data is archived in. |
| `docs/references.md` | How literature, laws, data and other tools are cited. |
| `docs/landscape.md` | Other tools, what they do and what they leave open. |
| `docs/decisions/` | One note per settled design decision. |
| `src/wahlwerk/` | The package. |
| `tests/` | The tests. |
| `examples/` | A small law, and every part of the engine by itself. |

## Taking part

We are looking for people who know the systems of France, the United Kingdom, Italy,
the United States, Canada, the Netherlands, Spain, the European Parliament or any
other. See `CONTRIBUTING.md`.

## Development

```bash
uv sync
uv run pytest
uv run ruff check src tests examples
uv run mypy
uv run python examples/toy_law.py   # a small law, step by step
uv run python examples/parts.py     # every part by itself
```

## Licence

See `LICENSE`.
