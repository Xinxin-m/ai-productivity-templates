"""flowchart_kit: a flow chart as static inline SVG, with checks for readability and redundancy.

A chart is one dict (see example_chart.py):

  kinds  {name: {"color": hue, "label": legend text, "dashed": bool}}   what a box is
  links  {name: {"style": "solid" | "dotted" | "dashed", "label": legend text}}   what an arrow is
  nodes  [{"id", "x", "y", "w", "h", "kind", "title", "body": [sentences], "shape"}]
         leave "h" out and fit() sets it to what the text needs; give "cy" instead of "y"
         and fit() centres the box on that line
  edges  [{"from", "to", "fs", "ts", "kind", "label", ...}]
  font   {"title": 18, "body": 16, "label": 14}     in canvas units
  w, h   canvas size; default is the bounding box of the boxes and arrows

Coordinates are canvas units. Draw the canvas at the size it is shown (1224 wide for a
1280 px slide, about 880 for a report column) so that one unit is about one pixel.

Hues: grey, green, blue, orange, purple, teal, red.  Shapes: box, pill (start or end),
diamond (a yes/no decision).
Edge fields: fs / ts = side of the source and target box (l, r, t, b); ff / tf = position
along that side, 0 to 1; via = [[x, y], ...] for a routed line; lf = label position along
the line, 0 to 1; side = label to the right of the line; below = label under the line.

  render(spec)   the chart as an HTML fragment (static SVG plus its legend)
  lint(spec)     checks that need no browser: words, redundancy, legend, overlaps, crossings
  fit(spec)      fills in every missing "h" with the height the text needs (headless Chromium)
  check(spec)    lint plus measured checks: type size on the stage, empty space, overflow, labels
  build(spec, html, png)   fit, check, write a preview page and a PNG

Python with Playwright and Chromium (pip install playwright; playwright install chromium)
"""
from __future__ import annotations

import copy
import html as _html
import json
import math
import re
import sys
from pathlib import Path

FONT = {"title": 18, "body": 16, "label": 14}
PAD = (7, 9)                       # inside a box: vertical, horizontal (canvas units)
# Smallest type on a 1280 x 720 stage, in stage pixels. The reference chart is 18 / 16 / 14.
MIN_PX = {"title": 17, "body": 15, "label": 13.5}
MIN_FILL = 0.75                    # text plus padding over box height; below this the box is too empty
MIN_COVER = 0.30                   # share of the canvas covered by boxes
MAX_NODES, MAX_KINDS, MAX_LINKS = 12, 5, 3
MAX_TITLE_WORDS, MAX_BODY_WORDS, MAX_LABEL_WORDS = 6, 22, 8

