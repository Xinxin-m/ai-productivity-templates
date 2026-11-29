---
name: report
description: Turn analysis results into a one-file interactive HTML report. Answer first, KPI line, controls, equation before table, comparator charts, light and dark, phone check.
---

# Report

A report is one HTML file that answers one question with numbers. It opens from disk
(`file://`) with no server and no build step, carries its data inside the file, follows the
reader's light or dark setting, and reads on a phone. Readers change a sample, a grouping or
a sort and every exhibit on the page follows.

Two original reports in the repository’s `examples/` directory show the design and interactions. The hosted links also work when this skill is installed on its own.

| Template | Use it for |
|---|---|
| [Hyperliquid market-maker PnL](https://xinxin-m.github.io/ai-productivity-templates/examples/hyperliquid-market-maker-pnl.html) | A cross-section on public Hyperliquid data: 1,220 market-making wallets compared by speed, sidedness and quote distance, with a sample selector, group-by and sort controls, expandable rows, distributions and markout curves by horizon. |
| [Trading around HYPE price surges](https://xinxin-m.github.io/ai-productivity-templates/examples/hyperliquid-surge-trading.html) | An event study on public Hyperliquid data with before, during and after windows, maker and taker markouts, and wallet-level detail. |

`references/templates.md` describes the report blocks, embedded data and controls,
and how to swap in your own data. Open a template in a browser before reading its source.

## Workflow

1. **Write the question and the answer first.** The title is the question. The answer is one
   to three bullets a reader can stop after. If you cannot write them, the analysis is not
   finished.
2. **Shape the data.** The analysis script writes one JSON object per exhibit family: flat
   rows, readable keys, `null` for missing (never `NaN`), numbers rounded to the precision
   the page shows. Formatting belongs to the page, not the JSON. See
   `references/data-and-size.md`.
3. **Build from a script.** A small renderer reads the JSON and the template parts and writes
   the HTML. Rebuild after every change; never hand-edit the built file, because the next
   build loses the edit.
4. **Write the page in the order below**, then cut. Every block that does not change what the
   reader concludes goes into a fold or out of the page.
5. **Verify** with `references/verification.md`: headless browser, no console errors, every
   control exercised, screenshots at 1440 px and 390 px in light and dark.
6. **Report** the file path, its size, the checks run and anything not verified.

## Page order

| Block | Carries |
|---|---|
| Header | Eyebrow (topic and result date), the title as a question, the sample line (units, window, source), the top-level sample controls. |
| Verdict | One to three bullets: the answer, the contrast it rests on, the main limit. Each bullet holds the one or two numbers it needs. |
| KPI line | Three to five numbers for the selected sample, each with a label and the comparison it comes from. One line of tiles or one sentence. |
| Sections | In story order. Each opens with its heading (a question or a claim), a one-line sample note, its own controls, then the exhibit. |
| Method and sources | Sample construction, definitions, exclusions, caveats, each in its own closed fold. |

Rules for the order:

- The main exhibit appears in the first screen after the verdict. Do not put a row of section
  links between the verdict and the first exhibit; it pushes the result down and duplicates
  the headings.
- Inside a section: takeaway, controls, equation and symbol list, table, chart, then the
  definitions fold. Do not interleave bullets, folds and tables.
- A side with no data gets a one-line note, never an empty panel.
- About 1,000 to 1,300 visible words with every fold closed.

Details and wording rules: `references/page-and-words.md`.

## Controls

- **One sample selector drives the whole page.** When the reader changes the coin, market,
  window or cohort at the top, every table, chart, KPI and sample line below follows. A
  section with its own extra filter says so next to the filter.
- **Keep one state object and one render function per section.** Every control writes to the
  state and calls render; nothing else touches the DOM. This is how controls stay consistent.
- **Group-by and sort** re-render the same rows; the current sort is visible in the control,
  and the sort key is stated in the caption.
- **Expandable rows** are buttons with `aria-expanded`; the detail opens in place under the
  row. A wallet, firm or family row opens its member rows or its per-market table.
- **An option that does not apply is disabled or hidden, with a note**, never silently
  ignored. A combination with no data shows a status line.
- **A dialog closes on Escape and on a click outside it.**
- Defaults are stated: equal weighting, the window, the horizon.

Patterns and code: `references/controls.md`.

## Equations and tables

- **The equation comes before the table it produces**, with a symbol list right under it:
  every variable, its unit, and what a positive value means. No symbol appears in a table
  that was not defined first.
- A number from a model shows its model: dependent variable, regressors, fixed effects,
  clustering, N.
- Tables use tabular numerals, right-aligned numbers, the unit in the header, the sort key in
  the caption. Mark key entries in bold accent text with no fill. Significance is weight
  (bold or dimmed), never a second hue.
- Every table has a **definitions fold** (`<details>`) directly under it: what one row is,
  each column in words and as a formula, coverage, and the sample.
- Fold a table unless a first-pass reader would lose a conclusion without it.

Details: `references/tables-and-equations.md`.

## Charts

- **Draw the comparator on the same axes.** Winners and losers, group A and group B, before
  and after, the benchmark: one panel, one scale. Small multiples share their axes, and the
  caption says so.
- Align charts that are read together on the same filters, bins and horizons.
- Show the noise band or interval when the claim is "no difference".
- Label lines at their ends or label as many points as fit without overlap; a hover or tap
  readout gives full precision.
- A share chart gets a level companion. A gap in the data is a gap, never a zero.
- The caption says what to see, then the units and the sample.
- Colors come from CSS variables read at draw time, and every chart redraws when the theme
  changes.

Details and the SVG patterns: `references/charts.md`.

## Look: light and dark

- Tokens only: `--bg`, `--surface`, `--surface-2`, `--ink`, `--sec`, `--muted`, `--rule`,
  `--accent`, `--accent-soft`, a series ramp for data ink, `--pos` and `--neg` for signed
  values. Defined three times with the same names: `:root` (light), `@media
  (prefers-color-scheme: dark)` on `:root:not([data-theme="light"])`, and
  `:root[data-theme="dark"]`.
- One accent hue for links, folds and highlights. The series ramp appears only on lines,
  dots, bars and their legend chips. A group keeps its color in every section.
- Headings stand out by size, weight and whitespace, never by filled bars. Controls sit
  unboxed on simple dividers.
- Dark mode is a neutral near-black with grey surfaces.
- On a phone the page is one column; wide tables scroll inside their own wrapper and the page
  never scrolls sideways.

Details: `references/theme.md`.

## Data inside the file

- Embed data as `<script type="application/json" id="...">` blocks and read them with
  `JSON.parse(el.textContent)`. Escape `</` as `<\/` when writing them. `fetch()` of a local
  file fails under `file://`; do not use it.
- Long numeric series (minute bars, per-unit histories) go in as columnar arrays, gzip then
  base64, decoded on demand with `DecompressionStream`.
- Budget: aim for under about 3 MB per report. Round to the precision shown, drop fields no
  script reads, prefer inline SVG to PNG, cut the number of units before cutting a control.
  The PnL template (about 19 MB) keeps every wallet and horizon on purpose; trim it for your
  own use as `references/templates.md` describes.

Details: `references/data-and-size.md`.

## Illustrations

Use a diagram when the reader needs a mechanism, a pipeline or a sample construction, not
data. One sentence states what the diagram says; every box, color, line style and arrow
carries one meaning; nothing is said twice; type is as large as the space allows.

`assets/flowcharts/flowchart_kit.py` draws a box-and-arrow chart from one Python dict as
static inline SVG and checks it (type size, overflow, overlaps, empty boxes, repeated text).
`assets/flowcharts/example_chart.py` is the starting spec. Method and usage:
`references/illustrations.md`.

## Verification checklist

Run before anyone sees the page. Details and a Playwright script:
`references/verification.md`.

1. Opens from `file://` in a headless browser with no console errors and no failed requests.
2. Every control exercised: each selector value, each group-by, each sort, one expanded row,
   each fold opened, the theme switched, each dialog opened and closed.
3. After every change, no exhibit is empty and no text shows `undefined`, `NaN` or `null`.
4. Screenshots at 1440 px and 390 px, light and dark; opened and looked at.
5. No page-level sideways scroll at 390 px.
6. Title is a question, verdict first, main exhibit in the first screen.
7. Every symbol defined before use; every table has its definitions fold.
8. File size stated; under the budget or the reason stated.
9. No file paths, internal codes or private names in reader-facing text.

## Neighbours

- To let a reader edit the rendered text and leave comments, see `../make-editable/SKILL.md`.
