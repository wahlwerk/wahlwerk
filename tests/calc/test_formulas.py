"""The formulas, on cases small enough to check by hand."""

from __future__ import annotations

from wahlwerk import calc


def test_the_majority_takes_one_seat_first_and_still_competes_for_the_rest() -> None:
    # 9 seats, 100 votes: a has 51 (4.59), b 30 (2.7), c 19 (1.71).
    # Plain: whole parts 4, 2, 1 and two seats left for b and c. a has the majority of
    # the votes and only 4 of 9 seats, so it takes one seat first; the last one goes to
    # the highest fraction of all three, which is c with 0.71.
    assert calc.compute_largest_remainder({"a": 51, "b": 30, "c": 19}, 9) == (
        {"a": 4, "b": 3, "c": 2},
        (),
    )
    assert calc.compute_majority_first({"a": 51, "b": 30, "c": 19}, 9) == (
        {"a": 5, "b": 2, "c": 2},
        (),
    )


def test_without_a_majority_of_votes_the_clause_changes_nothing() -> None:
    votes = {"a": 50, "b": 30, "c": 20}
    assert calc.compute_majority_first(votes, 9) == calc.compute_largest_remainder(votes, 9)


def test_exactly_the_share_passes() -> None:
    from fractions import Fraction

    assert calc.compute_passing_share({"a": 95, "b": 5}, Fraction(5, 100)) == ("a", "b")