CSS = r"""
.fc{--fc-bg:#fff;--fc-fg:#111114;--fc-muted:#5c5f66;
--fc-grey:#eef0f3;--fc-grey-b:#8b919c;--fc-green:#e3f3e8;--fc-green-b:#2f8f5b;--fc-blue:#e5eefb;--fc-blue-b:#2f6fd0;
--fc-orange:#fdeedd;--fc-orange-b:#d9771f;--fc-purple:#f3eefb;--fc-purple-b:#7a4fc1;--fc-teal:#eef7f8;--fc-teal-b:#1f8a9c;
--fc-red:#fff1f0;--fc-red-b:#c8382f}
html[data-theme=dark] .fc{--fc-bg:#0a0a0b;--fc-fg:#ececef;--fc-muted:#a3a6ad;
--fc-grey:#1b1c20;--fc-grey-b:#8b919c;--fc-green:#13261b;--fc-green-b:#4fc27f;--fc-blue:#141f33;--fc-blue-b:#6a9cf0;
--fc-orange:#2d1f10;--fc-orange-b:#f0a05a;--fc-purple:#1f1730;--fc-purple-b:#b79cf0;--fc-teal:#10262a;--fc-teal-b:#5cc7d8;
--fc-red:#2a1416;--fc-red-b:#f07a70}
@media (prefers-color-scheme:dark){html:not([data-theme=light]) .fc{--fc-bg:#0a0a0b;--fc-fg:#ececef;--fc-muted:#a3a6ad;
--fc-grey:#1b1c20;--fc-grey-b:#8b919c;--fc-green:#13261b;--fc-green-b:#4fc27f;--fc-blue:#141f33;--fc-blue-b:#6a9cf0;
--fc-orange:#2d1f10;--fc-orange-b:#f0a05a;--fc-purple:#1f1730;--fc-purple-b:#b79cf0;--fc-teal:#10262a;--fc-teal-b:#5cc7d8;
--fc-red:#2a1416;--fc-red-b:#f07a70}}
.fc{margin:0;display:flex;flex-direction:column;min-height:0;font-family:Inter,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
.fc-chart>svg{width:100%;height:auto;display:block}
.fc.fc-fill{flex:1}.fc.fc-fill .fc-chart{flex:1;min-height:0}.fc.fc-fill .fc-chart>svg{height:100%}
.fc-node{box-sizing:border-box;height:100%;overflow:hidden;color:var(--fc-fg);line-height:1.3;padding:7px 9px}
.fc-node .t{font-weight:700;font-size:var(--fc-t);line-height:1.2;margin-bottom:3px}
.fc-node .b{font-size:var(--fc-b)}.fc-node .b p{margin:0 0 3px}
.fc-node.center{display:flex;flex-direction:column;justify-content:center;text-align:center}
.fc-edge{fill:none;stroke:var(--fc-muted);stroke-width:1.8}.fc-edge.dotted{stroke-dasharray:2 4}.fc-edge.dashed{stroke-dasharray:8 6}
.fc-head{fill:var(--fc-muted)}
.fc-label{font-weight:700;font-size:var(--fc-l);fill:var(--fc-fg);paint-order:stroke;stroke:var(--fc-bg);stroke-width:5px;stroke-linejoin:round}
.fc-legend{display:flex;flex-wrap:wrap;gap:2px 20px;font-size:14.5px;color:var(--fc-muted);padding:6px 0 0}
.fc-legend i{display:inline-block;width:15px;height:11px;border:1.5px solid;border-radius:3px;vertical-align:-1px;margin-right:6px}
.fc-legend svg{width:34px;height:8px;vertical-align:1px;margin-right:6px}
.fc-legend svg line{stroke:var(--fc-muted);stroke-width:2}
"""

DASH = {"solid": "", "dotted": "2 4", "dashed": "7 5"}
# The chart is measured in Inter. The page that shows it must load the same font: a wider
# fallback wraps the text onto more lines and the boxes overflow.
FONT_LINK = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
             '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">')


# ---------------------------------------------------------------- geometry

def _anchor(n, side, f=None):
    f = 0.5 if f is None else f
    if side == "l":
        return (n["x"], n["y"] + n["h"] * f)
    if side == "r":
        return (n["x"] + n["w"], n["y"] + n["h"] * f)
    if side == "t":
        return (n["x"] + n["w"] * f, n["y"])
    return (n["x"] + n["w"] * f, n["y"] + n["h"])


_NORMAL = {"l": (-1, 0), "r": (1, 0), "t": (0, -1), "b": (0, 1)}


