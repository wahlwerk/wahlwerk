# Landscape: other tools

Which programs do part of what wahlwerk does, and what they leave open. Read on 30 December
2026, in the source code and the documentation of each tool. The figure of this comparison
is made in `wahlwerk-execute` (`analyses/tools.ipynb`). Keys in brackets are in
[tools.bib](tools.bib).

## What only wahlwerk does, among the tools read

- **It goes on after the seats are given out.** We found no other tool that decides a vote
  of the chamber under the majority and the quorum of its law, or that follows the chamber
  from day to day when a member leaves and a successor comes in.
- **It holds the law and the election together.** Catala and OpenFisca keep laws with their
  provisions or dates, and we found no election law in either. The libraries for seat
  allocation have the methods, and no provision or date of a law.
- **A law is replaced by another version and the same votes run again.** The closest
  relative, *One Vote, Several Parliaments*, compares three readings of one version.

Three things that wahlwerk has are **not** unique. Published results are met in the tests of
votelib, by checks in proporz and apportionment and by *One Vote, Several Parliaments*. A log of every step
is kept by interregnum. Ties are reported by most of the libraries.

## What others do and wahlwerk does not

| Ability | Where to find it | In wahlwerk |
| --- | --- | --- |
| Biproportional apportionment | BAZI, proporz, votelib, interregnum, voting | Planned, stage 8 of [plan.md](plan.md). |
| Ranked and approval ballots | pref_voting, VoteKit, abcvoting, votelib, interregnum | Planned, stage 9, as far as votelib has them. |
| Polls and the chance of a majority | coalitions | Not planned. |
| A user interface | BAZI, proporz (`run_app`), voting | Begun, stage 10: on the website (not online yet) the engine runs in the browser and a law can be changed. Votes of one's own are planned. |
| A release on PyPI, CRAN or opam | All but BAZI, voting and *One Vote, Several Parliaments* | Installs from its source, no release yet. |
| More countries | interregnum has tutorials for several, votelib tests for five | One country so far. |

## Connectors

A connector hands data to another tool or takes it from there. None is built yet. Planned is
the export of ranked and approval ballots to pref_voting, VoteKit and abcvoting, so that
the methods that votelib does not have need not be written a second time.

## Which tools wahlwerk can replace

Four today: apportionment, powerindex, electoral and poli-sci-kit. Each of their calculations
has a counterpart in `wahlwerk.calc`, and `tests/tools/test_tools.py` meets their numbers on the
same input ([decision 0012](decisions/0012-replace-six-tools.md)). The numbers of three come from
running them. electoral is written in R, which wahlwerk does not use, so its published examples
were worked out by hand from the formulas in its source. Where we differ on purpose:

| Tool | Version | Difference |
| --- | --- | --- |
| apportionment | 1.0 | It gives a tie to the first party of the list. Here a tie is a result. |
| powerindex | 0.3.5 | If a party reaches the quota alone, it gets all the power, also where others can win without it. Here the cases are counted as the index defines them. |
| electoral | 0.1.4 | Its Droop quota is not rounded, and can be handed in as a quota of your own. With the quotas of Imperiali it can give more seats than there are; here that is an error. What it calls *dean* and *hill-huntington* has no free first seat; `compute_by_divisors` gives both. |
| poli-sci-kit | 2.0.9 | Its Rose index takes a fraction from 100, here from 1. Its Cox-Shugart is the slope of seats over votes, here of their shares. Its *Inverse-Simpson* is one over the Shannon entropy. Its Golosov needs shares that add up to 1. A threshold has to be passed there and reached here. A minimum with largest remainders is filled up in another way there. It settles ties by size or by chance. |

poli-sci-kit also draws a chamber as a rectangle of benches, and moves single seats in a
drawing. wahlwerk draws the half circle only.

Two more are to be replaced, in the stages of [plan.md](plan.md) named here.

| Tool | Missing in wahlwerk | Stage |
| --- | --- | --- |
| voting | Alternating scaling and the simpler methods for adjustment seats (relative superiority, nearest neighbour, Monge, switching, Kristinn Lund, vote ratios), the laws of Iceland and Norway, entropy and the distance between two results, votes drawn from a beta distribution, the web interface, tables for Excel. | 8, 10 |
| votelib | Three rounded forms of the Hare and Hagenbach-Bischoff quotas. Biproportional seats. Thresholds in votes, for coalitions and by earlier success. Open lists. The transferable vote with Hare and Gregory transfers, instant runoff and its variants (Baldwin, Benham, Tideman), Bucklin. Copeland, Schulze, Kemeny-Young, minimax, ranked pairs, Smith and Schwartz sets. Borda, Dowdall and other positional scores. Proportional approval, score voting, majority judgment, STAR, allocated score. Generated ballots, Yee diagrams, BLT and STV files, a drawn lot after RFC 3797. | 8, 9 |

## Seat allocation

