# Conventions

How names, files and docstrings are written in wahlwerk. `ruff` and `mypy` check what
a tool can check.

## Files

| What | Form | Example |
| --- | --- | --- |
| Module | snake_case, one concept or one layer | `trace.py`, `rules/ballot.py` |
| A law | one module per law, in the folder of its country and Land | `systems/de/st/lwg.py` |
| Test | `test_<what is tested>.py`, in the folder of the part it tests | `tests/io/test_bundle.py` |
| Concept page | the name of the concept | `docs/concepts/tally.md` |
| Law page | the id of the law, as a path | `docs/laws/de/st/lwg.2021.md` |
| Decision | number and a few words | `docs/decisions/0011-phases.md` |
| Bundle | the key of the body, as a path, and the day | `elections/de/st/landtag/2021-06-06/` |

A key becomes a path in one way everywhere. Its first two parts are folders: the country,
then the Land (`bund` for the whole country). The rest is one name, so `de.st.lwg.2021` is
`de/st/lwg.2021`. `wahlwerk.io.get_folder` does it, for law pages and for the archive.

## Names

- Python names follow PEP 8: modules, functions and variables in snake_case, classes
  in CapWords, constants in UPPER_CASE, one leading underscore for what is internal.
- Names are words. No abbreviation a reader would have to look up, no single letters
  outside a short loop, no version or history in a name.
- The quantity comes first, then what it belongs to: `size_chamber`, `size_caucus`,
  `seats_list`, `mandates_unit`. The same quantity then sorts together.
- Counts are `number_<things>`: `number_rounds_full`, `number_kept`.
- Collections are plural, one value is singular.
- Booleans read as a statement: `has_odd_size`, `is_in_force`.
- The same thing has the same name everywhere: in a fact, a field, a keyword, a page.

### Functions say what calling them costs

| Prefix | Meaning | Example |
| --- | --- | --- |
| `get_` | Returns what is stored or trivially derived. | `trace.get_fact`, `hierarchy.get_ancestor` |
| `compute_` | One calculation. | `compute_largest_remainder`, `tally.compute_total` |
| `run_` | Carries out a whole protocol. | `run_protocol`, `law.run` |
| `check_` | Tests and raises, returns nothing to work with. | `check_protocol` |
| `read_`, `write_` | Touches files. Only `wahlwerk.io` does. | `read_bundle` |
| `from_`, `to_` | Another way to build, an export. | |
| `with_` | A changed copy; the original stays. | `law.with_changes` |
| `is_`, `has_` | Answers yes or no. | `law.is_in_force` |

### Classes

- A class is a noun: `Tally`, `Hierarchy`, `Chamber`, `Law`, `Trace`.
- One exception: a step is named by what it does, as the law would say it:
  `SumVotes`, `ApplyThreshold`, `RaiseChamberSize`. A loop likewise: `RaiseByOverhang`.
- An error ends in `Error`.
- Parts that do the same kind of job look alike. Every step has `get_reads`,
  `get_writes` and `apply`, takes `provision`, and names its `phases`.

### Modules of laws

All of them have the same form, so that two laws can be read side by side and a
difference in the code is a difference in the law:

- Order: docstring, `VERSION_<year>` and `SOURCE_<year>`, the blocks of steps that are
  used more than once, then the laws. The year is the one in the id of the law.
- A number of the law stands at the step whose provision sets it, never in a constant.
  Two provisions that both say 5 % are two rules, and one can change without the other.
- `ALLOCATE` is all that is worked out for one chamber size. A loop repeats it whole.
- Where a law has several versions, every phase of every version has a name that says how it
  differs (`COUNT_CAST`, `COUNT_VALID`), also one that only a single version uses. A protocol is
  then a row of names, and two versions differ where the names do (`de/be/lwahlg.py`).
- A step stands only where the law has the rule. What a neighbouring law has and this
  one does not is said in the docstring, not built as an empty step.
- The fields of a `Law` come in the order of the class, with `source` and the dates
  after `version`.

### Argument order

What is worked on comes first, then the settings of the law, then options. Settings
and options are keyword-only. Every step is built with keywords only.

## Docstrings

NumPy style (numpydoc), in every module, class and public function:

```python
def compute_largest_remainder(
    votes: Mapping[str, int], seats: int, *, first: str | None = None
) -> tuple[dict[str, int], tuple[str, ...]]:
    """Divide ``seats`` by the Hare quota and the largest remainders.

    One or two sentences on what happens, in plain words.

    Parameters
    ----------
    votes : Mapping of str to int
        The votes per name.

    Returns
    -------
    seats : dict of str to int
        The seats per name.

    Raises
    ------
    ValueError
        If there is nothing to divide.

    Examples
    --------
    >>> compute_largest_remainder({"a": 60, "b": 28, "c": 12}, 5)
    ({'a': 3, 'b': 1, 'c': 1}, ())
    """
```

- The first line is one sentence that fits on the line.
- A data class lists its fields under `Parameters`.
- `Raises` names every error a caller can meet, and when.
- A step says in its docstring what the law does at this point, not how Python does
  it. The provision is data of the law, not text of the docstring.
- An example in a docstring is run by the tests.

## Comments

Short and plain, one line above a block, saying what the block does, so that someone
who knows the law but not the code can follow it. Not one on every line, and no
comment that repeats the line below it.

## Type hints

Everywhere: arguments, return values, class attributes, private helpers, tests.
`mypy` in strict mode runs with the tests (`tests/repository/test_typing.py`).

## Data classes

Plain frozen dataclasses. They check their own rules in `__post_init__`; files are
checked once, in `wahlwerk.io`.
