"""The votes of a chamber as files."""

from __future__ import annotations

import logging
import sys
from collections.abc import Mapping
from pathlib import Path

from wahlwerk.errors import InputError
from wahlwerk.model import (
    Division,
)

if sys.version_info >= (3, 11):
    pass
else:  # Python 3.10 has no TOML reader of its own
    pass
from wahlwerk.io.files import (
    SCHEMA,
    SOURCE_FIELDS,
    format_toml,
    get_day,
    get_table,
    get_text,
    get_texts,
    read_rows,
    read_toml,
    write_csv,
)

__all__ = ["BALLOT_COLUMNS", "CHOICE_COLUMNS", "read_division", "write_division"]

logger = logging.getLogger(__name__)

BALLOT_COLUMNS = ("ballot", "option", "count")

CHOICE_COLUMNS = ("ballot", "mandate", "option")


def read_division(directory: str | Path) -> Division:
    """Read and check the recorded vote of a chamber in ``directory``.

    The folder holds ``division.toml`` (body, date, matter, subject, options, candidates,
    whether the vote was secret, the source) and ``ballots.csv`` with the columns
    ``ballot,option,count``. A named vote has ``choices.csv`` instead, with the columns
    ``ballot,mandate,option``; the counts are then added up from it.

    Raises
    ------
    InputError
        If a file is missing or malformed, or the ballots are not numbered 1, 2, 3
        without a gap. The message names the file and the row.
    """
    root = Path(directory)
    where = root / "division.toml"
    declared = read_toml(where)
    if declared.get("schema") != SCHEMA:
        raise InputError(f"{where}: schema must be {SCHEMA}, got {declared.get('schema')!r}")
    for name in SOURCE_FIELDS:
        if name not in get_table(declared, "source", where):
            logger.warning("%s: the source does not state %r", where, name)
    is_secret = declared.get("secret")
    if not isinstance(is_secret, bool):
        raise InputError(f"{where}: 'secret' must be true or false, got {is_secret!r}")
    present = declared.get("present", [])
    if not isinstance(present, list) or not all(type(count) is int for count in present):
        raise InputError(f"{where}: 'present' must be a list of whole numbers, got {present!r}")
    ballots: dict[int, dict[str, int]] = {}
    choices: dict[int, dict[str, str]] = {}
    path = root / "choices.csv"
    if path.is_file():
        if (root / "ballots.csv").exists():
            raise InputError(f"{root}: a division has choices.csv or ballots.csv, not both")
        # a named vote: one row per mandate and ballot, the counts follow from them
        for number, (ballot, mandate, option) in read_rows(path, CHOICE_COLUMNS):
            if not (ballot.isascii() and ballot.isdigit()) or not mandate or not option:
                raise InputError(f"{path}, row {number}: ballot, mandate and option must be given")
            chosen = choices.setdefault(int(ballot), {})
            if mandate in chosen:
                raise InputError(f"{path}, row {number}: mandate {mandate!r} votes twice")
            chosen[mandate] = option
            votes = ballots.setdefault(int(ballot), {})
            votes[option] = votes[option] + 1 if option in votes else 1
    else:
        path = root / "ballots.csv"
        for number, (ballot, option, count) in read_rows(path, BALLOT_COLUMNS):
            if not (ballot.isascii() and ballot.isdigit() and count.isascii() and count.isdigit()):
                raise InputError(f"{path}, row {number}: ballot and count must be whole numbers")
            votes = ballots.setdefault(int(ballot), {})
            if not option or option in votes:
                raise InputError(
                    f"{path}, row {number}: option {option!r} is empty or listed twice"
                )
            votes[option] = int(count)
    if sorted(ballots) != list(range(1, len(ballots) + 1)):
        raise InputError(f"{path}: the ballots must be numbered 1, 2, 3, got {sorted(ballots)}")
    try:
        return Division(
            body=get_text(declared, "body", where),
            day=get_day(declared, where),
            matter=get_text(declared, "matter", where),
            subject=get_text(declared, "subject", where),
            options=get_texts(declared, "options", where),
            candidates=get_texts(declared, "candidates", where),
            ballots=tuple(ballots[number] for number in sorted(ballots)),
            is_secret=is_secret,
            parties={str(k): str(v) for k, v in get_table(declared, "parties", where).items()},
            choices=tuple(choices[number] for number in sorted(choices)),
            present=tuple(present),
        )
    except InputError as error:
        raise InputError(f"{root}: {error}") from error


def write_division(
    division: Division, directory: str | Path, *, source: Mapping[str, object] | None = None
) -> None:
    """Write ``division`` to ``directory`` in the layout :func:`read_division` reads."""
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    lines = [
        f"schema = {SCHEMA}",
        f"body = {format_toml(division.body)}",
        f"date = {division.day.isoformat()}",
        f"matter = {format_toml(division.matter)}",
        f"subject = {format_toml(division.subject)}",
        f"options = {format_toml(list(division.options))}",
        f"candidates = {format_toml(list(division.candidates))}",
        f"secret = {format_toml(division.is_secret)}",
    ]
    if division.present:
        lines.append(f"present = {format_toml(list(division.present))}")
    for name, table in (("parties", division.parties), ("source", source or {})):
        if table:
            lines += [
                "",
                f"[{name}]",
                *(f"{key} = {format_toml(value)}" for key, value in table.items()),
            ]
    (root / "division.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if division.choices:
        write_csv(
            root / "choices.csv",
            CHOICE_COLUMNS,
            (
                (number, mandate, option)
                for number, chosen in enumerate(division.choices, start=1)
                for mandate, option in chosen.items()
            ),
        )
        return
    write_csv(
        root / "ballots.csv",
        BALLOT_COLUMNS,
        (
            (number, option, count)
            for number, ballot in enumerate(division.ballots, start=1)
            for option, count in ballot.items()
        ),
    )
