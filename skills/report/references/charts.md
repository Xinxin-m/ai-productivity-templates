# Charts

Charts in a report are inline SVG, drawn either at build time by the renderer or at load time
by the page's own script from the embedded JSON. No chart library is loaded at read time, so
the file works offline.

## What a chart must do

- **Answer one question, stated in its caption.** The caption says what to see ("Slow
  wallets keep a positive maker markout past two hours; fast wallets turn negative within a
  minute"), then the units, what one mark is, and the sample. A caption that restates the
  axis labels is wasted.
- **Draw the comparator on the same axes.** The group and its benchmark, winners and
  losers, before and after, maker and taker: one panel, one scale, distinguished by color or
  line style. Two separate panels with separate scales invite a wrong comparison.
- **Small multiples share their axes** within a view, and the caption says so. When a
  control switches the view (middle 50% to middle 90%, bps to USD), compute a fresh axis for
  the new view, shared again across its panels.
- **Charts read together use the same filters, bins and horizons.** A bps chart and a USD
  chart of the same fills sit one above the other with the same columns.
- **Show the noise.** When the claim is "flat" or "no difference", draw the interval or the
  plus or minus 2 over root n band.
- **Signed scales keep zero and the losses.** A log option on signed data uses a signed log
  (symmetric log) so negative values stay visible, and one scale control switches both axes.
- **A share gets a level companion**: show the dollars or counts behind a percentage.
- **Concentration** is a cumulative-share-by-rank curve or top-1, top-5, top-10 shares on
  one scale.
- **Gaps stay gaps.** Missing values break the line; they are never drawn as zero.

## Marks and labels

- Lines for horizons and time; dots for measured points; bars for group totals; a range bar
  (P25 to P75 with a P50 tick, optional P5 to P95 whisker) for distributions; a single-hue
  gradient for volume heatmaps and a diverging pair around zero for signed heatmaps.
- Label lines at their ends rather than in a distant legend. When points are labelled
  (horizon dots), label as many as fit without overlap and skip the rest; the hover readout
  shows them all.
- A hover or tap on an x position shows a readout ranking the groups at that position, with
  more precision than the axis.
- A legend chip uses exactly the color of its series. A group keeps its color in every
  chart and table on the page.
- Time-horizon axes (10 s to 7 days) are log-spaced with a few labelled ticks (10s, 1m, 30m,
  2h, 1d, 7d).
- Axis titles carry units ("Markout (bps)"). Gridlines are hairlines in `--rule`; the zero
  line is slightly stronger.

## Colors and theme

- Read colors from CSS variables. Inline SVG can use `style="stroke:var(--s1)"` or classes,
  and then a theme change needs no redraw.
- If a script computes colors (interpolated gradients, opacity by value), read the tokens
  with `getComputedStyle(document.documentElement).getPropertyValue("--s1")` inside the draw
  function, and redraw on both theme paths:

```js
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", drawAll);
new MutationObserver(drawAll).observe(document.documentElement, {attributes: true, attributeFilter: ["data-theme"]});
```

- The series ramp is data ink only: lines, dots, bars, legend chips. Never on boxes,
  borders or headings.

## Size and layout

- Set the SVG `viewBox` width close to the width the chart is shown at (about 1040 units for
  a full desktop column, about 520 for a half-width panel). A small viewBox scaled up makes
  10 px tick labels render at 20 px.
- `width:100%; height:auto` on the SVG. On a phone, a chart that cannot shrink (a wide
  heatmap) scrolls inside its own wrapper with a one-line "scroll sideways" cue.
- One figure per row, except small multiples that are compared directly.
- A figure sits where the text first cites it and stays there across versions.

## Minimal line chart

```js
function lineChart(host, {xs, series, yLabel, W = 1040, H = 320}) {
  const m = {l: 56, r: 90, t: 12, b: 34};
  const vals = series.flatMap(s => s.y).filter(v => v != null);
  const lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
  const x = i => m.l + i * (W - m.l - m.r) / (xs.length - 1);
  const y = v => H - m.b - (v - lo) * (H - m.t - m.b) / (hi - lo || 1);
  const path = s => s.y.map((v, i) => v == null ? null : `${x(i)},${y(v)}`)
    .reduce((d, p, i, a) => p ? d + (i && a[i - 1] ? "L" : "M") + p : d, "");
  host.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${yLabel}">
    <line x1="${m.l}" x2="${W - m.r}" y1="${y(0)}" y2="${y(0)}" style="stroke:var(--muted)"/>
    ${series.map(s => `<path d="${path(s)}" fill="none" style="stroke:var(${s.color});stroke-width:2"/>
      <text x="${W - m.r + 6}" y="${y(s.y.at(-1) ?? 0)}" style="fill:var(${s.color});font-size:12px">${s.name}</text>`).join("")}
    ${xs.map((t, i) => `<text x="${x(i)}" y="${H - 10}" text-anchor="middle" style="fill:var(--muted);font-size:11px">${t}</text>`).join("")}
  </svg>`;
}
```

Extend it rather than adding a library: ticks, a readout on `pointermove`, label collision
checks, a band (`<path>` between two series).
