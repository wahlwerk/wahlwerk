# Unit and hierarchy

A unit is a place where votes are counted or seats are given: a polling district, a
constituency, a state. A hierarchy is one way the units group upwards. A vote can have
several hierarchies over the same lowest units, because the same polling district lies
in a constituency and in a municipality, and the two do not nest.

## Rules that always hold

- Every unit has one level and at most one parent within a hierarchy.
- A hierarchy is a tree: every parent is listed, and no unit lies in itself.
- Every hierarchy of a vote holds every counted unit.
- The id of a unit is a plain key. Where the unit lies is said by the hierarchy.

## In the code

`wahlwerk.model.Hierarchy`. The file format is in `docs/bundle.md`.

## In Germany

The electoral hierarchy of a Landtag election runs from the *Land* over the
*Wahlkreis* to the *Wahlbezirk* or *Briefwahlbezirk*. The administrative one runs from
the *Land* over *Kreis* and *Gemeinde*, in Mecklenburg-Vorpommern with the *Amt*
between them.
