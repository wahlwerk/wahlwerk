"""Every part of the engine by itself, on numbers typed in by hand.

Run it with ``uv run python examples/parts.py``, or cell by cell. No part here needs a
law, an archive or a real election. A single step is run like a law of one step: with
``run_protocol``, given the facts it reads.
"""

# %%
from __future__ import annotations

from datetime import date
from fractions import Fraction
from functools import partial

from wahlwerk import Trace, calc, run_protocol
from wahlwerk.draw import draw_chamber, draw_disproportionality, draw_protocol, draw_shares
from wahlwerk.facts import Fact
from wahlwerk.model import (
    Chamber,
    Counts,
    Departure,
    Division,
    Hierarchy,
    Mandate,
    Reserve,
    ReserveList,
    Tally,
    TallyRow,
    UnitResult,
)
from wahlwerk.rules import (
    CHAMBER,
    DIVISION,
    EVENT,
    HIERARCHIES,
    MANDATES_UNIT,
    RESERVES,
    SEATS_TO_APPORTION,
    SIZE_CHAMBER,
    SIZE_MINIMUM,
    TALLY,
    AdmitEveryParty,
    ApplyThreshold,
    ApportionSeats,
    ApportionSeatsPerUnit,
    ApportionSeatsToUnits,
    CountBallot,
    CountBallotByCaucus,
    CoverUnitSeatsPerList,
    DecideByMajority,
    FillFromReserve,
    FormChamber,
    RaiseUntilLeastSeats,
    RepeatBallots,
    SetChamberSizePerUnit,
    SetLeastSeatsPerList,
    VacateSeat,
    compute_decision,
    get_counts_fact,
)
from wahlwerk.timeline import Timeline

VOTES = {"red": 470, "blue": 350, "green": 140, "grey": 40}
HALF = Fraction(1, 2)

# %% Seats from votes: plain numbers in, plain numbers out
passed = calc.compute_passing_share(VOTES, Fraction(5, 100))
SEATS, tied = calc.compute_sainte_lague({name: VOTES[name] for name in passed}, 10)
print("seats:", SEATS, "tied:", tied)
print("the same from a list:", calc.compute_sainte_lague([470, 350, 140], 10))

# %% Numbers that describe a result: how many parties count, and how much power each has
print("effective number of parties:", float(calc.compute_effective_number(VOTES)))
print("power:", calc.compute_banzhaf(SEATS))

# %% The same with a quota, a minimum or a bonus, and what each division breaks
droop = partial(calc.compute_largest_remainder, quota=calc.compute_droop_quota)
print("Droop quota:", droop(VOTES, 10))
print("at least one:", calc.compute_with_minimum(VOTES, 10, method=calc.compute_d_hondt))
print("a bonus:", calc.compute_with_bonus(VOTES, 10, method=calc.compute_d_hondt, bonus=6))
print("outside the quota:", calc.compute_outside_quota(VOTES, droop(VOTES, 10)[0]))

# %% One step of an electoral law: the threshold, with its trace
votes_by_party = Counts("list", "country", "party", {"country": VOTES})
threshold = ApplyThreshold(share=Fraction(5, 100), section="list", level="country")
trace = run_protocol([threshold], {get_counts_fact("list", "country", "party"): votes_by_party})
print("over the threshold:", trace.get_fact("list per country and eligible party"))
every = AdmitEveryParty(section="list", level="country")
assert threshold.get_stand_in() == every
trace = run_protocol([every], {get_counts_fact("list", "country", "party"): votes_by_party})
print("without a threshold:", trace.get_fact("list per country and eligible party"))

# %% A chamber where every seat is the seat of a unit: no lists, and nothing is divided
won = (UnitResult("north", "ann", "red", 40), UnitResult("south", "bob", None, 35))
form = FormChamber(has_list_seats=False)
trace = run_protocol([form], {MANDATES_UNIT: won, SIZE_MINIMUM: 2})
print("of units alone:", trace.get_fact("chamber"))

# %% A chamber without an election: only the seats
COUNCIL = Chamber(
    tuple(
        Mandate(f"{party}-{number}", party, None, f"{party} member {number}")
        for party, seats in SEATS.items()
        for number in range(1, seats + 1)
    )
).with_caucuses_by_party()
print("caucuses:", COUNCIL.get_seats_by_caucus())

# %% A vote in that chamber in one line: the counts and the majority that is asked for
counted = {"yes": 6, "no": 3, "abstain": 1}
print(
    "two thirds:",
    compute_decision(COUNCIL, counted, of="members", share=Fraction(2, 3), is_share_enough=True),
)

# %% The same by name and step by step: the ballot, the caucuses, the majority
choices = {m.id: "no" if m.party == "red" else "yes" for m in COUNCIL.mandates}
choices.update({"green-1": "abstain", "red-1": "abstain", "red-2": "abstain"})
motion = Division(
    body="council",
    day=date(2026, 1, 15),
    matter="motion",
    subject="A cycle path",
    options=("yes", "no", "abstain"),
    candidates=("yes",),
    ballots=({name: list(choices.values()).count(name) for name in ("yes", "no", "abstain")},),
    is_secret=False,
    choices=(choices,),
)
# the same votes pass under one majority and fail under the other
DECISIONS = {}
for of in ("votes_without_abstentions", "members"):
    ballot = RepeatBallots(
        block=(CountBallot(), CountBallotByCaucus(), DecideByMajority(of=of, share=HALF)),
        number_ballots=1,
    )
    trace = run_protocol([ballot], {CHAMBER: COUNCIL, DIVISION: motion})
    DECISIONS[of] = trace.get_fact("decision")
    print(f"majority of the {of}:", DECISIONS[of])
