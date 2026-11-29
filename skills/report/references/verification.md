# Verification

Run these checks before anyone sees the page. A report that renders in the source but throws
in the browser, or reads well at 1440 px and breaks at 390 px, is not done.

## Checklist

1. **Opens from disk.** Load it as `file://...` in a headless browser. No console errors, no
   page errors, no failed requests. (A failed request usually means a `fetch()` or a CDN
   asset without a fallback.)
2. **Every control works.** Set every value of every selector, every radio, every group-by
   and sort; expand one row of each expandable table; open every fold; open and close every
   dialog (Escape and a click outside); switch the theme (emulated `prefers-color-scheme`,
   and `data-theme` on `<html>`).
3. **Nothing broken after a change.** No exhibit is empty, no text shows `undefined`,
   `NaN`, `null` or `[object Object]`, every caption and sample line matches the selection,
   an expanded row stays open after a re-sort.
4. **Screenshots** at 1440 by 900 and 390 by 844, light and dark. Open them and look: the
   verdict and the first exhibit in the first screen at 1440 px, tiles and controls wrap at
   390 px, chart text readable, nothing overlaps.
5. **No sideways scroll** of the page at 390 px. Wide tables and heatmaps scroll inside
   their own wrapper.
6. **Content checks.** Title is a question; verdict first; every symbol defined before use;
   every table has its definitions fold; captions say what to see; units on every number.
7. **Size.** State the file size and the size of each embedded data block
   (`data-and-size.md`).
8. **Leaks.** Grep the whole file, including embedded JSON and comments, for file paths,
   account ids, emails and internal names.
9. **When restyling an existing report,** compare the new body text, numbers and links with
   the previous build with the style blocks masked; only the presentation may change.

## A check script

Needs Python with Playwright (`pip install playwright`, then `playwright install chromium`).
It loads the page at both widths in both color schemes, records console errors and page
overflow, exercises selects, radios, the first expandable row and every fold, and writes
screenshots. It does not replace looking at the screenshots or the content checks.

```python
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BAD = ("undefined", "NaN", "[object Object]")


def text_problems(page):
    body = page.inner_text("body")
    return [w for w in BAD if w in body]


def exercise(page, log):
    for i in range(page.locator("select").count()):
        sel = page.locator("select").nth(i)
        if not sel.is_visible() or sel.is_disabled():
            continue
        name = sel.get_attribute("id") or sel.get_attribute("name") or f"select{i}"
        values = sel.evaluate("s => [...s.options].filter(o => !o.disabled).map(o => o.value)")
        first = sel.input_value()
        for v in values:
            sel.select_option(v)
            page.wait_for_timeout(150)
            if bad := text_problems(page):
                log.append(f"FAIL {name}={v}: page shows {bad}")
        sel.select_option(first)
        log.append(f"ok   select {name}: {len(values)} values")
    radios = page.locator("input[type=radio]")
    for i in range(radios.count()):
        r = radios.nth(i)
        r.check(force=True)
        page.wait_for_timeout(150)
        if bad := text_problems(page):
            log.append(f"FAIL radio {r.get_attribute('name')}={r.get_attribute('value')}: page shows {bad}")
    log.append(f"ok   radios: {radios.count()}")
    toggles = page.locator("button[aria-expanded]:visible")
    if toggles.count():
        t = toggles.first
        t.click()
        log.append(f"ok   expand: aria-expanded={t.get_attribute('aria-expanded')}")
    folds = page.locator("details")
    for i in range(folds.count()):
        folds.nth(i).evaluate("d => d.open = true")
    log.append(f"ok   folds opened: {folds.count()}")
    if bad := text_problems(page):
        log.append(f"FAIL after opening folds: page shows {bad}")


def main(path, out):
    url, out = Path(path).resolve().as_uri(), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    log = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for scheme in ("light", "dark"):
            for width, height in ((1440, 900), (390, 844)):
                page = browser.new_page(viewport={"width": width, "height": height}, color_scheme=scheme)
                errors = []
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("requestfailed", lambda r: errors.append(f"request failed: {r.url}"))
                page.goto(url, wait_until="load")
                page.wait_for_timeout(800)
                tag = f"{scheme}-{width}"
                page.screenshot(path=str(out / f"{tag}.png"))
                wide = page.evaluate("document.scrollingElement.scrollWidth - innerWidth")
                log.append(f"{'FAIL' if wide > 1 else 'ok  '} {tag}: sideways overflow {wide}px")
                if scheme == "light" and width == 1440:
                    exercise(page, log)
                    page.evaluate("document.documentElement.dataset.theme = 'dark'")
                    page.wait_for_timeout(300)
                    page.screenshot(path=str(out / "forced-dark-1440.png"))
                log += [f"FAIL {tag} console: {e}" for e in errors]
                page.close()
        browser.close()
    print("\n".join(log))
    return any(line.startswith("FAIL") for line in log)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
```

Run it as `python3 check_report.py report.html shots/`. It exits non-zero on any `FAIL`
line. Add page-specific checks after `exercise()`: the number of rows after a filter, the
text of a KPI after a selector change, a dialog that opens and closes.

## Reading the screenshots

- Desktop light: verdict and first exhibit visible without scrolling; controls on one line
  or two; tables aligned; group colors match between legend, chart and table.
- Desktop dark: no white boxes, no invisible text, no chart drawn in light colors.
- Phone: one column; tiles two or three per row; filter rows wrap; long ids shortened;
  table rows that do not fit become stacked label and value pairs or scroll inside their
  wrapper.
