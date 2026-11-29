# Illustrations: flow charts and diagrams

A diagram shows how a few things connect: a mechanism, a pipeline, how a sample was built, a
decision rule. It is not a data chart (see `charts.md`). The reader sees it once and must get
the sequence without help.

## Plan before drawing

1. **Write the one sentence the diagram says.** If it takes three sentences, it is two
   diagrams.
2. **List the boxes**, each a short title (at most about 6 words) and at most one or two
   sentences. For each box, ask what the reader loses without it; cut the ones with no
   answer.
3. **Name the kinds of box** (2 to 5) and **the kinds of link** (1 to 3). These become the
   colors and the line styles.
4. **Pick the reading direction**, left to right for a sequence, and number titles in
   reading order when the order matters.
5. **Place columns so most arrows are short and point forward.** A feedback arrow or an
   alternative explanation is the exception and is drawn as one.

## What each visual element means

| Element | Carries | Rule |
|---|---|---|
| Color | The kind of box | One hue per kind, light fill with a darker border of the same hue, 5 kinds at most |
| Dashed border | A box of another standing (an alternative explanation, something not observed) | Same hue as its kind, or grey |
| Shape | The function of a step | Rounded box by default; pill for a start or end; diamond only for a yes or no decision |
| Line style | The kind of link | Solid for the main or claimed link, dotted for a mechanical one, dashed for a competing or common cause |
| Arrowhead | Direction | One head, at the target |
| Arrow label | What the link is, in 2 to 7 words | Leave the arrow bare when the two boxes already say it |
| Legend | Only what needs decoding | One line under the diagram, listing only the kinds and links drawn |

Arrows are neutral grey; the color budget belongs to the boxes. Position is meaning too:
boxes in one column happen together or are alternatives, the next column comes later.

## Cut what is said twice

- A body that restates its title.
- An arrow label that repeats a box.
- The same fact in two boxes, or the same label on two arrows.
- A legend entry the labels already explain, and a caption that walks through the boxes
  again. Text beside the diagram adds what the diagram cannot show.
- Words that carry no fact ("process", "phase", "step"), icons, shadows, gradients, frames.

## Size

- Draw the canvas at the width it is shown: about 880 units for a report column, so one unit
  is about one pixel. Box titles 18 px, body 16 px, arrow labels 14 px; never below 17, 15
  and 13.5 px as shown.
- Padding inside a box about 7 px vertical and 9 px horizontal; a box is as tall as its text.
- Boxes cover about 40% of the canvas. At most about 12 boxes, 22 words in a body, 8 words
  on an arrow. When it does not fit, cut words, then boxes, then split into an overview and
  a chain. Shrinking the type is never the fix.

## The kit

`assets/flowcharts/flowchart_kit.py` draws a diagram from one Python dict as static inline
SVG with its legend, and checks it. `assets/flowcharts/example_chart.py` holds two worked
specs (a 10-box story chart and a 5-box chain, both made-up content); copy it and replace
the content.

```python
import sys
sys.path.insert(0, "assets/flowcharts")
import flowchart_kit as fk

SPEC = {
  "kinds": {"state": {"color": "grey", "label": "State"},
            "action": {"color": "green", "label": "A firm's own response"}},
  "links": {"link": {"style": "solid", "label": "Hypothesised link"}},
  "nodes": [{"id": "s1", "x": 0, "cy": 60, "w": 230, "kind": "state",
             "title": "1. Funding shock hits", "body": ["Funding costs rise for every firm."]},
            {"id": "a1", "x": 390, "cy": 60, "w": 230, "kind": "action",
             "title": "2. Draw on cash", "body": ["Pays from reserves; the buffer shrinks."]}],
  "edges": [{"from": "s1", "to": "a1", "label": "costs hit cash"}],
}
spec = fk.fit(SPEC)                         # sets each box height to its text (needs Playwright)
fk.check(spec, width=880, height=None)      # type size, overflow, overlaps, empty boxes, repeats
fragment = fk.render(spec, cid="fc-sequence", fill=False)   # paste into the report
```

- Add `fk.CSS` to the report's `<style>` once, and `fk.FONT_LINK` to its head. The text is
  measured in Inter; the CSS falls back to system fonts, which may wrap differently, so check
  the result in the browser.
- `render()` and `lint()` use only the Python standard library. `fit()`, `check()`, `png()`
  and `build()` measure the text in headless Chromium and need Playwright.
- Hues: grey, green, blue, orange, purple, teal, red. Shapes: box, pill, diamond. Edge
  fields: `fs`/`ts` (side: l, r, t, b), `ff`/`tf` (position along the side, 0 to 1), `via`
  (routing points), `lf` (label position along the line), `side` and `below` (label
  placement). The full field list is at the top of the kit.
- Light and dark: the diagram follows `prefers-color-scheme` and `data-theme="dark"` on
  `<html>`, like the report tokens.
- `check()` fails on type under the floors, overflow, a box more than a quarter empty,
  overlapping boxes, an arrow through a box, overlapping labels, two boxes with the same
  text, and a kind without a legend label. Fix the diagram; do not lower a threshold.
- `python3 assets/flowcharts/example_chart.py out/` builds both examples as HTML and PNG.

## Before delivering

- [ ] The diagram says one sentence, and every box and arrow is needed for it.
- [ ] `check()` passes at the width it is shown.
- [ ] Each color, shape and line style means one thing; the legend lists exactly those in use.
- [ ] Nothing is said twice.
- [ ] Opened and read in light and dark.