| Tool | What it does | What was read |
| --- | --- | --- |
| [BAZI](https://www.tha.de/en/hochschule/fakultaet/agn/studienangebot/bazi/) (Java, GPL) [Maier.BaziFreeComputer.2007] | Divisor, quota and biproportional methods, direct seats with the overhang shown, a database of real elections. | The manual of version 2007.10, the pseudo-code of 2013.07 and the download page (version 2026.11). The program was not run. Whether it keeps its steps or has indices is not known. |
| [votelib](https://github.com/simberaj/votelib) (Python, MIT) [Simbera.Votelib.2021] | Divisor, quota and biproportional methods, overhang with levelling, ranked and scored ballots, open lists, indices. | Source. `tests/real` meets results of New Zealand, Germany (Bundestag 2017), Czechia, Slovakia and others. |
| [interregnum](https://gitlab.com/wesmj/interregnum) (Python, LGPL-3.0) [wmj.Interregnum.2026] | Proportional, biproportional, preferential and compensatory methods, districts as a tree, a system written in YAML, a log of events. | Source and tutorials, among them the Bundestag of 2025. We found no check against a published result, so this counts as partly. |
| [proporz](https://github.com/polettif/proporz) (R, GPL-3.0) [Poletti.Proporz.2026] | Divisor and largest remainder methods, biproportional apportionment, a Shiny app. | Source. `data-raw/zuerich2026.R` compares with the official result of the city of Zürich. |
| [electoral](https://cran.r-project.org/package=electoral) (R, GPL-3) [Albuja.Electoral.2025] | Highest averages, largest remainders, scores of party systems. | Source and package description. |
| [apportionment](https://github.com/martinlackner/apportionment) (Python, MIT) [Lackner.Apportionment.2022] | Largest remainder, six divisor methods and the quota method, with a threshold. | Source. Two examples compare with the official results of Austria and Israel. |
| [poli-sci-kit](https://codeberg.org/andrewtavis/poli-sci-kit) (Python, BSD-3-Clause) [McAllister.Poliscikit.2026] | Largest remainder and highest averages, many indices, plots of a parliament. | Source of version 2.0.9. A tie goes to the larger party or is drawn, without a note in the result. |
| [voting](https://github.com/smari/voting) (Python, AGPL-3.0) [McCarthy.Voting.2022] | Adjustment seats by several biproportional methods, the Icelandic and Norwegian rules, simulated votes, a web interface. | Source and README. A law is named at its method as a whole, not at each rule. A tied choice is drawn at random without a note. |

## One law as code

| Tool | What it does | What was read |
| --- | --- | --- |
| [One Vote, Several Parliaments](https://github.com/coppolapaolo/one-vote-several-parliaments) (Python, MIT) [Coppola.OneVoteSeveral.2026] | The Italian law for the Camera (D.P.R. 361/1957 as amended by Law 165/2017), from the votes to the names of the elected, in three readings of Art. 83 (1) (h), with the articles in the log. It follows the analysis in [Crafa.AlgorithmicThinkingLegal.2024]. | README, source and log. The README reports that 389 of 391 names match the official ones, and that lots are simulated and logged. A person elected twice is replaced (Art. 85 and 86), a later vacancy is not part of it. |

The Karlsruhe Institute of Technology set the seat allocation of the Bundestag as a student
project in 2013/14 and 2014/15, and a thesis there verified the procedure
[Schapoval.ApplyingBoundedVerification.2018, title read only]. We found no published program.

## Simulation

| Tool | What it does | What was read |
| --- | --- | --- |
| [coalitions](https://github.com/adibender/coalitions) (R, MIT) [Bender.CoalitionsCoalitionProbabilities.2018] | Pools German polls, simulates seats, gives the probability that a coalition has a majority. | Source of version 0.6.27. |
| [electoral_sim](https://github.com/mukhes3/electoral_sim) (Python, MIT) [Mukherjee.ElectoralSystemsSimulator.2026] | Compares electoral systems on invented electorates. | Source. In its mixed-member system a party keeps its overhang, and nothing is levelled. |

## Ranked and approval ballots, voting power

| Tool | What it does | What was read |
| --- | --- | --- |
| [pref_voting](https://github.com/voting-tools/pref_voting) (Python, MIT) [Holliday.PrefvotingPreferentialVoting.2025] | Many methods for ranked ballots, and tests of their axioms. Some methods explain their rounds. | Source and documentation. |
| [VoteKit](https://github.com/mggg/VoteKit) (Python, MIT) [Donnay.VoteKitPythonPackage.2025] | Ranked and scored ballots, generated ballots, one state kept for each round, with its ties. | Source. |
| [abcvoting](https://github.com/martinlackner/abcvoting) (Python, MIT) [Lackner.AbcvotingPythonPackage.2023] | Committees elected by approval ballots, all tied committees returned. | Source. |
| [powerindex](https://gitlab.com/maxlit/powerindex) (Python, MIT) [Litvak.Powerindex.2025] | Banzhaf and Shapley-Shubik indices, the contested garment rule. | Source. |

## Languages for laws

| Tool | What it does | What was read |
| --- | --- | --- |
| [Catala](https://github.com/CatalaLang/catala) (Apache-2.0) [Merigoux.CatalaProgrammingLanguage.2021] | A language in which the text of a law and its code stand side by side. | README, compiler options and the published examples, which are taxes and benefits. |
| [OpenFisca](https://github.com/openfisca/openfisca-core) (Python, AGPL-3.0) [OpenFisca.OpenFiscaCore.2026] | Taxes and benefits as formulas and parameters with a start date. A reference to the law is optional. | Documentation and the core. |

## How far this goes

- The comparison counts abilities. It does not say how good, fast or correct they are.
- "No" means that nothing was found in what was read. It is no statement of the authors.
- We filled the row of wahlwerk ourselves. Its members have placeholders for names where the
  archive has none, and its laws are those of two German Länder.
- "Planned" is given for wahlwerk only. The plans of the others were not read.
- Not read: svvamp, whalrus, and commercial programs used by
  election authorities.
