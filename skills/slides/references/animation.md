# Drawing a figure on the slide clock

Choose a timed figure for a chart whose geometry is already known in Python. Choose a custom scene when a decision or sequence changes the figure itself. In either case, draw the same marks for a given time on replay, backward navigation and seek.

## Timed figures in Python

`K.figure(drawing, description, bullets=(), *, stops=(), duration=4.4, view_box="0 0 1120 396")` wraps the drawing in an accessible SVG and places the observations in an HTML list beneath it. Dimensions and paths inside the SVG are in slide-space pixels. Supply axis titles with `data-axis="x"` and `data-axis="y"` and write the units into the titles. Use one horizontal time axis for every series being compared.

| Builder | Geometry and timing |
|---|---|
| `K.trace(key, points, color, width=2, *, before="", after="")` | Give it ascending-x pixel coordinates and a theme token such as `"position"`. Equal x coordinates form vertical steps. The clip edge reveals the line while a dot travels along it. Supply filled regions in `before` or event marks in `after` to reveal them with that edge. |
| `K.event_mark(x, y, color, shape="circle", size=4)` | Draw a circle, diamond, buy triangle or sell triangle. A triangle's tip is the actual observed price. Place its center or tip at the event time. |
| `K.direct_label(x, y, name, value="", *, color="ink", dy=0)` | Give the measured endpoint, series name and optional value. Set `dy` to separate neighboring labels. A short leader retains the measured anchor. |
| `K.trace_time(fraction)` and `K.reveal(t, markup)` | Map the fraction of the x range to seconds, then fade the supplied SVG group in at that instant. |
| `K.inset(box, anchor, drawing, *, at)` | Supply the detail panel's `(x, y, width, height)`, a measured point in the overview, and the drawing of the detail in parent coordinates. The panel and connector appear together at `at` seconds. |

A trace in a timed figure draws from 0.35 to 2.95 seconds. To place a tick or event at a particular x position on that sweep, use the same fraction of horizontal distance as the trace. On a log axis this is distance after the log transform. The enclosing HTML list begins to appear at 3.12 seconds, with the next item 0.42 seconds later.

```python
left, right = 80, 880
event_x, event_y = 480, 150
at = K.trace_time((event_x - left) / (right - left))
points = [(left, 210), (event_x, event_y), (right, 120)]
mark = K.event_mark(event_x, event_y, "hedge", shape="diamond")
line = K.trace("position", points, "position", after=mark)
tick = K.reveal(at, f'<text class="tick" x="{event_x}" y="320" text-anchor="middle">12:00</text>')
end = K.direct_label(right, 120, "Position", "300 units", color="position")
drawing = axes + line + tick + K.reveal(K.trace_time(1), end)
body = K.figure(drawing, "Position during the session.", stops=(at + 0.26,))
```

Here `axes` is the SVG for the panel's axis titles, gridlines and ticks. Use the final-frame locations for every mark. The clock changes their visibility and the length of the visible path. A `data-at` group fades in at its timestamp. A stop slightly after an onset gives the label time to finish appearing.

## Custom scenes in JavaScript

Register a scene through `Scenes.define`. The scene object specifies its duration, optional stops, optional view box, markup and an update function. The viewer calls `Scenes.mount(host)` on first use.

```js
Scenes.define("fill-sequence", {
  duration: 6,
  stops: [2, 4],
  viewBox: "0 0 1120 396",
  label: "A fill followed by a hedge",
  cues: [[0, "The order arrives."], [2, "The quote fills."], [4, "The maker hedges."]],
  markup(h) {
    return h.part("fill", '<circle class="dot k2" cx="360" cy="120" r="6"/>')
      + h.part("hedge", '<circle class="dot k4" cx="760" cy="220" r="6"/>');
  },
  update(svg, t, h) {
    h.show(svg, "fill", h.vis(t, 2));
    h.show(svg, "hedge", h.vis(t, 4));
  }
});
```

Include the file and its data when building the deck:

```python
d.data("orders", orders)
d.scene_js("fill_sequence.js")
d.slide("One Order Triggers A Hedge", K.scene("fill-sequence"))
```

The script can read `window.DeckData.orders`. Keep the simulated observations, stated numbers and plotted points from the same run. A stop ends a segment. Start revealing the idea before that stop if the speaker needs it fully visible while playback is paused.

The scene helpers are available in `markup(h)`, in `update(svg, t, h)`, and as `Scenes.helpers`.

- `part`, `q`, `show` and `move` address a named group. `move(svg, name, x, y, k)` translates and optionally scales it.
- `scale` and `scale.log` map data to pixels. `axes` draws a panel from scales, bounds, ticks and axis titles.
- `path` joins points, `smooth` draws a monotone curve, and `upto` interpolates the last point of a partial path. `at` returns a series value at a given x.
- `traceRenderer(group)` prepares a trace and returns a function of the reveal fraction. Supply an ascending-x path marked `data-head` inside the group. For multiple traces with different endpoints, set the same `data-x0` and `data-x1` on each group.
- `timedMarks(root)` collects descendants with `data-at`. Its `draw(seconds)` method applies their fades and `duration` gives the time of the last completed fade. Pass `xAt: value => seconds` to `axes` to assign tick onsets.
- `clamp`, `ease`, `lerp`, `vis` and `pop` give bounded interpolation and entrances. `blend` interpolates between equal-length point lists. `fmt` and `signed` format numeric readouts.

Use `scene.seek(t)` on a mounted scene or `window.deck.seek(t)` on the current slide to pause on a frame. Set the state from `t` on every call so seeking backwards restores the earlier geometry. At the last frame, the key observations, labels and ending cue should all be visible.

## Reading the example

Start in `examples/build_market_maker_day.py`. The opening depth chart distinguishes the maker's size from the rest of the book. The day chart preserves the main price path and links a short detail to the same fills. The inventory chart narrows the time domain so that individual position changes and hedge landings can be read. A separate scene in `examples/market_maker_scenes.js` gives the fills within one order their own steps. Horizontal spacing on that slide shows execution order.

Compare the two closing exhibits. The cumulative chart separates spread and the changing value of the position in a common dollar unit. The closing ledger needs only three rows and one after-fee result. Its labels and amounts are actual table cells.

## Inspect a build

Open a slide, call `deck.seek(deck.duration / 2)`, then seek backward and return to the same time. The dot, visible line, event marks and labels should all agree on both visits. Test the actual stops with the Next button. Inspect the final frame in `?static`, print and reduced motion. A slide should tell the same story in all three.
