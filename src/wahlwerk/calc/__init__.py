"""The calculations by themselves: seats from votes, majorities, thresholds, indices.

Every function is a plain one: numbers in, numbers out. None knows a law, a tally or a
chamber, and this package imports nothing else of wahlwerk. Votes come in by name or as
a list or array, in any kind of number (:mod:`wahlwerk.calc.numbers`). The result has the
same form as the votes. A function that can end in a tie returns who is tied instead of
choosing.

>>> from wahlwerk import calc
>>> calc.compute_sainte_lague({"a": 47.5, "b": 30, "c": 22.5}, 10)
({'a': 5, 'b': 3, 'c': 2}, ())
>>> calc.compute_sainte_lague([47.5, 30, 22.5], 10)
([5, 3, 2], ())
"""

from wahlwerk.calc.apportionment import (
    compute_adams,
    compute_d_hondt,
    compute_danish,
    compute_dean,
    compute_huntington_hill,
    compute_imperiali,
    compute_largest_remainder,
    compute_majority_first,
    compute_modified_sainte_lague,
    compute_sainte_lague,
    compute_whole_seats,
)
from wahlwerk.calc.indices import (
    compute_d_hondt_index,
    compute_effective_number,
    compute_gallagher,
    compute_golosov,
    compute_largest_deviation,
    compute_loosemore_hanby,
    compute_rae,
    compute_sainte_lague_index,
    compute_shapley_shubik,
)
from wahlwerk.calc.majorities import (
    compute_leaders,
    compute_majority_needed,
    compute_share_needed,
    compute_votes_from_outside,
)
from wahlwerk.calc.numbers import (
    Number,
    get_exact,
)
from wahlwerk.calc.thresholds import (
    compute_passing_share,
)

__all__ = [
    "Number",
    "compute_adams",
    "compute_d_hondt",
    "compute_d_hondt_index",
    "compute_danish",
    "compute_dean",
    "compute_effective_number",
    "compute_gallagher",
    "compute_golosov",
    "compute_huntington_hill",
    "compute_imperiali",
    "compute_largest_deviation",
    "compute_largest_remainder",
    "compute_leaders",
    "compute_loosemore_hanby",
    "compute_majority_first",
    "compute_majority_needed",
    "compute_modified_sainte_lague",
    "compute_passing_share",
    "compute_rae",
    "compute_sainte_lague",
    "compute_sainte_lague_index",
    "compute_shapley_shubik",
    "compute_share_needed",
    "compute_votes_from_outside",
    "compute_whole_seats",
    "get_exact",
]
