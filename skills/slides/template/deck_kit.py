"""deck_kit: build a one-file HTML slide deck from a Python script. Python 3 standard library only.

    import sys; sys.path.insert(0, "<skill dir>/template")
    import deck_kit as K
    d = K.Deck("Deck title")
    d.title("The question the deck answers", "one line on the sample or scope", "Presenter", "Month D, YYYY")
    d.slide("A title that states the finding", K.bullets(["**Claim:** one short sentence."]), notes="Source: ...")
    d.write("deck.html")          # self-contained: opens from file://, no server, no build step

Text passed to the helpers takes **bold**, *italic*, `code` and [[key|label]] for a hover definition
(register it first with K.define("key", "plain words")). Raw HTML passes through the helpers that end in _html.
Rules the kit enforces at build time: at most 5 bullets, a title of at most 15 words, a key defined before use.
The rest of the rules are checked on the built file by slide-review/scripts/check_deck.py.

Layout: every slide is a title band, then an optional answer strip (K.answer, first in the body), then the exhibit
and any bullets under it, centered vertically in the space left; a scene fills that space.
Motion: bullet lists and equation definitions build one item after another when the slide appears; built charts
draw in (axes, then data from left to right, then labels); bars grow one after another. Reduced motion, print and
?static in the address show the end state. Scenes (scene.js) step once per click.
Data colors: pass a slot class "k1".."k8" (blue, orange, aqua, yellow, magenta, green, violet, red) or "k0"
(neutral) or "kink" (ink); give each slot one meaning in the deck.
"""
import html
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX_BULLETS, MAX_TITLE_WORDS = 5, 15

# ---------------------------------------------------------------- hovers and inline text
HOVERS = {}


def define(key, words):
    """Register a hover definition: [[key|label]] in any text shows `words` on hover, focus or tap."""
    HOVERS[key] = words


