#!/usr/bin/env python3
"""check_deck.py: measure a built HTML deck in a headless browser and report by rule ID (S1..S18).

    python3 check_deck.py deck.html                  # Markdown report to stdout
    python3 check_deck.py deck.html --out report.md  # and to a file
    python3 check_deck.py deck.html --json           # machine-readable findings

Needs Python 3 and the playwright package with Chromium (pip install playwright; playwright install chromium).
It opens the deck at 1280 x 776 (stage scale 1) in light and dark with reduced motion, so animated scenes show
their end state, visits every slide, and measures: overflow and collisions (S6), font sizes (S7), contrast (S8),
exhibits per slide (S9), chart axis titles and direct labels (S10), units (S11), equation variables (S12),
bullets (S13), scene end state (S15), empty band under the content (S17), phone fit at 390 px (S18), title length (S2).
Reader rules (S1, S3, S4, S5, S14, S16) are listed as "reader": a person or a fresh agent checks them.
Exit code 1 when any mechanical rule fails. Deck markup it expects: section.slide, h2.title, .body, .exhibit,
.eqbox with i.v[data-sym], .defs with .v[data-sym], .scene[data-scene] (all produced by slides/template/deck_kit.py).
"""
import argparse
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

RULES_MD = Path(__file__).resolve().parent.parent / "references" / "rules.md"

MEASURE_JS = r"""
() => {
  const slide = document.querySelector('section.slide.active');
  const sr = slide.getBoundingClientRect();
  const out = {n: slide.dataset.n, title: (slide.querySelector('.title, .hero-title') || {}).innerText || '',
               titlepage: slide.classList.contains('titlepage'), textslide: slide.classList.contains('textslide')};
  const visible = el => { for (let e = el; e && e !== slide; e = e.parentElement) {
      const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return false; }
      return true; };
  const inTip = el => !!el.closest('.tip, aside.notes');
  const label = el => (el.innerText || el.textContent || el.tagName).trim().replace(/\s+/g, ' ').slice(0, 50);
  const parse = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(parseFloat); return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; };
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c.r) + .7152 * f(c.g) + .0722 * f(c.b); };
  const bgOf = el => { for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c && c.a > .5) return c; } return {r: 255, g: 255, b: 255, a: 1}; };

  // S6 overflow
  out.overflow = [];
  slide.querySelectorAll('*').forEach(el => {
    if (inTip(el) || !visible(el)) return;
    const r = el.getBoundingClientRect(); if (!r.width && !r.height) return;
    if (r.left < sr.left - 1 || r.right > sr.right + 1 || r.top < sr.top - 1 || r.bottom > sr.bottom + 1) out.overflow.push('leaves the slide: ' + label(el));
    if (el instanceof SVGElement || el === slide || getComputedStyle(el).display.startsWith('inline')) return;
    if (el.scrollWidth > el.clientWidth + 1) out.overflow.push('text wider than its box: ' + label(el));
    else if (getComputedStyle(el).overflow !== 'visible' && el.scrollHeight > el.clientHeight + 1) out.overflow.push('content clipped inside: ' + label(el));
  });
  const body = slide.querySelector('.body');
  if (body && body.scrollHeight > body.clientHeight + 1) out.overflow.push('body taller than its box');
  if (slide.scrollHeight > slide.clientHeight + 1) out.overflow.push('slide scrolls');
  // collisions between text labels inside one SVG
  out.collisions = [];
  slide.querySelectorAll('svg').forEach(svg => {
    const ts = [...svg.querySelectorAll('text')].filter(t => visible(t) && t.textContent.trim());
    const rs = ts.map(t => t.getBoundingClientRect());
    for (let i = 0; i < ts.length; i++) for (let j = i + 1; j < ts.length; j++) {
      const a = rs[i], b = rs[j];
      if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1)
        out.collisions.push(`"${label(ts[i])}" overlaps "${label(ts[j])}"`);
    }
  });

  // S7 font size and S8 contrast over every visible text node
  out.small = []; out.lowContrast = []; out.minFont = 999;
  const walker = document.createTreeWalker(slide, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  for (let node; (node = walker.nextNode());) {
    const el = node.parentElement; if (!node.textContent.trim() || seen.has(el) || inTip(el) || !visible(el)) continue; seen.add(el);
    let px = parseFloat(getComputedStyle(el).fontSize);
    const svg = el.closest('svg');
    if (svg && el.getScreenCTM) { const m = el.getScreenCTM(); const k = Math.hypot(m.a, m.b) / (parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--scale')) || 1); px *= k; }
    out.minFont = Math.min(out.minFont, px);
    if (px < 15.95) out.small.push(`${px.toFixed(1)} px: ${label(el)}`);
    const cs = getComputedStyle(el);
    const fg = parse(svg ? cs.fill : cs.color); if (!fg) continue;
    const bg = bgOf(el), L1 = lum(fg), L2 = lum(bg), ratio = (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05);
    const big = px >= 24 || (px >= 18.66 && parseInt(cs.fontWeight, 10) >= 700);
    if (ratio < (big ? 3 : 4.5)) out.lowContrast.push(`${ratio.toFixed(2)}:1 ${label(el)}`);
  }

  // S9 exhibits: outermost of figure, table, equation, scene
  const ex = [...slide.querySelectorAll('.exhibit, table, .eqbox, .scene, img')].filter(e => !e.parentElement.closest('.exhibit, table, .eqbox, .scene'));
  out.exhibits = ex.map(e => e.className || e.tagName);
  // S10, S11 charts and scenes
  out.charts = [...slide.querySelectorAll('svg.chart, .scene svg')].map(svg => ({
    xTitle: (svg.querySelector('[data-axis=x], .axis-title') || {textContent: ''}).textContent,
    yTitle: (svg.querySelector('[data-axis=y]') || {textContent: ''}).textContent,
    isScene: !!svg.closest('.scene'),
    direct: svg.querySelectorAll('.legend, .rowlabel').length,
    series: svg.querySelectorAll('polyline').length}));
  out.tableHeads = [...slide.querySelectorAll('table th')].map(t => t.innerText.trim());
  // S12 equations
  const eqSyms = [...slide.querySelectorAll('.eqbox i.v')].map(i => i.dataset.sym);
  const defSyms = [...slide.querySelectorAll('.defs .v')].map(i => i.dataset.sym);
  out.eq = {has: !!slide.querySelector('.eqbox'), missing: [...new Set(eqSyms)].filter(s => !defSyms.includes(s)),
            lines: slide.querySelectorAll('.eqbox').length};
  // S13 bullets
  out.bullets = [...slide.querySelectorAll('.lst > li')].map(li => li.innerText.trim().split(/\s+/).length);
  // S15 scenes
  out.scenes = [...slide.querySelectorAll('[data-scene]')].map(s => ({id: s.dataset.scene, finished: s.dataset.finished, cue: (s.querySelector('.cue') || {}).textContent || ''}));
  // S17 empty band under the content
  const kids = body ? [...body.children].filter(visible) : [];
  const bottom = kids.length ? Math.max(...kids.map(k => k.getBoundingClientRect().bottom)) : sr.top;
  out.emptyBelow = Math.round((sr.bottom - 40 - bottom) / sr.height * 100);
  // S18 phone
  const d = document.getElementById('deck').getBoundingClientRect(), c = document.getElementById('controls').getBoundingClientRect();
  out.phone = {w: innerWidth, left: d.left, right: d.right, top: d.top, bottom: d.bottom, ctrlTop: c.top, scale: parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--scale'))};
  return out;
}
"""


