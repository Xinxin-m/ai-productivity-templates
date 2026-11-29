# The two templates

The two reports in the repository’s `examples/` directory run from disk and use real
public Hyperliquid data. Open them in a browser before adapting the patterns below.
The event-study schema below uses a small simulated sample to explain the inputs.

## hyperliquid-market-maker-pnl.html (cross-section, public data)

About 19 MB. Question: where are market-maker PnL and volume concentrated? Ten study coins
(BTC, ETH, SOL, HYPE, XRP, DOGE, ENA, FARTCOIN, SUI, LINK) and all coins; on the ten coins,
1,220 market-making wallets with 4,210 eligible wallet-coins; 303 wallet families, two PnL windows
(from Mar 27, 2025 or from Sep 1, 2025, both to Jun 30, 2026). Wallets are grouped by
inventory speed (very fast to slowest, from 7-day inventory turnover), quote sidedness,
typical order distance from the midpoint and cancellation speed.

It answers, section by section: how wallet PnL and markouts are distributed within each
group; which ten wallets earned most; which groups hold the volume and the positive PnL and
how concentrated it is inside each group; what each speed group earned after fees and
funding; how maker, taker and total markouts evolve from 10 seconds to the end of the
sample; how PnL winners and losers differ in markouts; how markouts depend on the actual
order distance; how often fast, close-quoting wallets win; when wallet markouts rank wallets
the same way as mark-to-market PnL; and how family PnL relates to traded volume.

The file is over the 3 MB budget in `data-and-size.md` because it keeps every wallet, coin
and horizon. To cut it, drop coins from the `distance-*` blocks and horizons from
`pnl-markout-data` first; the controls disable an option whose data is missing.

### Blocks, top to bottom

| Block | Element ids | Controls |
|---|---|---|
| Header | `.eyebrow`, `h1`, `#sample-markets`, `#sample-pnl-dates`, `#sample-status` | Radios `market-cohort` (`top-10`, `all`) and `pnl-window` (`entire`, `sep`). They drive every section below. |
| Verdict | `#sep-top-10-verdict` | Static text; hidden when the sample is not the default. |
| Coin and KPI tiles | `#coin-scope`, `#scope-note`, `#scope-tiles` | Coin select; the bar stays at the top while scrolling. |
| Distributions | `#distributions-figures`, `#placement-horizons` | Measure, unit, percentile range, horizon, fill type. Quantile bars per group, a placement-by-horizon heatmap in a fold, an archived PNG in a fold. |
| Top wallets | `#top-table` | Peer weighting. Each wallet button expands its per-coin rows. |
| Concentration | `#concentration-chart`, `#cell-detail`, `#group-table`, `#coin-table` | Group by, sort by; a click on a group label fills the detail panel; coin buttons in "Compare coins" switch the coin select. |
| Speed-group earnings | `#accounting-chart`, `#funding-chart`, `#archived-funding` | Follows the header sample. |
| Markouts by speed | `#markout-charts`, `#holding-chart` | Fill dates, show through (2 hours to the June 30 close), measure. Hover or tap a horizon for the ranked readout. A fold holds two static PNGs of an earlier HYPE study. |
| Winners and losers | `#pnl-markout-charts` | Seven selects: groups, coin, speed, trade role, dates, horizon, measure. |
| Order distance | `#distance-chart`, `#distance-dollar-chart`, `#distance-volume-chart` | Role, group by, placement band, clock, horizon, measure. Heatmap cells show a readout. |
| Fast-wallet table | static table | None. |
| Agreement | `#agreement-chart` | None; points carry tooltips. |
| Families | `#wallet-family-scatter`, `#wallet-family-chart` | Markets, rank by, axis scale; a scatter click fills `#family-point-readout`; family rows expand to member wallets. |
| Sample and sources | two folds | None. |

### Embedded data

| `<script type="application/json" id>` | Read by | Shape |
|---|---|---|
| `style-data` | styles explorer (distributions, top wallets, concentration) | `scopes.{all,btc,...}` each with `overall`, `cells[]`, `dimensions`, `top[]`, `size`, `placement_peers[]`, `coinBreadth`; `views["top-10"].entire` repeats `scopes` for the long window. |
| `synthesis-data` | markout chart, accounting, agreement | `horizons`, `cappedMarkouts` (curves by group, role and horizon), `endAccounting`, `agreement`, `matchedFunding`, `archivedFunding`, `accountEquity`, coverage counts. |
| `distance-data`, `distance-taker-data` | distance heatmaps | `coin.clock.horizon.axis.group.band = [markout_bps, spread_bps, impact_bps, volume_usd, markout_usd, holding_label]`. |
| `pnl-markout-data` | winners and losers | `fields`, `horizons` (28, 10s to the close), `ranks`, `windows.window.coin.speed.cohort.group.role = rows[horizon]`. |
| `wallet-history-data` | families | `family`, `wallets`, `quoteStyles`, `holding`, `crossCoin`. |