def _route(spec, e):
    """SVG path data and sampled points of one edge."""
    by = {n["id"]: n for n in spec["nodes"]}
    a, b = by[e["from"]], by[e["to"]]
    fs, ts = e.get("fs", "r"), e.get("ts", "l")
    p0, p1 = _anchor(a, fs, e.get("ff")), _anchor(b, ts, e.get("tf"))
    via = e.get("via")
    if via:
        pts = [p0, *[tuple(v) for v in via], p1]
        d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
        for i in range(1, len(pts) - 1):
            pa, pb, pc = pts[i - 1], pts[i], pts[i + 1]
            d1, d2 = math.dist(pa, pb), math.dist(pb, pc)
            r = min(14, d1 / 2, d2 / 2)
            p = (pb[0] - (pb[0] - pa[0]) / d1 * r, pb[1] - (pb[1] - pa[1]) / d1 * r)
            q = (pb[0] + (pc[0] - pb[0]) / d2 * r, pb[1] + (pc[1] - pb[1]) / d2 * r)
            d += f" L{p[0]:.1f},{p[1]:.1f} Q{pb[0]:.1f},{pb[1]:.1f} {q[0]:.1f},{q[1]:.1f}"
        d += f" L{p1[0]:.1f},{p1[1]:.1f}"
        samples = []
        for pa, pb in zip(pts, pts[1:]):
            k = max(2, int(math.dist(pa, pb) / 6))
            samples += [(pa[0] + (pb[0] - pa[0]) * j / k, pa[1] + (pb[1] - pa[1]) * j / k) for j in range(k)]
        samples.append(p1)
        return d, samples
    k = max(40, math.dist(p0, p1) / 3)
    c0 = (p0[0] + _NORMAL[fs][0] * k, p0[1] + _NORMAL[fs][1] * k)
    c1 = (p1[0] + _NORMAL[ts][0] * k, p1[1] + _NORMAL[ts][1] * k)
    d = f"M{p0[0]:.1f},{p0[1]:.1f} C{c0[0]:.1f},{c0[1]:.1f} {c1[0]:.1f},{c1[1]:.1f} {p1[0]:.1f},{p1[1]:.1f}"
    samples = []
    for j in range(65):
        t = j / 64
        u = 1 - t
        samples.append(tuple(u ** 3 * p0[i] + 3 * u * u * t * c0[i] + 3 * u * t * t * c1[i] + t ** 3 * p1[i] for i in (0, 1)))
    return d, samples


def _at(samples, frac):
    seg = [math.dist(p, q) for p, q in zip(samples, samples[1:])]
    target, run = sum(seg) * frac, 0.0
    for (p, q), s in zip(zip(samples, samples[1:]), seg):
        if run + s >= target and s > 0:
            t = (target - run) / s
            return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        run += s
    return samples[-1]


def _canvas(spec):
    if "w" in spec and "h" in spec:
        return spec["w"], spec["h"]
    xs = [n["x"] + n["w"] for n in spec["nodes"]]
    ys = [n["y"] + n["h"] for n in spec["nodes"]]
    for e in spec.get("edges", []):
        for v in e.get("via", []):
            xs.append(v[0] + 4)
            ys.append(v[1] + 4)
    return spec.get("w", max(xs) + 2), spec.get("h", max(ys) + 2)


def _used(spec):
    kinds = [k for k in spec.get("kinds", {}) if any(n.get("kind") == k for n in spec["nodes"])]
    links = [k for k in spec.get("links", {}) if any(e.get("kind", "link") == k for e in spec.get("edges", []))]
    return kinds, links


def _words(s):
    return re.findall(r"[A-Za-z0-9']+", re.sub(r"<[^>]+>", " ", s or ""))


_STOP = set("a an the of to in on at and or with for by is are it its their they that this than then from as be more".split())


def _content(s):
    return {w.lower() for w in _words(s) if w.lower() not in _STOP and not re.fullmatch(r"\d+[a-z]?", w.lower())}


# ---------------------------------------------------------------- render