def _plain(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", s)


def rich(s):
    """Inline text to HTML: **bold**, *italic*, `code`, [[key|label]] hover. <sub>, <sup>, <br> pass through."""
    tips = []

    def hold(m):
        tips.append((m.group(1), m.group(2)))
        return f"\x00{len(tips) - 1}\x00"
    s = re.sub(r"\[\[(\w+)\|(.+?)\]\]", hold, str(s))
    out = "".join(p if re.fullmatch(r"</?(sub|sup)>|<br>", p) else _plain(p)
                  for p in re.split(r"(</?(?:sub|sup)>|<br>)", s))
    return re.sub(r"\x00(\d+)\x00", lambda m: _tip(*tips[int(m.group(1))]), out)


def _tip(key, label):
    return (f'<span class="hv" tabindex="0">{rich(label)}'
            f'<span class="tip">{html.escape(HOVERS[key])}</span></span>')


# ---------------------------------------------------------------- blocks
def bullets(items, build=True):
    """At most five short bullets. They build one after another when the slide appears (build=False: all at once)."""
    assert len(items) <= MAX_BULLETS, f"more than {MAX_BULLETS} bullets: split the slide ({items[0][:40]})"
    li = "".join(f"<li>{rich(t)}</li>" for t in items)
    return f'<ul class="lst"{" data-build" if build else ""}>{li}</ul>'


def answer(text):
    """One sentence answering the title's question, in a ruled strip under the title."""
    return f'<div class="ans">{rich(text)}</div>'


def callout(text):
    return f'<div class="callout">{rich(text)}</div>'


def gap(px=14):
    return f'<div style="height:{px}px"></div>'


def two(left, right, ratio="1.3fr 1fr"):
    return f'<div class="two" style="grid-template-columns:{ratio}">{left}<div>{right}</div></div>'


def tbl(header, rows, text_cols=1, widths=None):
    """Table. The first `text_cols` columns are words (left); the others are numbers (right-aligned).
    Wrap a key cell in K.hl("...") (bold accent text, never a fill); 2 to 6 per table."""
    col = "<colgroup>" + "".join(f'<col style="width:{w}">' for w in widths) + "</colgroup>" if widths else ""
    cls = lambda i: "" if i < text_cols else ' class="num"'
    th = "".join(f"<th{cls(i)}>{rich(h)}</th>" for i, h in enumerate(header))
    cell = lambda c: c if c.startswith('<span class="hl"') else rich(c)
    tr = "".join("<tr>" + "".join(f"<td{cls(i)}>{cell(c)}</td>" for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f'<table class="tbl">{col}<thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'


def hl(text):
    return f'<span class="hl">{html.escape(str(text))}</span>'


# ---------------------------------------------------------------- equations
def v(sym):
    """A variable inside an equation. Every variable used must appear in the defs() under it."""
    return f'<i class="v" data-sym="{html.escape(sym)}">{sym}</i>'


def sub(base, s):
    return f"<span>{base}<sub>{s}</sub></span>"


def frac(num, den):
    return f'<span class="frac"><span>{num}</span><span>{den}</span></span>'


def eq(*parts):
    """One-line display equation built from v(), sub(), frac() and plain strings (operators like '=' or '/')."""
    return '<div class="eqbox">' + "".join(p if p.startswith("<") else f"<span>{p}</span>" for p in parts) + "</div>"


def defs(items, build=True):
    """Definitions of every variable in the equation: [(symbol, "what it is, with its unit"), ...].
    They build one after another once the equation is in (build=False: all at once)."""
    li = "".join(f'<li><span class="v" data-sym="{html.escape(re.sub("<.*", "", s))}">{s}</span>{rich(t)}</li>'
                 for s, t in items)
    return f'<ul class="defs"{" data-build" if build else ""}>{li}</ul>'


# ---------------------------------------------------------------- timed exhibits
def trace_time(fraction):
    """Seconds when the figure's moving edge reaches a fraction of its horizontal range."""
    return .35 + 2.60 * fraction


def reveal(t, markup):
    """An SVG group that fades in at t seconds on the slide clock."""
    return f'<g data-at="{t:.4f}">{markup}</g>'


def trace(key, points, color, width=2, *, before="", after=""):
    """An ascending-x SVG line in pixel coordinates. Its dot follows each segment and step.
    before/after are SVG marks clipped to the same moving edge as the line."""
    points = list(points)
    if not points or any(b[0] < a[0] for a, b in zip(points, points[1:])):
        raise ValueError("a trace needs at least one point in ascending x order")
    d = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in points)
    return (f'<g data-trace="{html.escape(key)}">{before}<path data-head="" d="{d}" fill="none" '
            f'stroke="var(--{html.escape(color)})" stroke-width="{float(width):g}" '
            f'stroke-linejoin="round" stroke-linecap="round"/>{after}</g>')


def event_mark(x, y, color, shape="circle", size=4):
    """A trade triangle (tip at the observation), diamond, or circle, in SVG coordinates."""
    attrs = f'fill="var(--{html.escape(color)})"'
    if shape == "circle":
        return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{size:g}" {attrs}/>'
    if shape == "diamond":
        points = [(x, y - size), (x + size, y), (x, y + size), (x - size, y)]
    elif shape in ("buy", "sell"):
        base = y + (size if shape == "buy" else -size)
        points = [(x, y), (x - size * .65, base), (x + size * .65, base)]
    else:
        raise ValueError(f"unknown event shape: {shape}")
    coords = " ".join(f"{a:.2f},{b:.2f}" for a, b in points)
    return f'<polygon points="{coords}" {attrs}/>'


def direct_label(x, y, name, value="", *, color="ink", dy=0):
    """Label a line at its endpoint in pixel coordinates. dy displaces close labels."""
    style = f'fill:var(--{html.escape(color)})'
    yy = y + dy
    lead = f'<path d="M{x+3:.2f},{y:.2f}L{x+19:.2f},{yy:.2f}" fill="none" stroke="var(--{html.escape(color)})"/>'
    def text_line(baseline, text, weight):
        return (f'<text class="legend" x="{x+26:.2f}" y="{baseline:.2f}" '
                f'style="{style};font-size:20px;font-weight:{weight}">{html.escape(str(text))}</text>')
    return lead + text_line(yy - 3 if value else yy + 6, name, 600) + (text_line(yy + 22, value, 450) if value else "")


def inset(box, anchor, drawing, *, at):
    """A linked magnified detail. Supply (x, y, width, height), a point in the parent plot,
    and inner SVG in the parent coordinate system. Its link and panel appear together."""
    x, y, w, h = box
    ax, ay = anchor
    edge_x, edge_y = max(x, min(ax, x + w)), max(y, min(ay, y + h))
    return (f'<g data-at="{at:.3f}"><line x1="{ax:.2f}" y1="{ay:.2f}" x2="{edge_x:.2f}" y2="{edge_y:.2f}" '
            f'stroke="var(--axis)" stroke-dasharray="3 4"/><circle cx="{ax:.2f}" cy="{ay:.2f}" r="5" '
            f'fill="none" stroke="var(--muted)"/><rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'fill="var(--bg)"/>{drawing}</g>')


def _observations(items, first, gap=.42):
    if not items:
        return ""
    if len(items) > MAX_BULLETS:
        raise ValueError(f"at most {MAX_BULLETS} observations per slide")
    rows = "".join(f'<li data-at="{first + gap * i:.3f}">{rich(text)}</li>' for i, text in enumerate(items))
    return f'<ul class="lst observations">{rows}</ul>'


def figure(drawing, description, bullets=(), *, stops=(), duration=4.4, view_box="0 0 1120 396"):
    """Slide-sized inline SVG and editable observations. Timed groups use data-at (seconds).
    A trace draws from .35 to 2.95 s. Stops hold a step until the viewer advances."""
    minimum = 3.12 + (len(bullets) - 1) * .42 + .26 if bullets else 0
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("figure duration must be positive and finite")
    duration = max(duration, minimum)
    if any(not 0 < t <= duration for t in stops):
        raise ValueError("figure stops must lie within its positive duration")
    holds = ",".join(str(float(t)) for t in stops)
    return (f'<div class="study-body" data-figure="" data-duration="{duration:g}" data-stops="{holds}">'
            f'<div class="exhibit"><svg class="study-figure chart" viewBox="{html.escape(view_box)}" '
            f'role="img" aria-label="{html.escape(description)}">{drawing}</svg></div>'
            f'{_observations(bullets, 3.12)}</div>')


def equation_terms(terms, definitions):
    """A labeled additive equation with an editable definition list. Terms are
    (formula HTML, caption, color token) starting with the left-hand side."""
    parts = []
    for i, (formula, caption, color) in enumerate(terms):
        if i:
            op = "=" if i == 1 else "+"
            parts.append(f'<span class="eq-op" data-at="{.18 * i - .08:.2f}">{op}</span>')
        parts.append(f'<div class="eq-term" data-at="{.18 * i:.2f}" style="color:var(--{html.escape(color)})">'
                     f'{formula}<span class="eq-caption">{rich(caption)}</span></div>')
    rows = "".join(f'<div class="def-row" data-at="{.72 + i * .19:.2f}"><dt>{symbol}</dt><dd>{rich(text)}</dd></div>'
                   for i, (symbol, text) in enumerate(definitions))
    return ('<div class="study-body"><div class="equation eqbox" role="math">' + "".join(parts)
            + '</div><dl class="definitions">' + rows + '</dl></div>')


def balance(rows, result, caption, bullets=()):
    """A closing amount beside its ledger. Row labels and amounts are editable HTML table cells."""
    entries = "".join(f'<tr class="ledger-row" data-at="{.2 + i * .4:.2f}">'
                      f'<th scope="row">{rich(label)}</th><td>{rich(amount)}</td></tr>'
                      for i, (label, amount) in enumerate(rows))
    onset = .25 + len(rows) * .4
    return (f'<div class="study-body"><div class="close-body"><div data-at="{onset:.2f}">'
            f'<div class="net-outcome">{rich(result)}</div><div class="net-label">{rich(caption)}</div></div>'
            f'<table class="ledger" aria-label="{html.escape(caption)}"><tbody>{entries}</tbody></table></div>'
            f'{_observations(bullets, onset + .4)}</div>')


# ---------------------------------------------------------------- charts
def _smooth(P):
    """SVG path through pixel points P (x increasing): monotone cubic, so the curve never overshoots the data."""
    n = len(P)
    if n < 3:
        return "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in P)
    dx = [P[i + 1][0] - P[i][0] for i in range(n - 1)]
    s = [(P[i + 1][1] - P[i][1]) / (dx[i] or 1e-9) for i in range(n - 1)]
    m = [s[0]] + [0.0] * (n - 2) + [s[-1]]
    for i in range(1, n - 1):
        if s[i - 1] * s[i] > 0:
            m[i] = 3 * (dx[i - 1] + dx[i]) / ((2 * dx[i] + dx[i - 1]) / s[i - 1] + (dx[i] + 2 * dx[i - 1]) / s[i])
    d = f"M {P[0][0]:.1f} {P[0][1]:.1f}"
    for i in range(n - 1):
        h3 = dx[i] / 3
        d += (f" C {P[i][0] + h3:.1f} {P[i][1] + m[i] * h3:.1f} {P[i + 1][0] - h3:.1f} {P[i + 1][1] - m[i + 1] * h3:.1f}"
              f" {P[i + 1][0]:.1f} {P[i + 1][1]:.1f}")
    return d


def _spread_labels(items, gap=24):
    """items: [(y, ...)] wanted label baselines; returns new y's at least `gap` apart, kept close to the wanted ones."""
    order = sorted(range(len(items)), key=lambda i: items[i])
    ys = [items[i] for i in order]
    for _ in range(50):
        moved = False
        for k in range(1, len(ys)):
            if ys[k] - ys[k - 1] < gap:
                push = (gap - (ys[k] - ys[k - 1])) / 2
                ys[k - 1] -= push
                ys[k] += push
                moved = True
        if not moved:
            break
    out = [0.0] * len(items)
    for k, i in enumerate(order):
        out[i] = ys[k]
    return out


def line_chart(series, xlabel, ylabel, xticks, yticks, xrange, yrange, w=1150, h=430, marks=(), fmt_x=str, fmt_y=str,
               xlog=False, zero=False):
    """Inline SVG line chart that labels itself: axis titles with units, ticks, and each line named at its end
    (no legend box). It draws in when the slide appears: axes, then the data from left to right, then the labels.

    series: [{"name", "cls": "k1".."k8", "pts": [(x, y), ...], "band": [(x, low, high), ...] (optional, a shaded
             interval such as a 95% confidence band), "smooth": True (monotone curve through the points)}]
    marks:  [(x, y, text)] a dot with a short label (for example the value at a point the title talks about)
    xlog:   logarithmic x axis (xrange and xticks in data units, all > 0); zero: draw the y = 0 line darker."""
    L, R, T, B = 92, 250, 46, 66
    lx = (lambda v: math.log(v)) if xlog else (lambda v: v)
    X = lambda x: L + (lx(x) - lx(xrange[0])) / (lx(xrange[1]) - lx(xrange[0])) * (w - L - R)
    Y = lambda y: h - B - (y - yrange[0]) / (yrange[1] - yrange[0]) * (h - T - B)
    plot_end = w - R
    def onset(x):
        return trace_time((X(x) - L) / (plot_end - L))

    o = ['<g data-at="0">']
    for y in yticks:
        o.append(f'<line class="grid" x1="{L}" x2="{plot_end}" y1="{Y(y):.1f}" y2="{Y(y):.1f}"/>'
                 f'<text class="tick" x="{L - 12}" y="{Y(y) + 5.5:.1f}" text-anchor="end">{html.escape(str(fmt_y(y)))}</text>')
    if zero and yrange[0] < 0 < yrange[1]:
        o.append(f'<line class="zero" x1="{L}" x2="{plot_end}" y1="{Y(0):.1f}" y2="{Y(0):.1f}"/>')
    o.append(f'<line class="axis" x1="{L}" x2="{plot_end}" y1="{h - B}" y2="{h - B}"/>')
    o.append(f'<text class="axis-title" data-axis="x" x="{(L + plot_end) / 2:.0f}" y="{h - 8}" text-anchor="middle">{html.escape(xlabel)}</text>')
    o.append(f'<text class="axis-title" data-axis="y" x="{L - 12}" y="{T - 20}">{html.escape(ylabel)}</text></g>')
    for x in xticks:
        o.append(f'<g data-at="{onset(x):.3f}"><line class="axis" x1="{X(x):.1f}" x2="{X(x):.1f}" y1="{h - B}" y2="{h - B + 6}"/>'
                 f'<text class="tick" x="{X(x):.1f}" y="{h - B + 26}" text-anchor="middle">{html.escape(str(fmt_x(x)))}</text></g>')
    for i, s in enumerate(series):
        cls = html.escape(s["cls"])
        o.append(f'<g class="{cls}" data-trace="series-{i}" data-x0="{L}" data-x1="{plot_end}">')
        if s.get("band"):
            top = [(X(x), Y(hi)) for x, lo, hi in s["band"]]
            bot = [(X(x), Y(lo)) for x, lo, hi in s["band"]][::-1]
            bd = (_smooth(top) + " L" + _smooth(bot)[1:] + " Z") if s.get("smooth") else \
                "M " + " L ".join(f"{a:.1f} {b:.1f}" for a, b in top + bot) + " Z"
            o.append(f'<path class="band {cls}" d="{bd}"/>')
        points = [(X(x), Y(y)) for x, y in s["pts"]]
        d = _smooth(points) if s.get("smooth") else "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in points)
        o.append(f'<path class="line {cls}" stroke="var(--k, var(--ink))" data-head="" d="{d}"/></g>')
    ends = [(X(s["pts"][-1][0]), Y(s["pts"][-1][1])) for s in series]
    ly = _spread_labels([e[1] + 6 for e in ends])
    for s, (ex, ey), y in zip(series, ends, ly):
        lead = (f'<path class="leader" d="M {ex + 8:.1f} {ey:.1f} L {ex + 22:.1f} {y - 6:.1f}"/>'
                if abs(y - 6 - ey) > 3 else "")
        o.append(f'<g data-at="{onset(s["pts"][-1][0]):.3f}">{lead}'
                 f'<circle class="dot {html.escape(s["cls"])}" cx="{ex:.1f}" cy="{ey:.1f}" r="4"/>'
                 f'<text class="legend" x="{ex + 26:.1f}" y="{y:.1f}">{html.escape(s["name"])}</text></g>')
    for x, y, text in marks:
        o.append(f'<g data-at="{onset(x):.3f}"><circle class="dot kink" cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4"/>'
                 f'<text class="legend" x="{X(x) - 14:.1f}" y="{Y(y) - 12:.1f}" text-anchor="end">{html.escape(text)}</text></g>')
    return figure("".join(o), f"{ylabel} against {xlabel}", duration=3.24, view_box=f"0 0 {w} {h}")



def waterfall(steps, xlabel, ylabel, yticks, yrange, w=1150, h=440, fmt=lambda v: f"{v:+,.0f}", fmt_y=str):
    """Waterfall chart: how pieces add up to a total. Each bar starts where the previous one ended; bars grow one
    after another when the slide appears, each followed by its value.

    steps: [{"name": "Spread on\\nmaker fills", "value": 3237, "cls": "k3"},      a piece (\\n breaks the label)
            {"name": "PnL before fees", "total": True},                           the running total so far (ink)
            {"name": "Fees paid", "value": -756, "cls": "k0", "apart": True}]     drawn from zero after a gap"""
    L, R, T, B = 96, 30, 50, 92
    n = len(steps)
    gaps = sum(1 for s in steps if s.get("apart"))
    slot = (w - L - R) / (n + 0.6 * gaps)
    bw = min(96, slot * .52)
    Y = lambda y: h - B - (y - yrange[0]) / (yrange[1] - yrange[0]) * (h - T - B)
    o = [f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(ylabel)} by {html.escape(xlabel)}">',
         '<g class="ax">']
    for y in yticks:
        o.append(f'<line class="grid" x1="{L}" x2="{w - R}" y1="{Y(y):.1f}" y2="{Y(y):.1f}"/>'
                 f'<text class="tick" x="{L - 12}" y="{Y(y) + 5.5:.1f}" text-anchor="end">{fmt_y(y)}</text>')
    o.append(f'<line class="zero" x1="{L}" x2="{w - R}" y1="{Y(0):.1f}" y2="{Y(0):.1f}"/>')
    o.append(f'<text class="axis-title" data-axis="x" x="{(L + w - R) / 2:.0f}" y="{h - 8}" text-anchor="middle">{html.escape(xlabel)}</text>')
    o.append(f'<text class="axis-title" data-axis="y" x="{L - 12}" y="{T - 22}">{html.escape(ylabel)}</text></g>')
    run, x, prev_end = 0.0, L, None
    for i, s in enumerate(steps):
        if s.get("apart"):
            x += slot * 0.6
            sep = x - slot * 0.3
            o.append(f'<line class="grid" x1="{sep:.1f}" x2="{sep:.1f}" y1="{T}" y2="{h - B + 50}"/>')
        cx = x + slot / 2
        if s.get("total"):
            a, b, cls = 0.0, run, "kink"
        elif s.get("apart"):
            a, b, cls = 0.0, s["value"], s.get("cls", "k0")
        else:
            a, b, cls = run, run + s["value"], s.get("cls", "k0")
            run = b
        top, bot = Y(max(a, b)), Y(min(a, b))
        up = b >= a
        if prev_end is not None and not s.get("apart"):
            o.append(f'<line class="leader after-bar" style="--i:{i - 1};stroke-dasharray:3 3" x1="{prev_end[0]:.1f}" x2="{cx - bw / 2:.1f}" y1="{prev_end[1]:.1f}" y2="{prev_end[1]:.1f}"/>')
        o.append(f'<rect class="bar grow {"up" if up else "down"} {cls}" style="--i:{i}" x="{cx - bw / 2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{max(1.5, bot - top):.1f}" rx="3"/>')
        val = b - a if not s.get("total") else b
        vy = top - 10 if (up or s.get("total")) else bot + 24
        o.append(f'<text class="value after-bar" style="--i:{i}" x="{cx:.1f}" y="{vy:.1f}" text-anchor="middle">{html.escape(fmt(val))}</text>')
        for k, line in enumerate(s["name"].split("\n")):
            o.append(f'<text class="legend" x="{cx:.1f}" y="{h - B + 28 + k * 22}" text-anchor="middle">{html.escape(line)}</text>')
        prev_end = (cx + bw / 2, Y(b)) if not s.get("apart") else None
        x += slot
    o.append("</svg>")
    return f'<div class="exhibit" style="height:{h}px">{"".join(o)}</div>'


def scene(scene_id, hint="Press the right arrow for the next step. R replays, E shows the end."):
    """The body of a scene slide: pass the result to Deck.slide(). The scene itself is defined in a .js file
    registered with Deck.scene_js()."""
    return (f'<div class="scene" data-scene="{scene_id}"><div class="stagebox"></div>'
            f'<div class="cue"></div><div class="hint">{html.escape(hint)}</div></div>')


# ---------------------------------------------------------------- deck
VIEWER_JS = (HERE / "viewer.js").read_text()
SCENE_JS = (HERE / "scene.js").read_text()
THEME = (HERE / "theme.css").read_text()


class Deck:
    def __init__(self, title, css_extra=""):
        self.doc_title, self.css_extra = title, css_extra
        self.S, self.scene_files, self.data_js = [], [], []

    def title(self, title, sub="", who="", date=""):
        subtitle = f'<div class="hero-sub">{rich(sub)}</div>' if sub else ""
        byline = " &middot; ".join(html.escape(part) for part in (who, date) if part)
        meta = f'<div class="meta">{byline}</div>' if byline else ""
        self.S.append(f'<section class="slide center titlepage"><h1 class="hero-title">{rich(title)}</h1>'
                      f'{subtitle}{meta}</section>')

    def slide(self, title, body, notes=None, center=None):
        """One slide: a title that states the finding (at most 15 words) and one exhibit in the body.
        A leading answer strip (K.answer) stays under the title; the rest is centered vertically in the space left
        (a scene fills it). center=True marks a text slide (larger bullets); by default a slide without a chart,
        table or scene is one."""
        words = len(re.sub(r"\[\[\w+\|", "", title).split())
        assert words <= MAX_TITLE_WORDS, f"title has {words} words (max {MAX_TITLE_WORDS}): {title}"
        lead = ""
        if body.startswith('<div class="ans">'):
            cut = body.index("</div>") + len("</div>")
            lead, body = body[:cut], body[cut:]
        center = ("exhibit" not in body and "<table" not in body and "scene" not in body) if center is None else center
        cls = "slide textslide" if center else "slide"
        if center and body.startswith('<ul class="lst"') and body.count("<li") <= 5:
            body = body.replace('<ul class="lst"', '<ul class="lst big"', 1)
        main = "main fill" if 'class="scene"' in body else "main"
        self.S.append(f'<section class="{cls}"><h2 class="title">{rich(title)}</h2>'
                      f'<div class="body">{lead}<div class="{main}">{body}</div></div>'
                      + (f'<aside class="notes">{rich(notes)}</aside>' if notes else "") + "</section>")

    def scene_js(self, path):
        """Add a scene file (Scenes.define(...)) to the deck."""
        self.scene_files.append(Path(path).read_text())

    def data(self, name, obj):
        """Embed data computed by the build script for the scenes: available as window.DeckData[name]."""
        js = json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")
        self.data_js.append(f"window.DeckData = window.DeckData || {{}}; DeckData[{json.dumps(name)}] = {js};")

    def html(self):
        return f"""<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(self.doc_title)}</title>
<style>
{THEME}
{self.css_extra}
</style>
</head>
<body>
<div id="viewport"><div id="deck">
{chr(10).join(self.S)}
</div></div>
<div id="controls" role="toolbar" aria-label="Deck controls">
<button data-act="prev" aria-label="Previous slide">&#8592;</button><span class="pos" aria-live="polite"></span>
<button data-act="next" aria-label="Next step or slide">&#8594;</button>
<button data-act="replay" aria-label="Replay the animation">Replay</button>
<button data-act="theme" aria-label="Switch light and dark">Light/dark</button>
<button data-act="present" aria-label="Start the slideshow from this slide">Slideshow</button>
<button data-act="exit" aria-label="Leave the slideshow">Exit</button>
</div>
<div id="notes-panel"></div>
<script>
{chr(10).join(self.data_js)}
{SCENE_JS}
{chr(10).join(self.scene_files)}
{VIEWER_JS}
</script>
</body>
</html>
"""

    def write(self, out):
        out = Path(out)
        out.write_text(self.html(), encoding="utf-8")
        print(f"wrote {out}: {len(self.S)} slides, {out.stat().st_size // 1024} KB")
