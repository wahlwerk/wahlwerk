"""Type hints are part of the contract: mypy in strict mode runs with the tests."""

from __future__ import annotations

from pathlib import Path

from mypy import api

REPOSITORY_ROOT: Path = Path(__file__).resolve().parents[1]


def test_mypy_strict_passes() -> None:
    report, errors, exit_status = api.run(
        ["--config-file", str(REPOSITORY_ROOT / "pyproject.toml")]
    )
    assert exit_status == 0, report + errors
