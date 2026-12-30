# Drawing

`wahlwerk.draw` draws what a run found. It reads a chamber or plain numbers, works out no seat, and
needs nothing but the standard library. Figures of an analysis, with axes and curves, are made
in `wahlwerk-execute`.

```python
from wahlwerk.draw import draw_chamber, draw_chamber_card
from wahlwerk.systems.de import PARTY_COLORS

chamber = trace.get_fact("chamber")
draw_chamber_card(chamber, title="Landtag 2026", colors=PARTY_COLORS)     # in a notebook
draw_chamber(chamber, colors=PARTY_COLORS, majority=42).save("figures", "landtag")
```

Two drawings take numbers by name and need no chamber:

```python
from wahlwerk.draw import draw_disproportionality, draw_shares

draw_shares({"red": 47, "blue": 30, "green": 23})              # a pie with a label at each slice
draw_disproportionality({"red": 47, "blue": 53}, {"red": 5, "blue": 5})
```

In the second a bar is as wide as the share of the votes, and as high as the share of the seats
less that of the votes. Labels never cover each other; if there is no room, an error says so.

## Rules

- **A drawing decides nothing.** Which majority is marked is handed in, because the law
  says which one counts.
- **Colours belong to a country** and are handed in. The order of the colours is the
  order from left to right. It is a convention and not the seating of the chamber.
- **Ink before width.** Every line is 0.6 to 2 px wide. What matters less is fainter, not
  thinner. The parties are the only strong colour.
- **One face, one size.** Every label is set in IBM Plex Mono at 11 px.
- **Light and dark.** On a screen a drawing follows the theme. A saved file has the light
  colours written in, so that a drawing program can read it.
- **A saved drawing is drawn again, never edited.** The same chamber gives the same file.

## Not built yet

Half pies, the drawing of a law as a protocol, and sketches. The first ui had them; they
come back when the site is rebuilt on the trace (stage 6 of [the plan](plan.md)).
