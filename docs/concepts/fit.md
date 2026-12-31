# Fit

An election is held under one law, and its votes have the form of that law: the votes on its
ballot paper, the units of its country. To see what another law would have made of the same
votes, they are fitted to it. What they do not have is assumed, and every assumption is said.

The outcome is a calculation and no forecast. With another law people might have voted
differently, and parties might have stood differently.

## Rules that always hold

- A law that finds all it asks for gets the votes as they are, and nothing is assumed.
- Votes are matched by what they decide, not by their name. The vote for a person in a unit
  stands in for the vote for a person in a unit, and the vote for a party for that for a party. On
  a paper with one vote this one does for both.
- The units that elect one person each are matched in the same way.
- A level that the votes do not have, such as a district with lists of its own, is one unit: the
  whole area. No party then has a list for a part of it.
- A level that the votes have with one unit only, such as the one state of a state election, can
  lack a record of the lists per unit. A list for that unit and a list for the whole are then the
  same list, so every party has one.
- Where a law measures by all votes cast and the invalid ones are not on record, none are
  counted.
- The law is not changed. Its number of seats stays too, although it was set for another
  place. Independents and parties below the threshold can win more units there than the law gives
  the chamber seats. No law has a rule for that, so the chamber begins with as many seats as they
  won, none are left to divide, and the rules on overhang go on from there.

## A rule that is left out

A law can also be tried without one of its rules. For some rules the law still says what happens
then: without a threshold every party with a vote takes part, and where nobody is elected in a
unit all seats come from the lists. Such a step names what runs in its place. The others cannot be
left out, because the steps after them have nothing to work with.

## In the code

`wahlwerk.rules.get_ballot` reads from a law what is voted on under it, and
`wahlwerk.rules.fit_inputs` gives the inputs of an election the form a protocol asks for,
together with the list of every `Assumption`. A run that stops with `SeatsOutsideError` is
fitted by `wahlwerk.rules.fit_protocol`, which adds the step `RaiseToSeatsOutside`. The step that takes the place of another one comes
from `Step.get_stand_in`: `AdmitEveryParty` for a threshold, `ElectNobodyPerUnit` for
`ElectOnePerUnit`. The tests are in `tests/rules/test_fit.py`.

```python
votes, assumed = fit_inputs(inputs, get_ballot(LWAHLG_2006.protocol), RPA_2010.protocol)
trace = run_protocol(RPA_2010.protocol, votes)
```

## In Germany

The *Erststimme* is the vote for a person in a *Wahlkreis*, the *Zweitstimme* the one for a party.
In Berlin a party may stand with one list for the *Land* or with one per *Bezirk*. In Sachsen-Anhalt
and Mecklenburg-Vorpommern there is only the list for the *Land*, so under a law of Berlin the whole
*Land* counts there as one *Bezirk*. A law of the Bund divides the seats of a party among its
*Landeslisten*; in the election of one *Land* that is the one list every party has there.

## In other systems

In the United Kingdom there is one vote, for a person in a constituency. Under a German law it
counts as *Erststimme* and as *Zweitstimme*. A law of the United Kingdom reads only the
*Erststimmen* of a German election, and the chamber has as many seats as there are *Wahlkreise*.
