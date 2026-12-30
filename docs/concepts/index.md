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
| the same, counted the other way | `compute_rose` | 1 | `Mackie.InternationalAlmanacElectoral.1991` |
| Do large names gain (above 1) or small ones? | `compute_cox_shugart`, `compute_regression_index` | 1 | `Cox.CommentGallaghersProportionality.1991` |
| What is each vote worth? | `compute_ideal_seats`, `compute_advantages`, `compute_votes_per_seat` | | by definition |
| How many parties count? | `compute_effective_number` | | `Laakso.EffectiveNumberParties.1979` |
| the same, with less weight on small parties | `compute_golosov` | | `Golosov.EffectiveNumberParties.2010` |
| How mixed are they, with a dial for small names? | `compute_entropy`, `compute_renyi`, `compute_effective_number_of_order`, `compute_fractionalization`, `compute_largest_share` | | `Hill.DiversityEvennessUnifying.1973`, `Renyi.MeasuresEntropyInformation.1961`, `Shannon.MathematicalTheoryCommunication.1948` |
| How large are the two largest, and how close? | `compute_concentration`, `compute_competitiveness` | | missing |
| How much changed since the last election? | `compute_volatility` | | `Pedersen.DynamicsEuropeanParty.1979` |
| Is a party as strong everywhere? | `compute_nationalization`, `compute_nationalization_golosov`, `compute_system_nationalization` | 1 | `Jones.NationalizationPartiesParty.2003`, `Golosov.PartySystemNationalization.2016` |
| How often does a party tip a vote? | `compute_shapley_shubik` | | `Shapley.MethodEvaluatingDistribution.1954` |
| In how many coalitions is it decisive? | `compute_banzhaf`, `compute_banzhaf_chance` | | `Banzhaf.WeightedVotingDoesnt.1964`, `Dowding.BanzhafVotingPower.2011`, `Dragan.NewMathematicalProperties.1996`, `Alturki.WeightedVotingSystems.2016` |

- `compute_banzhaf` counts the coalitions a party turns from losing to winning, as a share
  of these cases for all parties. `compute_banzhaf_chance` takes the share of all coalitions
  the others can form.
- `compute_nationalization` is 1 less the Gini coefficient of a party's shares, and every unit
  weighs the same.
- `compute_volatility` is Loosemore-Hanby between two elections.

## What was read

These were compared with the formula in the work on 2026-12-30, and the formulas agree:

| Function | Where |
| --- | --- |
| `compute_rose` | Gallagher 1991, p. 38, which gives it as 100 less Loosemore-Hanby and names Mackie and Rose. The almanac itself was not read. |
| `compute_cox_shugart` | Cox and Shugart 1991, p. 350: the slope of the regression of seat share on vote share. They say that Rae used it in 1967, and that it works less well where the relation is not a line. |
| `compute_volatility` | Pedersen 1979, p. 4. He counts from 0 to 100, here from 0 to 1. |
| `compute_nationalization`, `compute_system_nationalization` | Jones and Mainwaring 2003, p. 142, the example on pp. 161 and 162, and note 7 for the whole system. |
| `compute_nationalization_golosov` | Golosov 2016, equation 4: 1 less his coefficient of party regionalization. |
| `compute_effective_number_of_order`, `compute_renyi` | Hill 1973, p. 428, and Rényi 1961, pp. 549 and 550, from whom Hill takes the entropy with an order. Rényi uses the logarithm to base 2, here it is the natural one. |
| `compute_banzhaf`, `compute_banzhaf_chance` | Alturki and Rushdi 2016, pp. 128 to 134. They call the plain count of decisive coalitions the index; the two functions divide this count. Their equation 20 is misprinted or miscounted: it has 17, 15, 15, 1, 1, 1, but their own list of winning coalitions (equation 18) gives 18, 14, 14, 2, 2, 2, as here. Banzhaf 1964 itself was not read. |
| `compute_entropy` | Shannon 1948, p. 393, in the first of the two parts. The unit is free; here it is the natural logarithm. |

The examples these papers print are tests in `tests/calc/test_papers.py`.

- `compute_regression_index`, the same line laid through zero, is not in Cox and Shugart. It comes
  from the tools that [landscape.md](../landscape.md) names.
- Golosov shows that the score of Jones and Mainwaring does not reach 0 when a party has all
  its votes in one unit: with *n* units it stays at 1/*n*. Compare countries with few units by
  `compute_nationalization_golosov`.
- **Missing** means that the bibliography has no work for the index.
- The other formulas are taken over from the first engine, and their pages are not checked yet.
- The winning coalitions of the first engine are not built. Riker is in the bibliography now,
  but was not read.