def render(spec, cid="fc1", fill=True):
    """The chart as an HTML fragment. Add CSS once per page. fill=True makes the chart take
    all the free height of a flex-column parent (a slide body)."""
    missing = [n["id"] for n in spec["nodes"] if "h" not in n or "y" not in n]
    if missing:
        raise ValueError(f"boxes without a height or a y: {missing}. Run fit(spec) first.")
    f = {**FONT, **spec.get("font", {})}
    W, H = _canvas(spec)
    kinds, links = spec.get("kinds", {}), spec.get("links", {"link": {"style": "solid"}})
    out = [f'<figure class="fc{" fc-fill" if fill else ""}" id="{cid}"><div class="fc-chart">'
           f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet" '
           f'style="--fc-t:{f["title"]}px;--fc-b:{f["body"]}px;--fc-l:{f["label"]}px">'
           f'<defs><marker id="{cid}-m" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
           f'orient="auto-start-reverse"><path class="fc-head" d="M0,0 L10,5 L0,10 z"/></marker></defs>']
    labels = []
    for i, e in enumerate(spec.get("edges", [])):
        d, samples = _route(spec, e)
        style = links.get(e.get("kind", "link"), {}).get("style", "solid")
        out.append(f'<path class="fc-edge {style}" d="{d}" marker-end="url(#{cid}-m)"/>')
        if e.get("label"):
            labels.append((i, e, _at(samples, e.get("lf", 0.5))))
    for n in spec["nodes"]:
        k = kinds.get(n.get("kind"), {})
        hue = k.get("color", "grey")
        paint = (f'fill="var(--fc-{hue})" stroke="var(--fc-{hue}-b)" stroke-width="1.8"'
                 + (' stroke-dasharray="7 5"' if k.get("dashed") or n.get("dashed") else ""))
        x, y, w, h = n["x"], n["y"], n["w"], n["h"]
        shape = n.get("shape", "box")
        box = (x, y, w, h)
        if shape == "diamond":
            out.append(f'<polygon points="{x + w / 2},{y} {x + w},{y + h / 2} {x + w / 2},{y + h} {x},{y + h / 2}" {paint}/>')
            box = (x + w * 0.18, y + h * 0.2, w * 0.64, h * 0.6)
        else:
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2 if shape == "pill" else 9}" {paint}/>')
        body = "".join(f"<p>{b}</p>" for b in n.get("body", []))
        cls = "fc-node" + (" center" if shape in ("pill", "diamond") else "")
        out.append(f'<foreignObject x="{box[0]}" y="{box[1]}" width="{box[2]}" height="{box[3]}">'
                   f'<div xmlns="http://www.w3.org/1999/xhtml" class="{cls}" data-id="{n["id"]}" data-shape="{shape}">'
                   f'<div class="t">{n.get("title", "")}</div>' + (f'<div class="b">{body}</div>' if body else "")
                   + "</div></foreignObject>")
    L = f["label"]
    for i, e, m in labels:
        lines = e["label"].split("\n")
        if e.get("side"):
            lx, y0, anchor = m[0] + 11, m[1] + 5, "start"
        elif e.get("below"):
            lx, y0, anchor = m[0], m[1] + L + 3, "middle"
        else:
            lx, y0, anchor = m[0], m[1] - 6 - (len(lines) - 1) * (L + 2), "middle"
        dy = f' dy="{L + 2}"'
        spans = "".join(f'<tspan x="{lx:.1f}"{dy if j else ""}>{_html.escape(ln)}</tspan>'
                        for j, ln in enumerate(lines))
        out.append(f'<text class="fc-label" data-edge="{e["from"]}>{e["to"]}" x="{lx:.1f}" y="{y0:.1f}" text-anchor="{anchor}">{spans}</text>')
    out.append("</svg></div>")
    out.append(_legend(spec))
    out.append("</figure>")
    return "".join(out)


def _legend(spec):
    """Only what the chart uses, and only when there is more than one kind to tell apart."""
    if spec.get("legend") is False:
        return ""
    kinds, links = _used(spec)
    items = []
    if len(kinds) > 1:
        for k in kinds:
            d = spec["kinds"][k]
            items.append(f'<span><i style="background:var(--fc-{d.get("color", "grey")});border-color:var(--fc-{d.get("color", "grey")}-b)'
                         f'{";border-style:dashed" if d.get("dashed") else ""}"></i>{d.get("label", k)}</span>')
    if len(links) > 1:
        for k in links:
            d = spec["links"][k]
            items.append(f'<span><svg viewBox="0 0 34 8"><line x1="0" y1="4" x2="34" y2="4" stroke-dasharray="{DASH[d.get("style", "solid")]}"/></svg>'
                         f'{d.get("label", k)}</span>')
    return f'<div class="fc-legend">{"".join(items)}</div>' if items else ""


