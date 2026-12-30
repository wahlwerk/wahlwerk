"""The colours of parties of the United Kingdom in drawings, for a light and a dark background.

A party has the colour it is usually shown in, toned to sit beside the others. The keys
are the party slugs of the archive. The order is the one drawings use from left to right;
it is a convention of ours and not the seating of any chamber.
"""

from __future__ import annotations

from collections.abc import Mapping

__all__ = ["PARTY_COLORS"]

PARTY_COLORS: Mapping[str, tuple[str, str]] = {
    "sinn-fein": ("#2a6b4f", "#5aa886"),
    "green-party": ("#3e8a25", "#62b046"),
    "plaid-cymru": ("#1f8f6a", "#4dbf99"),
    "scottish-national-party": ("#c9a800", "#ecd24a"),
    "social-democratic-labour-party": ("#5f8f2e", "#8cbd5a"),
    "labour": ("#d0141e", "#ec4a4f"),
    "alliance": ("#c68a00", "#eeb53a"),
    "liberal-democrat": ("#e58a00", "#f5ab40"),
    "conservative": ("#0a6fbf", "#4a9ee6"),
    "ulster-unionist-party": ("#3f6aa8", "#7c9fd4"),
    "democratic-unionist-party": ("#b0413a", "#d9776f"),
    "traditional-unionist-voice": ("#143a6b", "#5f86bd"),
    "uk-independence-party": ("#6d2a8a", "#a868c4"),
    "reform-uk": ("#0aa3c2", "#45c6e0"),
}
"""Per party the colour on a light and on a dark background."""
