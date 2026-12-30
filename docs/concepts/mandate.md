# Mandate

A mandate is one seat and how it was won: in a unit, or from a list.

## Rules that always hold

- A mandate has one key within its chamber.
- A holder holds one mandate. A placeholder such as `cdu01` stands for a member whose
  name is not on record and says nothing about a person.
- A mandate won in a unit names that unit.
- A mandate without a holder is either vacant, which the chamber says, or its holder is
  not on record.

## In the code

`wahlwerk.model.Mandate`, with `Chamber.with_placeholder_holders` for the seats whose
holder is not on record. The names of the members come with the nominations, which the
archive does not hold yet.

## In Germany

A seat won in a *Wahlkreis* is a *Direktmandat*, one from a *Landesliste* a
*Listenmandat*.
