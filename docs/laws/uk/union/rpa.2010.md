# uk.union.rpa.2010: Representation of the People Act 1983, for the elections since 2010

- Governs: `uk.union.commons`
- Text: Representation of the People Act 1983 (c. 2), Schedule 1 (Parliamentary Elections
  Rules), with section 1 of the Parliamentary Constituencies Act 1986 (c. 56), each as in
  force on the days of the general elections from 6 May 2010 to 4 July 2024.
- Source: https://www.legislation.gov.uk/ukpga/1983/2/schedule/1 and
  https://www.legislation.gov.uk/ukpga/1986/56/section/1, retrieved 2026-12-30
- In force: from 2010-04-13.

The provisions were read on 2026-12-30 in the revised text of legislation.gov.uk for
6 May 2010, 7 May 2015, 8 June 2017, 12 December 2019 and 4 July 2024. Rules 18, 49 and 50
and section 1 have the same wording on all five days. The texts for the first and the last
day are recorded in `wahlwerk-data/laws/uk/union/rpa.2010/source.toml`.

## Provisions

| Phase | Provision | What it says, in one line | Step | Text read |
| --- | --- | --- | --- | --- |
| frame | s. 1 (1) PCA 1986 | There are the constituencies described in Orders in Council, each returning a single member. | `SetChamberSizeByUnits` | 2026-12-30; the Orders not |
| count | Sch. 1 r. 18 | The result is ascertained by counting the votes given to each candidate. | `SumVotes` | 2026-12-30 |
| qualify | Sch. 1 r. 18, 50 (1) | The candidate to whom the majority of votes has been given is declared elected. | `ElectOnePerUnit` | 2026-12-30 |
| qualify | Sch. 1 r. 49 | Candidates with the same number of votes are decided between by lot. | `ElectOnePerUnit` | 2026-12-30 |
| form | s. 1 (1) PCA 1986 | No provision of its own: the members returned are the House. | `FormChamber(has_list_seats=False)` | 2026-12-30 |

The law has no phase `allocate`: nothing is divided among parties.

## Readings

**The 650 seats are not a number of the statute.** Section 1 (1) gives one member to each
constituency that an Order in Council describes. The Orders were not read here. That there
are 650 constituencies is taken from the published results of all five elections, so the step
counts the constituencies of the votes and names no number.

Schedule 2 of the Act of 1986 does name a number, but as a rule for the Boundary Commissions
that draw the constituencies, not for an election. From 16 February 2011 its rule 1 said 600,
and since 14 December 2020 it says 650 (Parliamentary Constituencies Act 2020, s. 5). The
elections of 2015, 2017 and 2019 returned 650 members while it said 600, because no Order
had put a review under that rule into effect.

**"The majority of votes" is read as the most votes.** Rules 18 and 50 (1) speak of the
candidate to whom the majority of votes has been given. Every published result gives the seat
to the candidate with the most votes, also where that is less than half.

**In force from 13 April 2010.** That is the day from which the publisher of the results
counts the constituencies of the election of 2010. The rules themselves are older. Elections
before that day are not on record, so no earlier version of the law is either. The
constituencies changed on 31 May 2024, by the same publisher's dates, and the rules did not.

## Not modelled

- Sch. 1 r. 50 (2): a constituency with one candidate, who is elected without a poll. The
  tally would hold no votes for it. None of the five elections has one.
- Sch. 1 r. 49: the candidate the lot falls on is treated as having one vote more. The run
  records the lot and leaves the count as it was. None of the five elections has a tie.
- Who may stand and who may vote, the nomination, the poll and the recount.
- By-elections, and a poll that is held later because a candidate died.

## Elections it is tested against

The general elections of 2010, 2015, 2017, 2019 and 2024 come out as published: the
constituencies won per party, and the winner of each of the 650 constituencies
(`tests/golden/uk/test_commons.py`). The members elected for no party, independents and the
Speaker, are the seats that remain.
