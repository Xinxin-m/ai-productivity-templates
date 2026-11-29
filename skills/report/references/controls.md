# Controls

How the selectors, switches, sorts and expandable rows of a report work, and how to keep them
consistent. Plain HTML form elements and a few lines of script; no framework.

## The rules

1. **One sample selector at the top drives the page.** Market, coin, window or cohort is
   chosen once. Every KPI, table, chart, caption and sample line below reads the same
   selection.
2. **One state, one render.** Each section keeps its own small state object (group-by, sort,
   unit, horizon) and one render function. A control's `change` handler writes to the state
   and calls render. Nothing else edits the section's DOM.
3. **The page-level selection is not copied.** Sections read it from the top control when
   they render, so two copies cannot drift apart.
4. **Expanded rows survive a re-render.** Keep the set of open row keys; after rendering,
   reopen the ones still present.
5. **Inapplicable options are disabled or hidden with a note.** If a measure does not exist
   for a window, the option is disabled and the caption says why. If a selection has no
   rows, a status line says so; the old exhibit is not left on screen.
6. **Defaults are visible and stated.** The selected option is the default the caption
   describes (equal weighting, the 2-hour horizon, the middle 50%).
7. **Controls sit unboxed** on a simple divider line, label before control, wrapping on a
   phone. No "Apply" buttons: a change renders at once.
8. **No redundant controls.** No "Expand all", no second copy of the same filter, no link
   row that repeats the section headings.
9. **Keyboard and screen readers.** Every control has a `<label for>` or `aria-label`.
   Toggle buttons carry `aria-expanded` and `aria-controls`. Radio groups sit in a
   `<fieldset>` with a `<legend>`.

## Patterns

### Page-level sample selector

```html
<div class="scope-bar">
  <label for="coin-scope">Coin</label>
  <select id="coin-scope"></select>
  <span id="scope-note" aria-live="polite"></span>
</div>
```

```js
const DATA = JSON.parse(document.getElementById("report-data").textContent);
const coin = document.getElementById("coin-scope");
coin.innerHTML = DATA.scopeKeys.map(k => `<option value="${k}">${DATA.labels[k]}</option>`).join("");
const sections = [renderTiles, renderTop, renderConcentration, renderCurves];
coin.addEventListener("change", () => sections.forEach(f => f()));
sections.forEach(f => f());
```

Each `renderX` starts with `const scope = DATA.scopes[coin.value];`.

### Group-by and sort

```js
const conc = {group: "speed", sort: "volume"};
groupSelect.addEventListener("change", e => { conc.group = e.target.value; renderConcentration(); });
sortSelect.addEventListener("change", e => { conc.sort = e.target.value; renderConcentration(); });

function renderConcentration() {
  const rows = DATA.scopes[coin.value].groups[conc.group].slice()
    .sort((a, b) => (b[conc.sort] ?? -Infinity) - (a[conc.sort] ?? -Infinity));
  host.innerHTML = rows.map(rowHtml).join("") || `<p class="table-note">No groups in this sample.</p>`;
}
```

Sort on numbers, not on formatted strings. Missing values sort last.

### Expandable rows

```js
function renderTop() {
  const open = new Set([...table.querySelectorAll("button[aria-expanded=true]")].map(b => b.dataset.key));
  table.innerHTML = rows.map(r => {
    const id = `detail-${r.key}`, isOpen = open.has(r.key);
    return `<tr><th scope="row"><button type="button" data-key="${r.key}" aria-controls="${id}"
              aria-expanded="${isOpen}">${shortId(r.key)}</button></th>...</tr>
            <tr id="${id}" ${isOpen ? "" : "hidden"}><td colspan="8">${detailHtml(r)}</td></tr>`;
  }).join("");
}
table.addEventListener("click", e => {
  const b = e.target.closest("button[aria-controls]");
  if (!b) return;
  const detail = document.getElementById(b.getAttribute("aria-controls"));
  detail.hidden = !detail.hidden;
  b.setAttribute("aria-expanded", String(!detail.hidden));
});
```

One delegated listener on the table survives every re-render. Long ids are shortened for
display (`id.slice(0, 10) + "…" + id.slice(-4)`) with the full id in `title`.

### Segmented switch (radio buttons styled as a switch)

```html
<fieldset class="switch"><legend>Axis scale</legend>
  <label><input type="radio" name="scale" value="linear" checked><span>Linear</span></label>
  <label><input type="radio" name="scale" value="log"><span>Log</span></label>
</fieldset>
```

Hide the input visually (`position:absolute; opacity:0`), style `input:checked + span`, and
keep `input:focus-visible + span` outlined.

### Dialog with per-unit detail

Use `<dialog>` and `showModal()`. Close on Escape (built in) and on a click on the
backdrop:

```js
dialog.addEventListener("click", e => { if (e.target === dialog) dialog.close(); });
```

Load the unit's data when the dialog opens, not at page load, when the data is large.

### Phone layout changes

When a chart or table needs a different layout under a breakpoint, listen to the same media
query the CSS uses and re-render:

```js
const compact = matchMedia("(max-width: 640px)");
compact.addEventListener("change", renderCurves);
```

## Checking controls

For every control: set each value, confirm each dependent exhibit changed, confirm no exhibit
is empty and no text shows `undefined` or `NaN`, and confirm captions and sample lines match
the selection. `verification.md` has a script that does this.
