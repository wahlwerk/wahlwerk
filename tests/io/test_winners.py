"""The winners of units that are on record without the votes."""

from __future__ import annotations

from pathlib import Path

import pytest

from wahlwerk.errors import InputError
from wahlwerk.io import read_winners
from wahlwerk.model import Hierarchy

HIERARCHY = Hierarchy(
    "electoral",
    {
        "north": ("district", None),
        "north-2": ("constituency", "north"),
        "north-1": ("constituency", "north"),
        "south": ("district", None),
        "south-1": ("constituency", "south"),
    },
)
HEAD = "within,party,count,source\n"


def test_the_units_go_to_the_parties_in_the_order_of_the_rows(tmp_path: Path) -> None:
    rows = "north,a,1,report\nnorth,b,1,report\nsouth,b,1,report\n"
    (tmp_path / "winners.csv").write_text(HEAD + rows, encoding="utf-8")
    winners = read_winners(tmp_path, HIERARCHY, level="constituency")
    assert [(w.unit, w.party, w.votes) for w in winners] == [
        ("north-1", "a", 0),
        ("north-2", "b", 0),
        ("south-1", "b", 0),
    ]


@pytest.mark.parametrize(
    "rows",
    [
        "north,a,1,report\nsouth,b,1,report\n",  # one unit is won by nobody
        "north,a,two,report\nsouth,b,1,report\n",
        "north,a,2,\nsouth,b,1,report\n",  # no source
    ],
)
def test_a_record_that_does_not_fit_is_refused(tmp_path: Path, rows: str) -> None:
    (tmp_path / "winners.csv").write_text(HEAD + rows, encoding="utf-8")
    with pytest.raises(InputError):
        read_winners(tmp_path, HIERARCHY, level="constituency")
