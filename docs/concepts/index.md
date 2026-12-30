# Index

An index is a number that describes a result: how far the seats stray from the votes, how
many parties count, how much power a number of seats gives. It decides nothing.

## Rules that always hold

- No law on record uses an index, and no step computes one. They stand in a
  folder of their own, apart from the formulas that give seats.
- Votes and seats list the same names. A party without seats is listed with 0; a name
  on one side only is an error.
- An index is an exact fraction. Only Gallagher is a root and comes as a float.

## In the code

`wahlwerk.calc.indices`, with counts per name or in a list ([how](../calc.md)):

| Question | Function | Ideal value | Source |
| --- | --- | --- | --- |
| How far do seats stray from votes? | `compute_loosemore_hanby`, `compute_gallagher`, `compute_rae`, `compute_largest_deviation`, `compute_sainte_lague_index` | 0 | `Gallagher.ProportionalityDisproportionalityElectoral.1991` |
| the same, as seats per vote | `compute_d_hondt_index` | 1 | the same |
| How many parties count? | `compute_effective_number` | | `Laakso.EffectiveNumberParties.1979` |
| the same, with less weight on small parties | `compute_golosov` | | `Golosov.EffectiveNumberParties.2010` |
| How often does a party tip a vote? | `compute_shapley_shubik` | | `Shapley.MethodEvaluatingDistribution.1954` |

The formulas and their sources are taken over from the first engine; the pages are not
checked yet. The Banzhaf index and the winning coalitions of the first engine are left
out until their works (Banzhaf 1965, Riker 1962) are in the bibliography.
