"""Seats from votes: the methods, clauses that change them, and what they keep."""

from wahlwerk.calc.apportionment.checks import (
    compute_losers,
    compute_losers_despite_votes,
    compute_outside_quota,
)
from wahlwerk.calc.apportionment.claims import (
    compute_contested_garment,
)
from wahlwerk.calc.apportionment.clauses import (
    compute_with_bonus,
    compute_with_minimum,
)
from wahlwerk.calc.apportionment.divisors import (
    compute_adams,
    compute_by_divisors,
    compute_d_hondt,
    compute_danish,
    compute_dean,
    compute_huntington_hill,
    compute_imperiali,
    compute_macau,
    compute_modified_sainte_lague,
    compute_sainte_lague,
)
from wahlwerk.calc.apportionment.quota_method import (
    compute_quota_method,
)
from wahlwerk.calc.apportionment.quotas import (
    Quota,
    compute_droop_quota,
    compute_hagenbach_bischoff_quota,
    compute_hare_quota,
    compute_imperiali_quota,
    compute_largest_remainder,
    compute_majority_first,
    compute_modified_imperiali_quota,
    compute_size_for_seats,
    compute_whole_seats,
)

__all__ = [
    "Quota",
    "compute_adams",
    "compute_by_divisors",
    "compute_contested_garment",
    "compute_d_hondt",
    "compute_danish",
    "compute_dean",
    "compute_droop_quota",
    "compute_hagenbach_bischoff_quota",
    "compute_hare_quota",
    "compute_huntington_hill",
    "compute_imperiali",
    "compute_imperiali_quota",
    "compute_largest_remainder",
    "compute_losers",
    "compute_losers_despite_votes",
    "compute_macau",
    "compute_majority_first",
    "compute_modified_imperiali_quota",
    "compute_modified_sainte_lague",
    "compute_outside_quota",
    "compute_quota_method",
    "compute_sainte_lague",
    "compute_size_for_seats",
    "compute_whole_seats",
    "compute_with_bonus",
    "compute_with_minimum",
]
