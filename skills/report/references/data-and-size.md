# Data inside the file, and the size budget

## Shape the data in the analysis, format it in the page

- The analysis script writes JSON. One object per exhibit family; inside it, arrays of flat
  rows with readable keys (`{"group": "slow", "pnl": 1.23e6, "share": 0.214}`), so a table
  column is `r => r.share`.
- `null` is the only missing-value marker. `NaN` and `Infinity` are not JSON; convert them
  before writing.
- Do not pre-format numbers into strings. The page formats, so one field can show at two
  precisions in two places.
- Keep the analysis script next to the report so the numbers can be recomputed.

## Embed, do not fetch

`fetch()` of a local file fails when the page is opened from `file://`. Put the data in the
page:

```python
import json
blob = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
html = html.replace("<!--DATA-->", f'<script id="report-data" type="application/json">{blob}</script>')
```

```js
const DATA = JSON.parse(document.getElementById("report-data").textContent);
```

The `</` escape stops a string such as `</script>` inside the data from closing the block.
Several blocks are fine (one per section); each section parses only its own.

## Large series: columnar, gzip, base64

Minute bars or per-unit histories can be millions of numbers. Store each series as columns
of float64, gzip the bytes, base64 the result, and decode on demand in the browser:

```python
import array, base64, gzip
def pack(columns):                       # columns: list of equal-length lists, None for missing
    flat = array.array("d", (float("nan") if v is None else v for col in columns for v in col))
    return base64.b64encode(gzip.compress(flat.tobytes(), 9)).decode()
```

```js
async function unpack(b64, nColumns) {
  const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  const v = new Float64Array(await new Response(stream).arrayBuffer());
  const n = v.length / nColumns;
  return Array.from({length: n}, (_, t) =>
    Array.from({length: nColumns}, (_, c) => Number.isFinite(v[c * n + t]) ? v[c * n + t] : null));
}
```

`array("d")` uses the machine's byte order, which is little-endian on every common desktop,
matching `Float64Array`. Decode a unit's series when its dialog or row opens, and cache the
result.

## Size budget

Aim for under about 3 MB per report so it opens fast and can be sent as one file.

1. **Round to the precision shown.** A value displayed as "$1.23M" needs 3 or 4 significant
   digits, not 17. This alone often cuts a JSON blob by half or more.
2. **Drop fields no script reads.** Grep the page script for each key.
3. **Store once.** A field used by two sections is stored once and read by both.
4. **Prefer inline SVG to PNG**, and PNG data URIs only for dense rasters.
5. **Cut units before controls.** Fewer wallets, events or minutes keep the design intact;
   removing a control changes the report.
6. **Columnar plus gzip** for long numeric series (above).

Record the final size and the size of each data block in the build log:

```python
import re
for m in re.finditer(r'<script id="([^"]+)" type="application/json">(.*?)</script>', html, re.S):
    print(m.group(1), len(m.group(2)) // 1024, "KB")
```

## Privacy before sharing

A report built from real data can leak identifiers through the embedded JSON even when the
visible page looks clean. Before a report leaves its project, grep the whole file (not only
the visible text) for account ids, addresses, emails, file paths and internal names.