def page(spec, title=None, width=1280, height=720, theme="light", bg=None):
    """A preview page: one slide-sized stage (or a column of the given width when height is None)."""
    stage = (f"width:{width}px;height:{height}px;display:flex;flex-direction:column;padding:18px 28px 22px"
             if height else f"width:{width}px;padding:0")
    h2 = f'<h2 style="margin:0 0 8px;font:700 30px Inter,sans-serif">{title}</h2>' if title else ""
    bgc = bg or ("#0a0a0b" if theme == "dark" else "#fff")
    return (f'<!doctype html><html data-theme="{theme}"><head><meta charset="utf-8"><title>{title or "Flow chart"}</title>'
            f'{FONT_LINK}<style>html,body{{margin:0;background:{bgc};color:{"#ececef" if theme == "dark" else "#111114"}}}'
            f'#stage{{box-sizing:border-box;{stage}}}{CSS}</style></head><body><div id="stage">{h2}'
            f'{render(spec, fill=bool(height))}</div></body></html>')


# ---------------------------------------------------------------- checks without a browser

def lint(spec):
    """Returns (fails, warns). Word limits come from the reference chart in example_chart.py."""
    fails, warns = [], []
    nodes, edges = spec["nodes"], spec.get("edges", [])
    by = {n["id"]: n for n in nodes}
    kinds, links = spec.get("kinds", {}), spec.get("links", {"link": {"style": "solid"}})
    for n in nodes:
        if kinds and n.get("kind") not in kinds:
            fails.append(f'box {n["id"]}: kind "{n.get("kind")}" is not declared in kinds')
        title = re.sub(r"^\s*\d+[a-z]?\.\s*", "", n.get("title", ""))
        if len(_words(title)) > MAX_TITLE_WORDS:
            warns.append(f'box {n["id"]}: title has {len(_words(title))} words (limit {MAX_TITLE_WORDS})')
        body = " ".join(n.get("body", []))
        if len(_words(body)) > MAX_BODY_WORDS:
            fails.append(f'box {n["id"]}: body has {len(_words(body))} words (limit {MAX_BODY_WORDS}); keep what the reader must know')
        tw = _content(title)
        for sent in re.split(r"(?<=[.;:])\s+", re.sub(r"<[^>]+>", "", body)):
            if len(tw) >= 2 and tw <= _content(sent) and len(_content(sent)) <= len(tw) + 1:
                warns.append(f'box {n["id"]}: "{sent.strip()}" repeats the title')
        if n.get("shape") == "diamond" and len(_words(title)) + len(_words(body)) > 6:
            warns.append(f'box {n["id"]}: a diamond holds a short yes/no question (6 words at most)')
        if not any(n["id"] in (e["from"], e["to"]) for e in edges) and len(nodes) > 1:
            warns.append(f'box {n["id"]}: no arrow enters or leaves it')
    for e in edges:
        for end in ("from", "to"):
            if e[end] not in by:
                fails.append(f'edge {e["from"]}>{e["to"]}: unknown box "{e[end]}"')
        if e.get("kind", "link") not in links:
            fails.append(f'edge {e["from"]}>{e["to"]}: link kind "{e.get("kind")}" is not declared in links')
    if fails:
        return fails, warns
    seen = {}
    for n in nodes:
        for key in (n.get("title", "").strip().lower(), " ".join(n.get("body", [])).strip().lower()):
            if key and key in seen:
                fails.append(f'boxes {seen[key]} and {n["id"]} hold the same text')
            elif key:
                seen[key] = n["id"]
    labels = {}
    for e in edges:
        lab = " ".join((e.get("label") or "").split())
        if not lab:
            continue
        name = f'edge {e["from"]}>{e["to"]}'
        if len(_words(lab)) > MAX_LABEL_WORDS:
            warns.append(f'{name}: label has {len(_words(lab))} words (limit {MAX_LABEL_WORDS})')
        lw = _content(re.sub(r"^[A-Z]:\s*", "", lab))
        for end in ("from", "to"):
            tw = _content(re.sub(r"^\s*\d+[a-z]?\.\s*", "", by[e[end]].get("title", "")))
            if lw and tw and lw <= tw:
                warns.append(f'{name}: label "{lab}" repeats the title of box {e[end]}')
        if lab.lower() in labels:
            warns.append(f'{name}: same label as edge {labels[lab.lower()]}; say it once')
        labels[lab.lower()] = f'{e["from"]}>{e["to"]}'
    used_k, used_l = _used(spec)
    if len(nodes) > MAX_NODES:
        warns.append(f"{len(nodes)} boxes (limit {MAX_NODES}): cut boxes or split into two charts")
    if len(used_k) > MAX_KINDS:
        warns.append(f"{len(used_k)} box kinds (limit {MAX_KINDS}): a reader cannot hold more colours")
    if len(used_l) > MAX_LINKS:
        warns.append(f"{len(used_l)} arrow styles (limit {MAX_LINKS})")
    for group, used in ((kinds, used_k), (links, used_l)):
        if len(used) > 1:
            for k in used:
                if not group[k].get("label"):
                    fails.append(f'"{k}" is drawn but has no legend label')
        hues = [(group[k].get("color"), bool(group[k].get("dashed"))) for k in used] if group is kinds else [group[k].get("style", "solid") for k in used]
        if len(set(hues)) < len(hues):
            fails.append("two kinds share one colour or line style: " + ", ".join(used))
    if all("h" in n and "y" in n for n in nodes):
        for i, a in enumerate(nodes):
            for b in nodes[i + 1:]:
                if a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]:
                    fails.append(f'boxes {a["id"]} and {b["id"]} overlap')
        for e in edges:
            _, samples = _route(spec, e)
            for n in nodes:
                if n["id"] in (e["from"], e["to"]):
                    continue
                if any(n["x"] + 3 < p[0] < n["x"] + n["w"] - 3 and n["y"] + 3 < p[1] < n["y"] + n["h"] - 3 for p in samples):
                    fails.append(f'edge {e["from"]}>{e["to"]} runs through box {n["id"]}; route it with "via"')
        W, H = _canvas(spec)
        cover = sum(n["w"] * n["h"] for n in nodes) / (W * H)
        if cover < MIN_COVER:
            warns.append(f"boxes cover {cover:.0%} of the canvas (reference: about 40%): tighten the gaps and enlarge boxes and type")
    return fails, warns


