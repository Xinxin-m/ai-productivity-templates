---
name: slides
description: Build a self-contained HTML slide deck with Georgia titles, editable text, directly labeled charts and click-stepped scenes. Includes a reproducible market-making example.
---

# Slides

Use this kit for a talk, results meeting or visual explainer. A Python script reads the evidence and writes one HTML file. The audience can open it offline. The builder uses the Python standard library, and the viewer uses browser APIs.

## Build the worked example

Run this command from the skill directory.

```sh
python3 -B examples/build_market_maker_day.py
```

Open `examples/market-maker-day.html`. The ten slides follow one simulated day trading a fictional token, XYZ. They connect the opening order book to the price and fills, zoom into a hedge, compare markouts and reconcile the closing balance. The builder uses the simulator's default seed of 4. Checks in the builder tie the headlines and dollar amounts to that run.

## Design a slide

1. Write down who will see the deck, how much time they have and the question they need answered. Read the titles in order before drawing the exhibits. Give each finding a short Title Case heading.
2. Give each slide one exhibit. Draw it for a 1120 px content width on the 1280 × 720 stage. Two panels can share one exhibit when one locates or explains the other, as the two-minute detail does on the day chart.
3. Put the title directly above the exhibit. The kit centers the exhibit and its observations in the remaining space. Keep the cover simple. A corner page number appears on every slide.
4. Label axes in their units. Place series names beside the data. For dense time series, use a short window or a linked detail. Show dot, line, event marks and time ticks together at intermediate frames.
5. Write up to five short observations below an exhibit. Use real headings, list items, definitions and table cells so an editing layer can address them. Reserve SVG text for chart labels. Put data provenance and presentation notes in `notes=`.
6. Compute all reported values before rounding. For a title that depends on a sign, ordering, count or threshold, check that condition in the builder. Include the accounting identity when a chart decomposes a total.

## Theme

`template/theme.css` controls both themes. The stage has an inset hairline, 80 px side margins and warm paper. Titles use bold Georgia at 45 px, with an 80 px cover title. Body text uses a local sans face at 23 px. Direct labels use about 19 to 21 px. Large amounts use lining, tabular sans numerals.

Change `--paper`, `--ink`, `--accent`, the `--fs-*` type sizes and the `--pad-*` margins in the theme. The data slots `k1` through `k8`, `k0` for a neutral comparison and `kink` for ink also work with the chart and table builders. Keep one meaning per color throughout a deck. In the example, blue means maker buys, rust means sells, violet means inventory, ochre means hedges, green means captured spread and berry means informed takers. Signs indicate gains and losses.

## Author with the kit

The example below builds a small deck when run from this skill's directory.

```python
import sys
sys.path.insert(0, "template")
import deck_kit as K

d = K.Deck("Orders At The Open")
d.title("Orders At The Open", who="Research Team")
rows = [["3", "120"], ["5", "200"], ["8", "300"]]
body = K.tbl(["Distance (bp)", "Posted size (units)"], rows, text_cols=0)
d.slide("Size Increases With Distance", body, notes="These are synthetic orders.")
d.write("deck.html")
```

| Exhibit | Builder |
|---|---|
| Lines with endpoint names, bands or labeled observations | `line_chart(series, xlabel, ylabel, xticks, yticks, xrange, yrange, ...)`. Each series supplies `name`, `cls` and `pts`. Use `xlog=True` for a log x-axis and `zero=True` for a zero reference. |
| Cumulative contributions | `waterfall(steps, xlabel, ylabel, yticks, yrange)`. Each step supplies a name and a signed value, or `total=True` for a subtotal. |
| Timed figure with a detail or event marks | `figure(drawing, description, bullets=(), stops=...)` takes SVG markup. Compose it with `trace`, `event_mark`, `direct_label` and `inset`. Schedule labels with `trace_time` and `reveal`. |
| Equation | `eq` with `defs`, or `equation_terms(terms, definitions)` for a sum with a caption beneath each term. Define the units and symbols on the slide. |
| Closing balance | `balance(rows, result, caption, bullets=())` places one display amount beside an HTML ledger. |
| Table or bullet list | `tbl(header, rows)` and `bullets(items)`. `hl` emphasizes a table cell. Lists and conventional equation definitions build automatically. Use `build=False` to show them immediately. |
| Custom scene | `d.data(name, obj)` embeds simulation data as JSON. `d.scene_js(path)` includes the scene implementation. `scene(id)` mounts it on a slide. |

The builder accepts inline bold, italic, subscript and superscript text. Register a short hover definition with `K.define(key, words)` and use `[[key|label]]` in the copy. The builder checks the title and bullet limits. Method signatures and return values are in `template/deck_kit.py`. For timed SVG geometry and custom scene code, read [the animation reference](references/animation.md).

## Viewer and editing API

The viewer fits the full slide to the window and reserves room for the controls. Use the Slideshow button for full-window playback. A click on the right advances a step, a click in the left fifth goes back, and moving the pointer shows the controls. Outside a slideshow, clicks on slide content are available for editing and commenting. Navigation shortcuts ignore keys typed into editable text and form controls.

| Control | Behavior |
|---|---|
| Right arrow, Space, Next | During a scene segment, jump to its stop. At a stop, play the next segment. After its end, advance a slide. |
| Left arrow, Previous | Return to the previous stop or slide. |
| R / E | Replay / show the finished frame. |
| T / N | Toggle theme / speaker notes. |
| F or P / Esc | Present from the current slide / exit. |

The public interface is `window.deck`.

- `present()`, `exit()` and the Boolean `presenting` control slideshow mode. The viewer button is `#controls [data-act=present]`.
- `next()`, `prev()`, `go(i)` and `replay()` control playback and navigation. `index` and the argument to `go` are zero-based. `count` is the number of slides.
- `seek(seconds)` pauses at a reproducible frame on the current slide. `time` and `duration` report seconds.
- Listen on `window` for `deck:present`, `deck:exit` and `deck:slide`. `event.detail.index` identifies the current slide.
- `#5` opens the fifth slide. `?theme=dark` selects dark mode. `?static`, print and the system reduced-motion setting show completed builds.

## Verify before sharing

Check the example from the same directory.

```sh
python3 ../slide-review/scripts/check_deck.py examples/market-maker-day.html
```

The checker uses Playwright and headless Chromium. Review every slide in light and dark at full size and at phone width. Inspect intermediate frames, click through the stops, and enter and exit slideshow mode. Check that the text, totals and final frame still make sense when printed. See [slide review](../slide-review/SKILL.md) for the mechanical checks and fresh-reader pass.
