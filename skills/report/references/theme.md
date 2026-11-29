# Theme: light, dark, type and layout

## Token contract

Every color is a CSS variable. The same names are defined in three blocks:

```css
:root{
  color-scheme: light;
  --bg:#F3F5F2; --surface:#FBFCFA; --surface-2:#EDF0EC;
  --ink:#131816; --sec:#54605A; --muted:#8B948E; --rule:#DEE3DD;
  --accent:#0D6B5D; --accent-soft:#E1EEE9;
  --s1:#2a78d6; --s2:#eb6834; --s3:#1baf7a; --s4:#eda100; --s5:#8b5cf6;
  --pos:#2a78d6; --neg:#e34948;
  --radius:3px;
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    color-scheme: dark;
    --bg:#121513; --surface:#1A1E1B; --surface-2:#232823;
    --ink:#EFF2EE; --sec:#A5ADA7; --muted:#767E78; --rule:#2B302C;
    --accent:#48C4AA; --accent-soft:#15302B;
    --s1:#3987e5; --s2:#d95926; --s3:#199e70; --s4:#c98500; --s5:#9a6cf0;
    --pos:#3987e5; --neg:#e66767;
  }
}
:root[data-theme="dark"]{ /* the same dark values again */ }
```

1. `:root` holds the complete light palette. No color is defined only inside a media block.
2. The media block follows the reader's system setting unless the page was forced light.
3. `:root[data-theme="dark"]` lets a toggle or a host force dark in both directions.

`body` paints `background: var(--bg)` explicitly, so a host that embeds the page cannot
show through.

| Token | Role |
|---|---|
| `--bg` | page ground |
| `--surface`, `--surface-2` | raised boxes (tiles, tables, folds); inset areas (table head, equation block) |
| `--ink`, `--sec`, `--muted` | body text; captions and secondary text; axes, ticks, labels |
| `--rule` | borders, dividers, gridlines |
| `--accent`, `--accent-soft` | links, fold summaries, the verdict rule, key entries; soft fills |
| `--s1` to `--s5` (or named group tokens) | data series only |
| `--pos`, `--neg` | signed data ink where the sign is the message |

Group colors are defined once as tokens (`--g-fast`, `--g-slow`, ...) with a light and a
dark value, and every chart, chip and row tint reads them.

## Rules

- One accent hue. Notes and caveats differ by fill and border style (a dashed border on
  `--surface-2`), not by a second hue.
- Dark mode is a neutral near-black with grey surfaces; never warm or tinted.
- Headings by size, weight and whitespace; no filled heading bars, no drop shadows, no
  gradients, no boxed cards around sections.
- Controls sit unboxed on simple dividers.
- Tables are quiet: hairline row rules, a light header tint, tabular numerals.
- Print uses the light tokens and opens every fold.

## Type

- A serif for the title and section headings, a sans for body and captions, numbers in
  tabular numerals. A web font may load from a public CDN only with a system fallback in the
  same stack (`Newsreader, Georgia, serif`; `"IBM Plex Sans", -apple-system, "Segoe UI",
  sans-serif`). The page must read correctly with the fallback.
- Body 16 px at phone width, about 17 to 18 px on a wide desktop; line height about 1.6.
- Paragraphs capped at about 70 to 80 characters; tables and figures may use the full column.

## Layout

- One column, about 1190 px wide at most, centered, with generous gaps between sections and
  small gaps inside one.
- Section heads open with a hairline rule above.
- Under about 640 px: tiles wrap, filter rows wrap, wide tables scroll inside their wrapper,
  multi-column grids become one column, and table rows that are too wide can become stacked
  label and value pairs (`td::before { content: attr(data-label) }`).
- The page never scrolls sideways.

## A theme toggle (optional)

A host that cannot follow the system setting can offer a small icon button that sets
`data-theme` on `<html>` and remembers it in `localStorage`. A `?theme=dark` URL parameter
helps screenshots. Charts with computed colors redraw on the attribute change (see
`charts.md`).