# ---------------------------------------------------------------- measured checks (headless Chromium)

_MEASURE = r"""() => {
 const f = document.querySelector('figure.fc'), svg = f.querySelector('svg'), vb = svg.viewBox.baseVal, r = svg.getBoundingClientRect();
 const sc = Math.min(r.width / vb.width, r.height / vb.height);
 const st = document.getElementById('stage').getBoundingClientRect();
 const nodes = [...f.querySelectorAll('.fc-node')].map(n => {
   const rg = document.createRange(); rg.selectNodeContents(n); const tr = rg.getBoundingClientRect(), cs = getComputedStyle(n);
   return {id: n.dataset.id, shape: n.dataset.shape, need: tr.height / sc + parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom),
           over: n.scrollHeight > n.clientHeight + 1 || n.scrollWidth > n.clientWidth + 1};
 });
 const labels = [...f.querySelectorAll('text.fc-label')].map(t => { const b = t.getBBox(); return {edge: t.dataset.edge, x: b.x, y: b.y, w: b.width, h: b.height}; });
 return {scale: sc, usedW: vb.width * sc / r.width, usedH: vb.height * sc / r.height, stageW: st.width, nodes, labels};
}"""


def _load(pg, html):
    pg.set_content(html, wait_until="networkidle")
    pg.evaluate("document.fonts.ready")
    if not pg.evaluate("document.fonts.check('700 16px Inter')"):
        print("warn  Inter did not load: measurements use a fallback font and will differ from the page")
    pg.wait_for_timeout(100)


def _measure(html, width, height):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": height or 900})
        _load(pg, html)
        m = pg.evaluate(_MEASURE)
        b.close()
    return m


def fit(spec):
    """A copy of spec in which every box without "h" gets the height its text needs,
    and every box placed by "cy" gets its "y"."""
    s = copy.deepcopy(spec)
    todo = [n["id"] for n in s["nodes"] if "h" not in n]
    if todo:
        s = _heights(s, todo)
    for n in s["nodes"]:
        if "y" not in n:
            n["y"] = round(n["cy"] - n["h"] / 2, 1)
    return s


