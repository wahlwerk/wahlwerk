"""Reading and writing the archive: bundles, divisions and terms.

This is the only part that touches files. Everything a file holds is checked here, once,
when it is read; an error names the file and the row. The format is described in
``docs/bundle.md``.
"""

from wahlwerk.io.bundles import (
    Bundle,
    read_bundle,
    write_bundle,
)
from wahlwerk.io.divisions import (
    read_division,
    write_division,
)
from wahlwerk.io.files import (
    SCHEMA,
)
from wahlwerk.io.folders import (
    get_folder,
)
from wahlwerk.io.terms import (
    Term,
    read_term,
    write_term,
)
from wahlwerk.io.winners import (
    read_winners,
)

__all__ = [
    "Bundle",
    "SCHEMA",
    "Term",
    "get_folder",
    "read_bundle",
    "read_division",
    "read_term",
    "read_winners",
    "write_bundle",
    "write_division",
    "write_term",
]
