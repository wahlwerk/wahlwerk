# Index

An index is a number that describes a result: how far the seats stray from the votes, how
many parties count, how much power a number of seats gives. It decides nothing.

## Rules that always hold

- No law on record uses an index, and no step computes one. They stand in a
  folder of their own, apart from the formulas that give seats.
- Votes and seats list the same names. A party without seats is listed with 0; a name
  on one side only is an error.
- An index is an exact fraction. Only Gallagher is a root, and the entropies are logarithms;
  they come as floats.

## In the code

`wahlwerk.calc.indices`, with counts per name or in a list ([how](../calc.md)):

| Question | Function | Ideal value | Source |
| --- | --- | --- | --- |
| How far do seats stray from votes? | `compute_loosemore_hanby`, `compute_gallagher`, `compute_rae`, `compute_largest_deviation`, `compute_sainte_lague_index` | 0 | `Gallagher.ProportionalityDisproportionalityElectoral.1991` |
| the same, as seats per vote | `compute_d_hondt_index` | 1 | the same |
| the same, counted the other way | `compute_rose` | 1 | missing |
| Do large names gain (above 1) or small ones? | `compute_cox_shugart`, `compute_regression_index` | 1 | missing |
| What is each vote worth? | `compute_ideal_seats`, `compute_advantages`, `compute_votes_per_seat` | | by definition |
| How many parties count? | `compute_effective_number` | | `Laakso.EffectiveNumberParties.1979` |
| the same, with less weight on small parties | `compute_golosov` | | `Golosov.EffectiveNumberParties.2010` |
| How mixed are they, with a dial for small names? | `compute_entropy`, `compute_renyi`, `compute_effective_number_of_order`, `compute_fractionalization`, `compute_largest_share` | | missing |
| How large are the two largest, and how close? | `compute_concentration`, `compute_competitiveness` | | missing |
| How much changed since the last election? | `compute_volatility` | | missing |
| Is a party as strong everywhere? | `compute_nationalization`, `compute_nationalization_golosov`, `compute_system_nationalization` | 1 | missing |
| How often does a party tip a vote? | `compute_shapley_shubik` | | `Shapley.MethodEvaluatingDistribution.1954` |
| In how many coalitions is it decisive? | `compute_banzhaf`, `compute_banzhaf_chance` | | `Dowding.BanzhafVotingPower.2011`, `Dragan.NewMathematicalProperties.1996` |

- `compute_banzhaf` counts the coalitions a party turns from losing to winning, as a share
  of these cases for all parties. `compute_banzhaf_chance` takes the share of all coalitions
  the others can form.
- `compute_nationalization` is 1 less the Gini coefficient of a party's shares, and every unit
  weighs the same.
- `compute_volatility` is Loosemore-Hanby between two elections.

**Missing** means that the work the index comes from is not in the bibliography yet: Rose,
Cox and Shugart, Pedersen (volatility), Jones and Mainwaring and Golosov 2014
(nationalization), Shannon, Rényi and Hill. These formulas were read in the documentation of the tools that
[landscape.md](../landscape.md) names. The other formulas are taken over from the first engine,
and Banzhaf is written from its definition. No page of a work is checked yet. The winning
coalitions of the first engine are left out until Riker 1962 is in the bibliography.