def _heights(s, todo):
    for n in s["nodes"]:
        n.setdefault("h", 600)
        n.setdefault("y", 0)
    canvas = {k: s.pop(k) for k in ("w", "h") if k in s}
    W, H = _canvas(s)
    m = _measure(page({**s, "w": W, "h": H}, width=int(W), height=None), int(W), None)
    need = {n["id"]: n["need"] for n in m["nodes"]}
    for n in s["nodes"]:
        if n["id"] in todo:
            n["h"] = math.ceil(need[n["id"]] / (0.6 if n.get("shape") == "diamond" else 1)) + 2
            if "cy" in n:
                del n["y"]
    s.update(canvas)
    return s


def check(spec, width=1280, height=720, title=None, quiet=False):
    """lint plus measured checks on a stage of the given size (height=None for a report column).
    Returns (fails, warns)."""
    fails, warns = lint(spec)
    if not fails:
        m = _measure(page(spec, title=title, width=width, height=height), width, height)
        f = {**FONT, **spec.get("font", {})}
        to1280 = 1280 / m["stageW"] if height else 1.0
        for part, floor in MIN_PX.items():
            px = f[part] * m["scale"] * to1280
            if px < floor - 0.05:
                fails.append(f"{part} type is {px:.1f} px on the stage (floor {floor}): the chart is drawn at {m['scale']:.2f}x. "
                             f"Cut boxes or words, or redraw on a smaller canvas with larger boxes")
        by = {n["id"]: n for n in spec["nodes"]}
        for n in m["nodes"]:
            h = by[n["id"]]["h"]
            if n["shape"] == "diamond":
                continue
            if n["over"] or n["need"] > h + 1:
                fails.append(f'box {n["id"]}: text overflows (needs h = {math.ceil(n["need"]) + 2}, has {h})')
            elif n["need"] / h < MIN_FILL:
                fails.append(f'box {n["id"]}: {1 - n["need"] / h:.0%} of the box is empty (h = {h}, text needs {math.ceil(n["need"]) + 2}): '
                             f"shrink the box or enlarge the type")
        hit = lambda a, b: a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]
        for i, a in enumerate(m["labels"]):
            for n in spec["nodes"]:
                if hit(a, n):
                    fails.append(f'label on edge {a["edge"]} overlaps box {n["id"]}; move it with "lf", "side" or "below"')
            for b in m["labels"][i + 1:]:
                if hit(a, b):
                    fails.append(f'labels on edges {a["edge"]} and {b["edge"]} overlap')
        if height and min(m["usedW"], m["usedH"]) < 0.75:
            side = "width" if m["usedW"] < m["usedH"] else "height"
            warns.append(f"the chart uses {min(m['usedW'], m['usedH']):.0%} of the free {side}: match the canvas to the space and enlarge boxes and type")
    if not quiet:
        for x in fails:
            print("FAIL ", x)
        for x in warns:
            print("warn ", x)
        print(f"{len(fails)} fail, {len(warns)} warn")
    return fails, warns


def png(spec, path, title=None, width=1280, height=720, theme="light", scale=2):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": height or 900}, device_scale_factor=scale)
        _load(pg, page(spec, title=title, width=width, height=height, theme=theme))
        pg.locator("#stage").screenshot(path=str(path))
        b.close()


def build(spec, html_path=None, png_path=None, title=None, width=1280, height=720):
    """fit, check, then write the preview page and the PNG. Returns the fitted spec; raises on a failed check."""
    s = fit(spec)
    fails, _ = check(s, width=width, height=height, title=title)
    if html_path:
        Path(html_path).write_text(page(s, title=title, width=width, height=height))
    if png_path:
        png(s, png_path, title=title, width=width, height=height)
    if fails:
        raise SystemExit(f"flow chart check failed: {len(fails)} item(s)")
    return s


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: flowchart_kit.py spec.json [out.html] [out.png] [--title T] [--width 1280] [--height 720]")
    args = sys.argv[1:]
    opt = {"--title": None, "--width": 1280, "--height": 720}
    for k in list(opt):
        if k in args:
            i = args.index(k)
            opt[k] = args[i + 1] if k == "--title" else int(args[i + 1])
            del args[i:i + 2]
    build(json.loads(Path(args[0]).read_text()), *(args[1:3] + [None, None])[:2],
          title=opt["--title"], width=opt["--width"], height=opt["--height"] or None)
