"""The pages: every law has one where its id says, and no link leads nowhere."""

from __future__ import annotations

import doctest
import pkgutil
import re
from pathlib import Path

import pytest

from wahlwerk.errors import InputError
from wahlwerk.io import get_folder
from wahlwerk.law import Law
from wahlwerk.systems import de, uk

LAWS = [*de.LAWS, *uk.LAWS]
ROOT = Path(__file__).parents[2]
PAGES = sorted([*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")])


@pytest.mark.parametrize("law", LAWS, ids=lambda law: law.id)
def test_a_law_has_its_page_where_its_id_says(law: Law) -> None:
    folder = get_folder(law.id)
    page = ROOT / "docs" / "laws" / folder.parent / f"{folder.name}.md"
    assert page.read_text(encoding="utf-8").startswith(f"# {law.id}: ")


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.relative_to(ROOT).as_posix())
def test_every_link_to_a_file_leads_to_one(page: Path) -> None:
    links = re.findall(r"\]\((?!https?:|#|mailto:)([^)#]+)", page.read_text(encoding="utf-8"))
    assert [link for link in links if not (page.parent / link).exists()] == []


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.relative_to(ROOT).as_posix())
def test_every_file_and_name_of_the_code_exists(page: Path) -> None:
    if page.name == "check-2026-12-30.md" or page.parent.name == "decisions":
        return  # these say what was true on their day
    text = page.read_text(encoding="utf-8")
    files = re.findall(r"`((?:tests|examples|src|docs)/[\w./-]+\.(?:py|md|bib))`", text)
    assert [file for file in files if not (ROOT / file).exists()] == []
    missing = []
    for name in re.findall(r"`(wahlwerk(?:\.\w+)+)", text):
        try:
            pkgutil.resolve_name(name)
        except (ImportError, AttributeError):
            owner, _, field = name.rpartition(".")  # a field of a record has no value of its own
            if field not in getattr(pkgutil.resolve_name(owner), "__annotations__", {}):
                missing.append(name)
    assert missing == []


def test_the_examples_on_the_page_of_the_calculations_are_right() -> None:
    result = doctest.testfile(str(ROOT / "docs" / "calc.md"), module_relative=False)
    assert result.attempted and not result.failed


@pytest.mark.parametrize("key", ["de", "", "de..landtag", "../x"])
def test_a_key_that_names_no_place_is_refused(key: str) -> None:
    with pytest.raises(InputError, match="at least two parts"):
        get_folder(key)
