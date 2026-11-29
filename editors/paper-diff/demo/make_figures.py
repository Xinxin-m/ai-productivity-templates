#!/usr/bin/env python3
"""Write the demo's two inline-SVG figures for the base and the proposed version (fictional data).

Both figures sit on a white panel with one accent colour for the point each makes. The palette is the light set of a
validated data-visualisation palette (blue 2a78d6, red e34948, neutral c3c2b7); text is dark ink so the figures read in
the page's light and dark themes alike (the page puts them on a white background)."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
BINS = ["Dry", "0-5", "5-10", "10-25", "25+"]
BARS = [0.0, -0.045, -0.081, -0.124, -0.187]
DAYS = list(range(-3, 6))
RAIN = {"base": [0.2, -0.4, -0.3, -13.4, 4.1, 1.8, 0.9, 0.3, 0.1],
        "new": [0.2, -0.4, -0.3, -13.3, 4.6, 2.1, 1.0, 0.4, 0.1]}
HEAVY = [0.1, -0.2, -0.5, -22.8, 5.2, 2.6, 1.4, 0.6, 0.2]
W, H = 560, 360
INK, SEC, GRID, AXIS = "#0b0b0b", "#52514e", "#e1e0d9", "#c3c2b7"
BLUE, RED, GREY = "#2a78d6", "#e34948", "#c3c2b7"
FONT = 'font-family="system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif"'


def frame(title, inner):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" {FONT} font-size="13" '
            f'style="font-variant-numeric:tabular-nums" role="img" aria-label="{title}"><title>{title}</title>'
            f'<rect width="{W}" height="{H}" fill="#ffffff"/>{inner}</svg>\n')


def scale(lo, hi, a, b):
    return lambda v: a + (v - lo) / (hi - lo) * (b - a)


def text(x, y, s, fill=SEC, anchor="start", size=13, weight=400, extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{fill}" {extra}>{s}</text>'


def fig1():
    L, R, T, B = 66, 20, 56, 62
    y = scale(0.0, -0.235, T, H - B)        # sales fall downwards from the dry-day baseline
    n, bw = len(BINS), (W - L - R) / len(BINS)
    o = [text(14, 22, "Mean log sales relative to dry days", INK, size=13, weight=600),
         text(14, 40, "Drop grows with rainfall: the 25+ mm bin is 4.2 times the 0-5 mm bin", SEC, size=12.5)]
    for t in (0, -0.05, -0.10, -0.15, -0.20):
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="{AXIS if t == 0 else GRID}" stroke-width="{1.5 if t == 0 else 1}"/>')
        o.append(text(L - 10, y(t) + 4, f"{t:.2f}".replace("-", "−") if t else "0.00", anchor="end"))
    for i, v in enumerate(BARS):
        x = L + i * bw + bw * 0.17
        w = bw * 0.66
        heavy = i == n - 1
        if v:
            o.append(f'<rect x="{x:.1f}" y="{y(0):.1f}" width="{w:.1f}" height="{y(v) - y(0):.1f}" rx="4" fill="{RED if heavy else GREY}"/>')
            o.append(text(x + w / 2, y(v) + 20, f"−{abs(v):.3f}", INK if heavy else INK, "middle", 14, 600))
        else:
            o.append(text(x + w / 2, y(0) + 20, "0", SEC, "middle", 14, 600))
        o.append(text(x + w / 2, H - B + 22, BINS[i], INK, "middle", 13.5, 600 if heavy else 400))
    o.append(text((L + W - R) / 2, H - 12, "Daily rainfall (mm)", SEC, "middle"))
    return frame("Mean log sales by rainfall bin", "".join(o))


def fig2(version):
    L, R, T, B = 66, 118, 74, 56
    y = scale(-25, 10, H - B, T)
    x = scale(-3, 5, L + 14, W - R - 4)
    o = [text(14, 22, "Sales around a rain day", INK, size=13, weight=600),
         text(14, 40, f"Percent deviation from the market mean; next-day rebound is {RAIN[version][4]:.1f}% after any rain", SEC, size=12.5)]
    # rain-day band
    o.append(f'<rect x="{x(-0.5):.1f}" y="{T - 4}" width="{x(0.5) - x(-0.5):.1f}" height="{y(-25) - T + 4:.1f}" fill="#f0efec"/>')
    o.append(text(x(0), T - 10, "Rain day", SEC, "middle", 12.5))
    for t in (-20, -10, 0, 10):
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="{AXIS if t == 0 else GRID}" stroke-width="{1.5 if t == 0 else 1}"/>')
        o.append(text(L - 10, y(t) + 4, (f"{t}".replace("-", "−") + "%") if t else "0%", anchor="end"))
    for d in DAYS:
        o.append(text(x(d), H - B + 22, f"{d}", INK if d == 0 else SEC, "middle", 13, 600 if d == 0 else 400))
    o.append(text((L + W - R) / 2, H - 12, "Days since the rain day", SEC, "middle"))

    def line(vals, c, label, lab_dy=0):
        pts = " ".join(f"{x(d):.1f},{y(v):.1f}" for d, v in zip(DAYS, vals))
        s = f'<polyline fill="none" stroke="{c}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round" points="{pts}"/>'
        s += "".join(f'<circle cx="{x(d):.1f}" cy="{y(v):.1f}" r="{4.5 if d in (0, 1) else 3.2}" fill="{c}" stroke="#ffffff" stroke-width="1.8"/>'
                     for d, v in zip(DAYS, vals))
        ly = y(vals[-1]) + lab_dy
        s += f'<line x1="{x(5) + 10:.1f}" x2="{x(5) + 26:.1f}" y1="{ly:.1f}" y2="{ly:.1f}" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'
        s += text(x(5) + 32, ly + 4, label, INK, weight=600)
        return s

    o.append(line(HEAVY, RED, "Heavy rain", 24))
    o.append(line(RAIN[version], BLUE, "Any rain", -8))
    o.append(text(x(0) + 12, y(HEAVY[3]) + 5, f"{HEAVY[3]:.1f}".replace("-", "−"), INK, size=13.5, weight=600))
    o.append(text(x(0) + 14, y(RAIN[version][3]) + 5, f"{RAIN[version][3]:.1f}".replace("-", "−"), INK, size=13.5, weight=600))
    o.append(text(x(1) + 10, y(RAIN[version][4]) - 8, f"+{RAIN[version][4]:.1f}", INK, size=13.5, weight=600))
    return frame("Sales around a rain day", "".join(o))


for v, d in (("base", HERE / "base" / "figures"), ("new", HERE / "proposed" / "figures")):
    d.mkdir(parents=True, exist_ok=True)
    (d / "fig1_bins.svg").write_text(fig1())
    (d / "fig2_recovery.svg").write_text(fig2(v))
