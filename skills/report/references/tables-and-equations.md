# Tables and equations

## Equation before table

Every measure or model that produces a table is written as an equation first, with a symbol
list directly under it, then the table.

```html
<div class="eq">
  <div class="f">MTM<sub>i</sub> = Trading<sub>i</sub> + Initial<sub>i</sub></div>
  <dl>
    <dt>MTM<sub>i</sub></dt><dd>mark-to-market PnL of wallet i over the window, in USD</dd>
    <dt>Trading<sub>i</sub></dt><dd>PnL on fills inside the window, marked to the closing price, USD</dd>
    <dt>Initial<sub>i</sub></dt><dd>change in value of the position held at the start of the window, USD</dd>
  </dl>
</div>
```

Rules:

- Every symbol in the equation is listed, in the order it appears, with its unit and what a
  positive value means.
- No symbol appears in a table, chart or caption before it is defined.
- A regression block runs: the question as the block title; the equation; the variable list;
  one table (coefficients, standard errors or t-statistics, N, R squared); the sample line
  under the table; two or three result sentences on the coefficients that matter, nulls
  included; one fold for robustness and variants.
- A number that comes from a model shows its model next to it: dependent variable,
  regressors, fixed effects, clustering, N, base category.
- A page with several equations shows all of them at a glance first, then one section per
  equation.
- Write equations with HTML (`<sub>`, `<sup>`) or pre-rendered math. A math library loaded
  from a CDN must have a readable fallback; half-rendered math is worse than plain HTML.

## Tables

- Wrap each table in a scroll container (`<div class="tbl-wrap" tabindex="0" role="region"
  aria-label="...">`) so a wide table scrolls inside the page, never the page itself.
- Numbers: right-aligned, tabular numerals (`font-variant-numeric: tabular-nums`), one
  precision per column, the unit in the header, explicit signs where the sign matters.
- The caption sits above the table and states the unit, the sort key and the sample. A
  caption below a scrolling table gets missed.
- Key entries: bold accent text with no fill, about two to six cells. Never fill whole rows
  to mark a result; a tinted row marks a group or a total.
- Significance is weight: bold what clears the stated threshold, dim what does not. Never
  color a coefficient by sign or significance.
- Columns are sortable when the reader will ask "which is largest". State the default order.
- A row or column with no data is shown in muted grey, not labelled "no data".
- Show and highlight only the rows that differ; rows that do not differ go into a fold.
- A grouped row (a family, a cohort) opens its members in place or in a dialog, never in a
  small inner scroll box.
- A long list of similar items (top 100) is folded or cut to the top 10 with the rest in a
  fold.

## Definitions fold

Every table, and every chart a reader must decode, has a definitions fold directly under
it:

```html
<details><summary>Wallet table definitions</summary>
  <ul>
    <li><b>Row:</b> one wallet, all markets in the selected sample.</li>
    <li><b>PnL and share:</b> mark-to-market PnL; share of the sum of positive PnL across wallets.</li>
    <li><b>Net fees:</b> fees paid minus rebates received; negative means the wallet paid.</li>
    <li><b>Coverage:</b> 840 wallets with measured PnL; 12 without a speed label are shown in grey.</li>
  </ul>
</details>
```

It holds what one row is, each column in words and as a formula, the coverage (which units
are present and which are missing), and the sample. The summary names the table.

## Fold or show

Show a table when it tests a stated claim or carries a number a verdict bullet rests on.
Fold a table that repeats a chart (put it directly under the chart), a null result (one
sentence says so), sensitivity variants, top-N lists and record dumps.
