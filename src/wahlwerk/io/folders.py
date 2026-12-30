"""Where the archive and the law pages keep what belongs to a key."""

from __future__ import annotations

import sys
from pathlib import Path

from wahlwerk.errors import InputError

if sys.version_info >= (3, 11):
    pass
else:  # Python 3.10 has no TOML reader of its own
    pass

__all__ = ["get_folder"]


def get_folder(key: str) -> Path:
    """Where the archive and the law pages keep what belongs to a key.

    The first two parts, the country and the part of it, are folders. The rest stays one
    name, because a version belongs to its law.

    Parameters
    ----------
    key : str
        The key of a body or a law, e.g. ``de.st.landtag``.

    Raises
    ------
    InputError
        If the key has fewer than two parts, or an empty one.

    Examples
    --------
    >>> get_folder("de.st.landtag").as_posix()
    'de/st/landtag'
    >>> get_folder("de.st.lwg.2021").as_posix()
    'de/st/lwg.2021'
    """
    parts = key.split(".")
    if len(parts) < 2 or not all(parts):
        raise InputError(f"a key has at least two parts joined by dots, got {key!r}")
    return Path(*key.split(".", 2))
