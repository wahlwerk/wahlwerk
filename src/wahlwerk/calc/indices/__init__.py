"""Indices: numbers that describe a result, but decide nothing in it."""

from wahlwerk.calc.indices.disproportionality import (
    compute_d_hondt_index,
    compute_gallagher,
    compute_largest_deviation,
    compute_loosemore_hanby,
    compute_rae,
    compute_sainte_lague_index,
)
from wahlwerk.calc.indices.party_systems import (
    compute_effective_number,
    compute_golosov,
)
from wahlwerk.calc.indices.power import (
    compute_shapley_shubik,
)

__all__ = [
    "compute_d_hondt_index",
    "compute_effective_number",
    "compute_gallagher",
    "compute_golosov",
    "compute_largest_deviation",
    "compute_loosemore_hanby",
    "compute_rae",
    "compute_sainte_lague_index",
    "compute_shapley_shubik",
]