Wallets are keyed by their public 0x address (1,292 distinct addresses). Distributions are
quantile arrays `[n, p5, p25, p50, p75, p95]`. A group without the array is skipped by the
chart, which is how small groups drop out. A missing coin or horizon disables its option
instead of drawing an empty panel.

### Swapping in your own data

- Write each JSON block in the same shape from your analysis script and replace the block's
  text (escape `</` as `<\/`). Keep the ids: the scripts find every element with
  `getElementById` and do not guard against a missing one. Deleting an element a script
  reads throws on load: delete its lookup in the script too.
- Your units do not have to be wallets: any unit with a group label, a size and a PnL works
  (funds, desks, strategies). Rename the group labels in the data; coin labels are the
  upper-cased keys.
- Static text written at build time: header, verdict, the fast-wallet table and its notes,
  the agreement paragraph and caption, the distance note under the heatmaps, the earlier
  study fold and its PNGs, the archive PNG, and the sample and sources folds. Everything
  else is drawn by the scripts on load and on every control change.
- Dates shown in sample lines are constants at the top of the explorer, wallet-history and
  section scripts.
- Light and dark come from `prefers-color-scheme`; there is no theme button.

## Event study input schema

About 2.2 MB, one file. Question: how do ten liquidity providers trade around sharp one-sided
price moves (surges) in one fictional coin? A seeded simulation over 92 days gives 246
eligible surges (173 clean: no overlap with another surge window); one stress day is shaded
and excluded, as a real report would.

### Blocks, top to bottom

| Block | What it holds | Controls |
|---|---|---|
| Header | `h1` (the question), synthetic note, dataset/dates/event-window lines, surge count table | Zoom buttons (in, out, fit width). |
| Verdict | `.verdict`: three bullets whose numbers the build script reads from the pooled markouts (120 min and 1 day) | None. |
| Maker and taker markouts | bars before, during and after the surge, maker vs taker | Selects for horizon (30 min, 120 min, 1 day) and unit (bps, USD); panels switch by `data-horizon` and `data-unit`. |
| Trade direction | with-surge vs against-surge volume tables by phase and by half of the surge | Folds. |
| Event timeline | midpoint path, market taker flow and wallet flow from 30 minutes before T0 to 30 minutes after T1, up and down surges side by side | `event-horizon-up`, `event-horizon-down`. |
| Wallet positions and PnL | ten wallet cards with position and PnL charts | Metric and unit selects (`data-wallet-metric`); a card click or its button opens the wallet dialog. |
| Wallet dialog | candles, position, flow and PnL canvases for one wallet over the full span | Seven candle intervals, date jump, back/forward, zoom, full history, keys `+ - ← →`, prev/next wallet, Escape. |
| Inventory co-movement | correlation of wallet inventories by speed group | Fold. |
| Data checks | identities the build verified (execution + timing = markout, phase tables sum to pooled windows, PnL splits add up) | Fold. |

### Embedded data

The first `<script>` holds the minute tape for the dialog: `blobs` (one market string with
close tick delta, open/high/low offsets, taker buy and sell in $100; ten wallet strings with
maker and taker buy and sell in $100), `start`, `ticksPerUnit`, `pos0` and the alphabet.
Columns are zigzag integers in byte planes, gzipped and base64-encoded with a substitute
alphabet; `window.loadWalletHistory(rank)` decodes them and rebuilds positions from fills and
`pos0`. The substitute alphabet leaves out 0, h, o, s, v, x, y, z and H, O, S, T, V, X, Y, Z, so a
text search of the page for a year (20xx), a `0x` address or any word with one of those letters
finds no false hit inside the packed text; the decoder reads the alphabet from the payload, so the
standard base64 alphabet works too. Everything else (tables and 294 inline SVG charts) is pre-rendered HTML.

### Replacing the content

- Tables and SVG charts are static: regenerate them from your data with the same tags,
  classes and `data-*` attributes; the CSS switches panels on `data-horizon`, `data-unit` and
  `data-wallet-metric`, so keep those names and the select option values.
- The dialog needs only the payload script in the same shape and `loadWalletHistory(rank)`
  returning the same row layout; the three style blocks and the viewer, zoom and card scripts
  stay as they are.
- Markout of fill $i$ at horizon $h$, the definition the charts use:
  $M_{i,h} = s_i\,\eta_i\,V_i + q_i\,V_i\,(m_{t_i+h}/m_{t_i} - 1)$, reported in bps as
  $10^4 \sum_i M_{i,h} / \sum_i V_i$. $V_i$ fill notional in USD; $q_i = +1$ buy, $-1$ sell;
  $s_i = +1$ maker, $-1$ taker; $\eta_i$ the wallet's half-spread; $m_t$ the midpoint at
  minute $t$; $t_i$ the fill minute. The first term is execution, the second timing.
- Light and dark follow `prefers-color-scheme`.
