"""Seats from votes: divisor methods and quota methods."""

from wahlwerk.calc.apportionment.divisors import (
    compute_adams,
    compute_d_hondt,
    compute_danish,
    compute_dean,
    compute_huntington_hill,
    compute_imperiali,
    compute_modified_sainte_lague,
    compute_sainte_lague,
)
from wahlwerk.calc.apportionment.quotas import (
    compute_largest_remainder,
    compute_majority_first,
    compute_whole_seats,
)

__all__ = [
    "compute_adams",
    "compute_d_hondt",
    "compute_danish",
    "compute_dean",
    "compute_huntington_hill",
    "compute_imperiali",
    "compute_largest_remainder",
    "compute_majority_first",
    "compute_modified_sainte_lague",
    "compute_sainte_lague",
    "compute_whole_seats",
]
