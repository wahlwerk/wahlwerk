"""A bundle is checked once, when it is read, and every refusal names file and row."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from wahlwerk.errors import InputError
from wahlwerk.io import Bundle, read_bundle, write_bundle
from wahlwerk.model import Hierarchy, Tally, TallyRow


def small_bundle() -> Bundle:
    """Two polling districts in one constituency, one vote on the paper."""
    rows = [
        TallyRow("p1", "eligible", None, None, None, 100),
        TallyRow("p1", "votes", "list", "booth", "a", 40),
        TallyRow("p1", "votes", "list", "booth", "x", 20),
        TallyRow("p2", "votes", "list", "booth", "a", 10),
        TallyRow("p2", "votes", "list", "post", "a", 5),
    ]
    tree = {"c1": ("constituency", None), "p1": ("district", "c1"), "p2": ("district", "c1")}
    return Bundle(
        body="example.council",
        day=date(2026, 5, 3),
        kinds=("eligible", "votes"),
        sections=("list",),
        channels=("booth", "post"),
        tally=Tally(rows),
        options={"a": "party-a", "x": None},
        hierarchies={"electoral": Hierarchy("electoral", tree)},
        source={"publisher": "Example office", "retrieved": date(2026, 5, 4)},
    )


def written(tmp_path: Path) -> Path:
    write_bundle(small_bundle(), tmp_path)
    return tmp_path


def change(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def test_a_bundle_reads_back_as_it_was_written(tmp_path: Path) -> None:
    bundle = read_bundle(written(tmp_path))
    assert bundle.tally.rows == small_bundle().tally.rows
    assert bundle.options == {"a": "party-a", "x": None}
    assert bundle.day == date(2026, 5, 3)
    assert bundle.source["retrieved"] == date(2026, 5, 4)
    assert bundle.hierarchies["electoral"].get_ancestor("p2", "constituency") == "c1"


def test_sums(tmp_path: Path) -> None:
    tally = read_bundle(written(tmp_path)).tally
    assert tally.compute_total("votes") == 75
    assert tally.compute_total("votes", channel="post") == 5
    assert tally.compute_votes_by_option("list") == {"a": 55, "x": 20}
    assert tally.compute_votes_by_option("list", units={"p2"}) == {"a": 15}


def test_a_sum_of_nothing_is_refused(tmp_path: Path) -> None:
    tally = read_bundle(written(tmp_path)).tally
    with pytest.raises(InputError, match="no count of kind 'invalid'"):
        tally.compute_total("invalid")
    with pytest.raises(InputError, match="no votes of section 'person'"):
        tally.compute_votes_by_option("person")


def test_a_missing_file_is_named(tmp_path: Path) -> None:
    (written(tmp_path) / "options.csv").unlink()
    with pytest.raises(InputError, match=r"options\.csv: the file is missing"):
        read_bundle(tmp_path)


def test_a_bad_count_is_named_with_its_row(tmp_path: Path) -> None:
    change(written(tmp_path) / "tally.csv", ",a,40", ",a,4o")
    with pytest.raises(InputError, match=r"tally\.csv, row 3: count must be a whole number"):
        read_bundle(tmp_path)


def test_wrong_columns_are_refused(tmp_path: Path) -> None:
    change(written(tmp_path) / "tally.csv", "unit,kind", "unit,level,kind")
    with pytest.raises(InputError, match="the columns must be"):
        read_bundle(tmp_path)


def test_an_undeclared_kind_is_refused(tmp_path: Path) -> None:
    change(
        written(tmp_path) / "election.toml", 'kinds = ["eligible", "votes"]', 'kinds = ["votes"]'
    )
    with pytest.raises(InputError, match="the kind 'eligible'"):
        read_bundle(tmp_path)


def test_votes_for_an_unlisted_option_are_refused(tmp_path: Path) -> None:
    change(written(tmp_path) / "options.csv", "x,\n", "")
    with pytest.raises(InputError, match="votes for 'x'"):
        read_bundle(tmp_path)


def test_a_counted_unit_outside_a_hierarchy_is_refused(tmp_path: Path) -> None:
    change(written(tmp_path) / "units" / "electoral.csv", "p2,district,c1\n", "")
    with pytest.raises(InputError, match="lacks 1 counted units, the first is 'p2'"):
        read_bundle(tmp_path)


def test_the_same_count_twice_is_refused(tmp_path: Path) -> None:
    change(written(tmp_path) / "tally.csv", "p2,votes,list,post,a,5", "p1,votes,list,booth,a,5")
    with pytest.raises(InputError, match="counts the same thing twice"):
        read_bundle(tmp_path)


def test_another_schema_is_refused(tmp_path: Path) -> None:
    change(written(tmp_path) / "election.toml", "schema = 5", "schema = 3")
    with pytest.raises(InputError, match="schema must be 5"):
        read_bundle(tmp_path)


def test_a_missing_source_field_is_a_warning_not_an_error(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level("WARNING"):
        read_bundle(written(tmp_path))
    assert "does not state 'licence'" in caplog.text


def test_votes_name_their_option_and_only_votes_do() -> None:
    with pytest.raises(InputError, match="names its section and its option"):
        TallyRow("p1", "votes", "list", None, None, 1)
    with pytest.raises(InputError, match="only votes"):
        TallyRow("p1", "eligible", None, None, "a", 1)


def test_a_hierarchy_must_be_a_tree() -> None:
    with pytest.raises(InputError, match="not listed"):
        Hierarchy("h", {"p1": ("district", "c9")})
    with pytest.raises(InputError, match="lies in itself"):
        Hierarchy("h", {"a": ("x", "b"), "b": ("x", "a")})
