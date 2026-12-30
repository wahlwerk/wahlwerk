# Drawing

`wahlwerk.draw` draws what a run found. It reads a chamber, a protocol or plain numbers, works
out no seat, and needs nothing but the standard library. Figures of an analysis, with axes and curves, are made
in `wahlwerk-execute`.

```python
from wahlwerk.draw import draw_chamber, draw_chamber_card
from wahlwerk.systems.de import PARTY_COLORS

chamber = trace.get_fact("chamber")
draw_chamber_card(chamber, title="Landtag 2026", colors=PARTY_COLORS)     # in a notebook
draw_chamber(chamber, colors=PARTY_COLORS, majority=42).save("figures", "landtag")
```

## Seating plans

How the seats stand is a setting of the drawing, because parliaments differ in it:

```python
draw_chamber(chamber, plan="horseshoe", has_chair=True)
draw_chamber(chamber, plan="opposing_benches", side_left=["cdu", "spd"])
```

| `plan` | The seats stand | The parties go |
| --- | --- | --- |
| `semicircle` | in half rings around the chair | from its left to its right |
| `horseshoe` | in half rings with straight legs | up the left leg, around, and down the right one |
| `circle` | in full rings, with no chair in front | round with the clock, from the bottom |
| `opposing_benches` | in two blocks across an aisle | up the left block and down the right one |
| `classroom` | in straight rows that face the chair | from its left to its right, by columns |

`side_left` names parties that sit together on the left of the chair, such as those of a
majority; the others follow. With `majority` a line is drawn after the seat that completes it, so
both together show how far a majority reaches. The line runs through the gaps and touches no seat, so
of every seat it is plain on which side it is. Each piece of it lies on the midline between two seats,
one from each side, and where that midline meets the next one the line turns into it. A midline that it
can do without is left out, and two that are almost the same are drawn as one. At both ends the
line is longer than the seats reach, by 0.8 of a seat's radius, and its corners are round, by 0.4
of it. In a circle it also runs around the free floor and out at the bottom, because a ring is parted only by two
borders. On opposing benches the parties of `side_left` have
the left bench for themselves, and then the two sides can differ in length. Without it each has one
half of the seats.

`has_seats=False` leaves the single seats out. Each party is then one plain shape along the rows, as
long as its share of the seats, with their number on it where there is room. A plan says where its
rows run with `bands` and `band_depth`; a plan of your own without them can only be drawn with seats.

A plan is a function from a number of seats to their places (`SeatLayout` in
`wahlwerk.draw.seating`). A plan that is not in the table, such as benches with a third block
across the end, is handed in as a function of your own: `plan=compute_my_plan`. The drawing
itself does not change for it. In all plans the chair is at the bottom, and the number of seats
stands on the free floor.

Every plan has a frame (`Frame`): the room of the drawing, its floor, and the place and size of the
number. It does not depend on the number of seats, on a majority or on who sits left, so
from one drawing to the next only the seats change. Semicircle and opposing benches have the same frame,
and can stand side by side. A plan of your own without a frame is drawn as large as its seats need. On
opposing benches the seats keep their size as long as neither side has more than two thirds of them.

`has_words=False` leaves out the words "seats" and "majority", for a page that says them in its own
language.

The plan is a drawing and no claim about a real chamber: which plan a parliament uses is not on
record in the archive.

Two questions are kept apart: where the seats stand, and which party gets which of them. The
first is the plan. The second is answered in the simplest way: each party gets the seats that
follow each other in the order of the plan, so it sits together. Who gets which block is argued
about in real chambers, and `Hales.CongressSeatAllocation.2019` treats it as an optimisation: with
the places given, each party sits as closely together as possible (its models in sections 3 and
4), and rules such as a side of the chamber or a number of front seats are constraints. It
measures closeness along the seats that are neighbours, and notes that two banks with an aisle
between them fall into two parts that do not connect (its section 1); its case is the Congreso de
los Diputados of Spain. That is not
built. It would be a second function between the plan and the drawing, and would change neither.

## Drawings of numbers

Two drawings take numbers by name and need no chamber:

```python
from wahlwerk.draw import draw_disproportionality, draw_shares

draw_shares({"red": 47, "blue": 30, "green": 23})              # a pie with a label at each slice
draw_disproportionality({"red": 47, "blue": 53}, {"red": 5, "blue": 5})
```

In the second a bar is as wide as the share of the votes, and as high as the share of the seats
less that of the votes. Labels never cover each other; if there is no room, an error says so.

The steps of a law are drawn from its protocol, before anything has run:

```python
from wahlwerk.draw import draw_protocol
from wahlwerk.systems.de import LWG_2021

draw_protocol(LWG_2021.protocol)
```

It lists the steps from top to bottom, with a hairline between two phases. Each step has its
number, its name as in the trace, the settings the law chose, and its provision. A setting
left at its default is not named. The steps inside a loop stand to the right of it, beside an
arrow that leads back to the first of them, and are numbered 6.1, 6.2 and so on. What a step
reads and writes is in its tooltip. In the file each step is a group with an id, such as
`step-6-2`, so that a page can link to it.

## Rules

- **A drawing decides nothing.** Which majority is marked is handed in, because the law
  says which one counts.
- **Colours belong to a country** and are handed in. The order of the colours is the
  order from left to right. It is a convention and not the seating of the chamber.
- **Ink before width.** Every line is 0.6 to 2 px wide. What matters less is fainter, not
  thinner. The parties are the only strong colour.
- **One face, one size.** Every label is set in Source Sans 3 at 14 px. It can be read at that size;
  the 11 px of the first drawings could not. The one exception is the number of seats: it is what
  the drawing says first, so it fills the free floor.
- **Labels can be read.** Every ink of a label has a contrast of at least 4.5 to 1 on the
  paper, the card and the dark page. A test calculates it. Lines may be fainter.
- **Light and dark.** On a screen a drawing follows the theme. A saved file has the light
  colours written in, so that a drawing program can read it.
- **A saved drawing is drawn again, never edited.** The same chamber gives the same file.

## Not built yet

Half pies and sketches. The first ui had them; they
come back when the site is rebuilt on the trace (stage 6 of [the plan](plan.md)).
