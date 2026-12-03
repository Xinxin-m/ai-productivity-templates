# Report blocks and embedded data

No example report ships with this skill. Build the page from these blocks, in this order, and
keep the element ids stable so each script finds what it reads.

## Blocks, top to bottom

| Block | Element ids | Controls |
|---|---|---|
| Header | `.eyebrow`, `h1`, `#sample-line`, `#sample-status` | Radios or selects for the sample (market, window, cohort). They drive every section below. |
| Verdict | `#verdict` | Static text; hidden when the sample is not the default. |
| KPI tiles | `#scope-tiles` | Scope select; the bar stays at the top while scrolling. |
| Distributions | `#distributions-figures` | Measure, unit, percentile range, horizon. Quantile bars per group. |
| Ranked units | `#top-table` | Weighting. Each row is a button that expands its detail rows. |
| Concentration | `#concentration-chart`, `#group-table` | Group by, sort by; a click on a group label fills a detail panel. |
| Curves by horizon | `#curve-charts` | Dates, horizon, measure. Hover or tap a horizon for the ranked readout. |
| Method and sources | two closed folds | None. |

A section is a heading, a one-line sample note, its own controls, then the exhibit. See
`controls.md` for the state-and-render pattern.

## Embedded data

One `<script type="application/json" id="...">` block per exhibit family, read with
`JSON.parse(el.textContent)`. Write `</` as `<\/` inside the block.

| Block id | Read by | Shape |
|---|---|---|
| `style-data` | distributions, ranked units, concentration | `scopes.<scope>` each with `overall`, `cells[]`, `dimensions`, `top[]`, `size`. |
| `curve-data` | curves by horizon | `horizons`, curves by group, role and horizon. |

Distributions are quantile arrays `[n, p5, p25, p50, p75, p95]`. A group without the array is
skipped by the chart, which is how small groups drop out. A missing scope or horizon disables
its option instead of drawing an empty panel.

## Replacing the content

- Write each JSON block in the same shape from your analysis script and replace the block's
  text. Keep the ids: the scripts find every element with `getElementById` and do not guard
  against a missing one. Deleting an element a script reads throws on load, so delete its
  lookup in the script too.
- Your units can be anything with a group label, a size and a result: funds, desks, products,
  experiments. Rename the group labels in the data.
- Static text written at build time: header, verdict, fixed tables and their notes, and the
  method and sources folds. Everything else is drawn by the scripts on load and on every
  control change.
- Dates shown in sample lines are constants at the top of each section script.
- Light and dark come from `prefers-color-scheme`; there is no theme button.

## Time-series input

For an event study or a long series, put the series in columnar arrays (zigzag integers in
byte planes, gzipped, base64), decoded on demand with `DecompressionStream`, and keep tables
and small charts as pre-rendered HTML and inline SVG. Switch panels with `data-*` attributes
on a select value (for example `data-horizon` and `data-unit`), so CSS shows one panel at a
time and no script redraws.

Markout of fill $i$ at horizon $h$:
$M_{i,h} = s_i\,\eta_i\,V_i + q_i\,V_i\,(m_{t_i+h}/m_{t_i} - 1)$, reported in bps as
$10^4 \sum_i M_{i,h} / \sum_i V_i$. $V_i$ is fill notional in USD; $q_i = +1$ for a buy and
$-1$ for a sell; $s_i = +1$ for a maker and $-1$ for a taker; $\eta_i$ is the half-spread;
$m_t$ is the midpoint at time $t$; $t_i$ is the fill time. The first term is execution, the
second is timing.