print("per caucus:", trace.get_fact("votes_by_caucus"))

# %% A member leaves and the next one of the list follows
LISTS = {"blue": ReserveList(None, date(2025, 9, 7), (Reserve("Zoe"), Reserve("Yan")))}
leaving = Departure(date(2026, 3, 2), "blue-2", "resignation", day_followed=date(2026, 3, 9))
rules = [VacateSeat(reasons=("resignation",)), FillFromReserve(left_party_since="election")]
start = Trace({"chamber": COUNCIL})
trace = run_protocol(
    rules, {CHAMBER: COUNCIL, EVENT: leaving, RESERVES: LISTS}, origins={"chamber": start}
)
print("follows:", trace.get_fact("succession"))

# %% The council from day to day
TIMELINE = Timeline("council", date(2025, 10, 1), start)
TIMELINE.add(trace)
for day in (date(2026, 3, 1), date(2026, 3, 2), date(2026, 3, 9)):
    print(day, "vacant:", sorted(TIMELINE.get_state(day).chamber.vacant))

# %% A drawing of it
drawing = draw_chamber(COUNCIL, colors={"red": "#c0392b", "blue": "#2c6fbb", "green": "#3d9a50"})
print("drawing:", len(str(drawing)), "characters of SVG")

# %% The same seats on opposing benches, a majority on the left and the others facing it
half = calc.compute_majority_needed(COUNCIL.size)
together = calc.compute_minimal_majorities(SEATS, half)[0]
benches = draw_chamber(COUNCIL, plan="opposing_benches", side_left=together, has_chair=True)
shape = draw_chamber(COUNCIL, side_left=together, has_seats=False)  # one shape per party
print("a majority:", " and ".join(together), "of", ", ".join(SEATS))

# %% The shares of the votes, and how far the seats stray from them
pie = draw_shares(VOTES, colors={"red": "#c0392b", "blue": "#2c6fbb", "green": "#3d9a50"})
bars = draw_disproportionality(VOTES, SEATS | {"grey": 0})
print("drawings:", len(str(pie)), "and", len(str(bars)), "characters of SVG")

# %% The steps of a rule, before any vote is counted
plan = draw_protocol(
    [
        threshold,
        ApportionSeats(method=calc.compute_sainte_lague, section="list", level="country"),
    ]
)
print("drawing:", len(str(plan)), "characters of SVG")

# %% Seats that are divided in each part of the country by itself
per_unit = run_protocol(
    [
        SetChamberSizePerUnit(seats=(("north", 3), ("south", 2))),
        ApportionSeatsPerUnit(method=calc.compute_d_hondt, section="list", level="district"),
    ],
    {
        get_counts_fact("list", "district", "eligible party"): Counts(
            "list",
            "district",
            "eligible party",
            {"north": {"red": 60, "blue": 30}, "south": {"red": 10, "blue": 40}},
        ),
        MANDATES_UNIT: (),
        HIERARCHIES: {
            "electoral": Hierarchy(
                "electoral", {"north": ("district", None), "south": ("district", None)}
            )
        },
    },
)
print("per unit:", per_unit.get_fact("entitlement_per_list"))

# %% Seats that go to the parts by their people, and a chamber raised to what each part owes
PARTS = Hierarchy(
    "electoral",
    {"land": ("land", None), "north": ("district", "land"), "south": ("district", "land")},
)
LIST_VOTES = Counts(
    "list",
    "district",
    "eligible party",
    {"north": {"red": 60, "blue": 30}, "south": {"red": 10, "blue": 40}},
)
raised = run_protocol(
    [
        ApportionSeatsToUnits(method=calc.compute_sainte_lague, kind="people", level="district"),
        ApportionSeatsPerUnit(method=calc.compute_sainte_lague, section="list", level="district"),
        SetLeastSeatsPerList(level="district"),
        RaiseUntilLeastSeats(method=calc.compute_sainte_lague, section="list", level="district"),
    ],
    {
        TALLY: Tally(
            [
                TallyRow("north", "people", None, None, None, 500),
                TallyRow("south", "people", None, None, None, 500),
            ]
        ),
        SIZE_CHAMBER: 6,
        SEATS_TO_APPORTION: 6,
        get_counts_fact("list", "district", "eligible party"): LIST_VOTES,
        MANDATES_UNIT: (UnitResult("north", "ada", "blue", 9),),
        HIERARCHIES: {"electoral": PARTS},
    },
)
print("least:", raised.get_fact("seats_least"), "chamber:", raised.get_fact("size_chamber"))

# %% Winners who are seated only as far as the list of their place covers them
cover = run_protocol(
    [CoverUnitSeatsPerList(section="person", level_unit="seat", level="district")],
    {
        Fact("entitlement_per_list", dict, "Seats."): {"red": {"north": 1}},
        MANDATES_UNIT: (UnitResult("n1", "ada", "red", 60), UnitResult("n2", "bo", "red", 40)),
        HIERARCHIES: {
            "electoral": Hierarchy(
                "electoral",
                {"north": ("district", None), "n1": ("seat", "north"), "n2": ("seat", "north")},
            )
        },
        get_counts_fact("person", "seat", "option"): Counts(
            "person", "seat", "option", {"n1": {"ada": 60, "cy": 40}, "n2": {"bo": 40, "di": 39}}
        ),
    },
)
seated = cover.get_fact("mandates_unit")
assert isinstance(seated, tuple)
print("seated:", [winner.unit for winner in seated])

# %% A party that divides its seats among its lists: again only numbers
print("among its lists:", calc.compute_largest_remainder({"north": 600, "south": 300}, 4))