def load_rules():
    rules = {}
    for m in re.finditer(r"^- \[(S\d+)\] \*\*(.+?)\.\*\* .*?\*Check:\* (.+?)\.?$", RULES_MD.read_text(), re.M):
        rules[m.group(1)] = (m.group(2), "mechanical" in m.group(3))
    return rules


def measure(browser, url, theme, vw, vh, n_slides=None):
    ctx = browser.new_context(viewport={"width": vw, "height": vh}, reduced_motion="reduce", color_scheme=theme)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"{url}?theme={theme}")
    n = page.eval_on_selector_all("section.slide", "e => e.length")
    res = []
    for i in range(1, n + 1):
        page.evaluate(f"location.hash = '#{i}'")
        page.wait_for_timeout(450)
        res.append(page.evaluate(MEASURE_JS))
    ctx.close()
    return res, errors


def findings_for(slide, theme, phone):
    """List of (rule, where, quote, fix) for one slide measured in one theme."""
    n, F = slide["n"], []
    add = lambda rule, quote, fix: F.append((rule, f"slide {n} ({theme})", quote, fix))
    for q in slide["overflow"]:
        add("S6", q, "shorten the text, widen the box or split the slide")
    for q in slide["collisions"]:
        add("S6", q, "move one label or shorten it; keep a text height between labels")
    for q in slide["small"]:
        add("S7", q, "raise to 16 px or more (body 18 px or more), or split the slide")
    for q in slide["lowContrast"]:
        add("S8", q, "use a theme token with 4.5:1 contrast against its background")
    if not slide["titlepage"]:
        words = len(slide["title"].split())
        if words > 15:
            add("S2", f'{words} words: "{slide["title"]}"', "shorten to 15 words, finding first")
        if len(slide["exhibits"]) > 1:
            add("S9", "exhibits: " + ", ".join(slide["exhibits"]), "keep one exhibit; move the rest to its own slide")
        if len(slide["bullets"]) > 5:
            add("S13", f'{len(slide["bullets"])} bullets', "keep at most five, or split the slide")
        for w in slide["bullets"]:
            if w > 28:
                add("S13", f"a bullet of {w} words", "one short sentence per bullet")
        if slide["eq"]["has"] and slide["eq"]["missing"]:
            add("S12", "undefined variables: " + ", ".join(slide["eq"]["missing"]), "add each to the definitions under the equation")
        if slide["eq"]["lines"] > 1:
            add("S12", f'{slide["eq"]["lines"]} equation blocks', "one equation block per slide")
        for c in slide["charts"]:
            if not c["xTitle"].strip() or (not c["isScene"] and not c["yTitle"].strip()):
                add("S10", "axis title missing", "title both axes")
            if not c["isScene"] and c["direct"] == 0:
                add("S10", "series not named inside the plot", "label each line next to it or add a legend inside the plot")
            if not c["isScene"] and not re.search(r"\(.+\)", c["yTitle"]):
                add("S11", f'y axis title without a unit: "{c["yTitle"]}"', "put the unit in parentheses")
            if not re.search(r"\(.+\)|minutes|hour|%|share|per ", c["xTitle"]):
                add("S11", f'x axis title may lack a unit: "{c["xTitle"]}"', "state the unit")
        for s in slide["scenes"]:
            if s["finished"] != "true":
                add("S15", f'scene "{s["id"]}" not in its end state under reduced motion', "call finish() when reduced motion is set")
            elif not s["cue"].strip():
                add("S15", f'scene "{s["id"]}" shows no caption in its end state', "keep the last cue visible")
        if not slide["textslide"] and slide["emptyBelow"] > 40:
            add("S17", f'{slide["emptyBelow"]}% of the slide empty under the content', "enlarge the exhibit or center the body")
    if phone:
        p = phone
        if p["left"] < -1 or p["right"] > p["w"] + 1 or p["top"] < -1:
            add("S18", f'stage spans {p["left"]:.0f} to {p["right"]:.0f} px in a {p["w"]} px window', "scale the stage with the CSS transform")
        if p["bottom"] > p["ctrlTop"] + 1:
            add("S18", "controls cover the stage", "reserve a band for the controls")
    return F


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    url = Path(a.deck).resolve().as_uri()
    rules = load_rules()
    allf, errors, titles, info = [], [], [], {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for theme in ("light", "dark"):
            slides, errs = measure(b, url, theme, 1280, 776)
            errors += errs
            if theme == "light":
                titles = [(s["n"], s["title"].replace("\n", " ")) for s in slides]
                info["min_font"] = min(s["minFont"] for s in slides)
            for s in slides:
                allf += findings_for(s, theme, None)
        phone, errs = measure(b, url, "light", 390, 844)
        errors += errs
        info["phone_scale"] = phone[0]["phone"]["scale"]
        for s in phone:
            allf += [f for f in findings_for(s, "phone 390 px", s["phone"]) if f[0] == "S18"]
        b.close()
    seen, F = set(), []
    for f in allf:
        key = (f[0], f[1].split(" (")[0], f[2])
        if key in seen:
            continue
        seen.add(key)
        F.append(f)
    for e in errors:
        F.append(("S6", "page", f"script error: {e}", "fix the script error"))
    if a.json:
        print(json.dumps([dict(rule=r, where=w, quote=q, fix=x) for r, w, q, x in F], indent=1))
        return 1 if any(rules.get(f[0], ("", False))[1] for f in F) else 0
    fails = {f[0] for f in F}
    lines = [f"# Mechanical check of {Path(a.deck).name}", "",
             f"Browser: headless Chromium, 1280 x 776 (scale 1) light and dark, reduced motion; phone 390 x 844 (stage scale {info['phone_scale']:.2f}). "
             f"{len(titles)} slides. Smallest text drawn: {info['min_font']:.1f} px.", "",
             "Verdict: " + ("ready" if not fails else "ready after the fixes below"), "", "## Checklist", ""]
    for rid, (name, mech) in rules.items():
        state = "reader" if not mech and rid not in ("S2", "S10", "S11", "S13", "S15", "S17") else ("fail" if rid in fails else "pass")
        if state == "reader":
            state = "reader (not measured)"
        elif not mech and state == "pass":
            state = "pass (measured part only)"
        lines.append(f"- {rid} {name}: {state}")
    lines += ["", "## Fails", ""]
    if not F:
        lines.append("None.")
    for rid, where, quote, fix in sorted(F, key=lambda f: (int(f[0][1:]), f[1])):
        lines += [f"- **{rid}** {rules[rid][0] if rid in rules else ''}", f"  - Where: {where}", f"  - Quote: {quote}", f"  - Fix: {fix}"]
    lines += ["", "## Slide titles read alone", ""] + [f"{n}. {t}" for n, t in titles]
    text = "\n".join(lines) + "\n"
    if a.out:
        Path(a.out).write_text(text)
    sys.stdout.write(text)
    return 1 if any(rules.get(f[0], ("", False))[1] and f[0] in fails for f in F) else 0


if __name__ == "__main__":
    sys.exit(main())
