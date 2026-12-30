"""The pages: every law has one where its id says, and no link leads nowhere."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from wahlwerk.errors import InputError
from wahlwerk.io import get_folder
from wahlwerk.law import Law
from wahlwerk.systems.de import LAWS

ROOT = Path(__file__).parents[1]
PAGES = sorted([*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md")])


@pytest.mark.parametrize("law", list(LAWS), ids=lambda law: law.id)
def test_a_law_has_its_page_where_its_id_says(law: Law) -> None:
    folder = get_folder(law.id)
    page = ROOT / "docs" / "laws" / folder.parent / f"{folder.name}.md"
    assert page.read_text(encoding="utf-8").startswith(f"# {law.id}: ")


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.relative_to(ROOT).as_posix())
def test_every_link_to_a_file_leads_to_one(page: Path) -> None:
    links = re.findall(r"\]\((?!https?:|#|mailto:)([^)#]+)", page.read_text(encoding="utf-8"))
    assert [link for link in links if not (page.parent / link).exists()] == []


@pytest.mark.parametrize("key", ["de", "", "de..landtag", "../x"])
def test_a_key_that_names_no_place_is_refused(key: str) -> None:
    with pytest.raises(InputError, match="at least two parts"):
        get_folder(key)
