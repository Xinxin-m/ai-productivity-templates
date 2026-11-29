"""Chart specifications for the fictional market maker's trading day.

The example sets the scales in a 1120 x 396 drawing area. The kit draws the paths,
clips the event marks to the moving edge and builds the labels and observations.
"""

import math
from html import escape

import deck_kit as K
from deck_kit import reveal, trace_time as when


def text(x, y, words, *, color="ink-soft", size=20, weight=400, anchor="start", attrs=""):
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" {attrs} '
        f'style="fill:var(--{color});font-size:{size}px;font-weight:{weight}">{escape(str(words))}</text>'
    )


def rule(x1, y1, x2, y2, color="line", width=1, dash=""):
    return (
        f'<line x1="{x1:.2f}" x2="{x2:.2f}" y1="{y1:.2f}" y2="{y2:.2f}" '
        f'stroke="var(--{color})" stroke-width="{width}" stroke-dasharray="{dash or "none"}"/>'
    )


def scale(lo, hi, a, b):
    return lambda v: a + (b - a) * (v - lo) / (hi - lo)


def path(points):
    return "M" + "L".join(f"{x:.2f},{y:.2f}" for x, y in points)


def axes(x, y, xticks, yticks, *, box, xtitle, ytitle, limit=None):
    left, right, bottom = box
    items = [
        reveal(0, text(0, 25, ytitle, color="ink", weight=600, attrs='data-axis="y"')),
        reveal(
            0.05,
            rule(left, bottom, right, bottom, "axis")
            + text((left + right) / 2, 386, xtitle, anchor="middle", attrs='data-axis="x"'),
        ),
    ]
    for v, label in yticks:
        threshold = limit is not None and abs(v) == limit
        items.append(
            reveal(
                0.06,
                rule(
                    left,
                    y(v),
                    right,
                    y(v),
                    "axis" if threshold or v == 0 else "line",
                    1.3 if threshold or v == 0 else 1,
                    "5 5" if threshold else "",
                )
                + text(left - 13, y(v) + 6, label, anchor="end"),
            )
        )
    for v, label in xticks:
        px = x(v)
        items.append(
            reveal(
                when((px - left) / (right - left)),
                rule(px, bottom, px, bottom + 5, "axis") + text(px, bottom + 31, label, anchor="middle"),
            )
        )
    return "".join(items)


def signed(v, digits=0):
    return ("−" if v < 0 else "+" if v > 0 else "") + f"{abs(v):,.{digits}f}"


def money(v, digits=0):
    return ("−" if v < 0 else "+") + f"${abs(v):,.{digits}f}"


def book(sim):
    outer = max(dist for dist, qty in sim.LEVELS)
    levels = sorted(
        [(d, q, True) for d, q in sim.LEVELS] + [(d, q, False) for d, q in sim.OTHERS if d <= outer]
    )
    depth = sum(q for _, q, _ in levels)
    domain = 1.1 * outer
    left, right, base = 80, 1055, 311
    x = scale(-domain, domain, left, right)
    y = scale(0, depth, base, 57)
    ticks = sorted({d * i for d, _ in sim.LEVELS for i in (-1, 1)} | {0})
    items = [
        axes(
            x,
            y,
            [(v, signed(v)) for v in ticks],
            [(v, f"{v:,}") for v in range(0, depth + 1, 250)],
            box=(left, right, base),
            xtitle="Distance from midpoint (basis points)",
            ytitle="Cumulative posted size (XYZ)",
        )
    ]
    points, labels, risers = [(0, 0)], [], []
    size = 0
    for d, q, maker in levels:
        points += [(d, size), (d, size + q)]
        if maker:
            for side, col in [(-1, "buy"), (1, "sell")]:
                xx = x(d * side)
                risers.append(rule(xx, y(size), xx, y(size + q), col, 4.5))
                labels.append(
                    reveal(
                        when((xx - left) / (right - left)),
                        text(
                            xx - side * 10,
                            y(size + q / 2) + 7,
                            str(q),
                            color=col,
                            anchor="end" if side == 1 else "start",
                            weight=600,
                        ),
                    )
                )
        size += q
    points.append((domain, size))
    shapes = []
    for side, col in [(-1, "buy"), (1, "sell")]:
        pts = [(x(side * d), y(q)) for d, q in points]
        shapes.append(
            f'<path d="{path(pts + [(x(side * domain), base)])}Z" fill="var(--{col})" opacity=".075"/>'
        )
    edge = [(x(-d), y(q)) for d, q in reversed(points)] + [(x(d), y(q)) for d, q in points[1:]]
    items.append(K.trace("depth", edge, "muted", 1.7, before="".join(shapes), after="".join(risers)))
    items += labels
    for side, col, name in [(-1, "buy", "Maker bids"), (1, "sell", "Maker asks")]:
        xx = x(side * outer * 0.64)
        items.append(
            reveal(
                when((xx - left) / (right - left)),
                text(
                    xx, 99, name, color=col, weight=650, size=24, anchor="middle", attrs='class="legend"'
                ),
            )
        )
    items += [
        reveal(0.02, rule(862, 18, 886, 18, "muted", 2) + text(898, 25, "Other orders")),
        reveal(
            when(0.5),
            text(x(0), 207, f"${sim.P0:.2f}", color="ink", size=25, weight=600, anchor="middle")
            + text(x(0), 235, "Midpoint", anchor="middle")
            + rule(x(0), 246, x(0), base - 4, "axis", 1, "3 4"),
        ),
    ]
    return "".join(items)


def price(sim, r, first_hedge):
    day = sim.DAY
    mid = r["mid"][:day]
    fills = r["maker"]
    prices = [f["p"] for f in fills]
    lower = math.floor(min(min(mid), min(prices)) * 10) / 10
    upper = math.ceil(max(max(mid), max(prices)) * 10) / 10
    left, right, base = 83, 947, 311
    x = scale(0, day, left, right)
    y = scale(lower, upper, base, 51)
    items = [
        axes(
            x,
            y,
            [(h * 3600, f"{h:02d}:00") for h in range(0, 25, 6)],
            [(v / 5, f"{v / 5:.2f}") for v in range(math.ceil(lower * 5), math.floor(upper * 5) + 1)],
            box=(left, right, base),
            xtitle="Time of day (hours)",
            ytitle="Price per XYZ (USD)",
        )
    ]
    extrema = {0, day - 1}
    for start in range(0, day, 60):
        minute = range(start, min(start + 60, day))
        extrema.update([min(minute, key=mid.__getitem__), max(minute, key=mid.__getitem__)])
    points = [(x(t), y(mid[t])) for t in sorted(extrema)]
    marks = []
    # Batch each side into one SVG path while retaining every execution price and time.
    for side, col, name, legend_x in [(1, "buy", "Maker buys", 720), (-1, "sell", "Maker sells", 909)]:
        tips = [
            f"M{x(f['t']):.2f},{y(f['p']):.2f}l-1.65,{side * 3.7}h3.3z" for f in fills if f["d"] == side
        ]
        marks.append(f'<path d="{"".join(tips)}" fill="var(--{col})" opacity=".72"/>')
        items.append(
            reveal(
                0.02,
                K.event_mark(legend_x, 17, col, col, 5)
                + text(legend_x + 16, 25, name, weight=550, attrs='class="legend"'),
            )
        )
    items.append(K.trace("midpoint", points, "ink", 1.45, before="".join(marks)))
    items.append(reveal(when(1), K.direct_label(right, y(mid[-1]), "Midpoint", f"${mid[-1]:.2f}")))
    start = max(0, first_hedge["t"] // 60 * 60)
    end = start + 120
    detail = [f for f in fills if start <= f["t"] < end]
    local = mid[start:end]
    lo = math.floor(min(local + [f["p"] for f in detail]) * 100) / 100
    hi = math.ceil(max(local + [f["p"] for f in detail]) * 100) / 100
    dx, dy = scale(start, end - 1, 224, 471), scale(lo, hi, 145, 81)

    def clock(t):
        return f"{t // 3600:02d}:{t % 3600 // 60:02d}"

    inset = [
        text(224, 65, f"{clock(start)} to {clock(end)}", color="ink", weight=600),
        rule(224, 81, 471, 81),
        rule(224, 145, 471, 145),
        text(211, 88, f"{hi:.2f}", anchor="end"),
        text(211, 150, f"{lo:.2f}", anchor="end"),
        f'<path d="{path([(dx(start + i), dy(p)) for i, p in enumerate(local)])}" '
        'fill="none" stroke="var(--ink)" stroke-width="1.65"/>',
    ]
    for f in detail:
        col = "buy" if f["d"] > 0 else "sell"
        inset.append(K.event_mark(dx(f["t"]), dy(f["p"]), col, col, 4.4))
    items.append(
        K.inset(
            (143, 40, 345, 117),
            (x(first_hedge["t"]), y(mid[first_hedge["t"]])),
            "".join(inset),
            at=when(end / day),
        )
    )
    return "".join(items)


def position(sim, r, start, end):
    left, right, base = 87, 913, 311
    fills = [f for f in r["fills"] if start <= f["t"] < end]
    pos = r["pos"][start - 1] if start else 0
    steps = [(start, pos)]
    hedges = []
    for f in fills:
        steps.append((f["t"], pos))
        pos += f["d"] * f["q"]
        steps.append((f["t"], pos))
        if not f["level"]:
            hedges.append((f["t"], pos))
    steps.append((end, pos))
    lo = math.floor(min(-sim.LIMIT, min(p for _, p in steps)) / 400) * 400
    hi = math.ceil(max(sim.LIMIT, max(p for _, p in steps)) / 400) * 400
    x, y = scale(start, end, left, right), scale(lo, hi, base, 58)
    xticks = [(t, f"{t // 3600:02d}:{t % 3600 // 60:02d}") for t in range(start, end + 1, 300)]
    band = f'<rect x="{left}" y="{y(sim.LIMIT):.2f}" width="{right - left}" height="{y(-sim.LIMIT) - y(sim.LIMIT):.2f}" fill="var(--position)" opacity=".055"/>'
    items = [
        reveal(0.04, band),
        axes(
            x,
            y,
            xticks,
            [(v, signed(v)) for v in range(lo, hi + 1, 400)],
            box=(left, right, base),
            xtitle="Time of day (hours and minutes)",
            ytitle="Position (XYZ)",
            limit=sim.LIMIT,
        ),
    ]
    marks = "".join(K.event_mark(x(t), y(p), "hedge", "diamond", 6) for t, p in hedges)
    items.append(K.trace("position", [(x(t), y(p)) for t, p in steps], "position", 2.3, after=marks))
    for value, name in [(sim.LIMIT, "Upper trigger"), (-sim.LIMIT, "Lower trigger")]:
        items.append(reveal(0.1, text(right + 17, y(value) + 6, name)))
    items += [
        reveal(
            when(1),
            K.direct_label(right, y(pos), "Position", f"{signed(pos)} XYZ", color="position", dy=-18),
        ),
        reveal(
            0.07,
            K.event_mark(762, 17, "hedge", "diamond", 6)
            + text(780, 25, "Position after hedge", attrs='class="legend"'),
        ),
    ]
    return "".join(items), len(hedges)


def markouts(sim, means):
    left, right, base = 83, 879, 307
    horizons = sim.HORIZONS
    x = lambda h: scale(0, math.log(horizons[-1]), left, right)(math.log(h))
    values = [v for series in means.values() for v in series]
    lo, hi = 2 * math.floor(min(values) / 2) - 0.65, 2 * math.ceil(max(values) / 2) + 0.65
    y = scale(lo, hi, base, 51)
    ticks = [
        (h, label)
        for h, label in [(1, "1 s"), (10, "10 s"), (60, "1 min"), (300, "5 min"), (3600, "1 h")]
    ]
    items = [
        axes(
            x,
            y,
            ticks,
            [(v, signed(v)) for v in range(2 * math.ceil(lo / 2), 2 * math.floor(hi / 2) + 1, 2)],
            box=(left, right, base),
            xtitle="Time after the fill (log scale)",
            ytitle="Mean markout (basis points)",
        )
    ]
    for informed, col, name in [
        (False, "muted", "Uninformed takers"),
        (True, "informed", "Informed takers"),
    ]:
        points = [(x(h), y(v)) for h, v in zip(horizons, means[informed])]
        samples = "".join(
            f'<circle cx="{px:.2f}" cy="{py:.2f}" r="3.1" fill="var(--bg)" stroke="var(--{col})" stroke-width="1.7"/>'
            for px, py in points
        )
        items.append(K.trace(col, points, col, 2.8 if informed else 1.9, after=samples))
        items.append(
            reveal(
                when(1),
                K.direct_label(
                    right, points[-1][1], name, signed(means[informed][-1], 2) + " bp", color=col
                ),
            )
        )
    return "".join(items)


def pnl(sim, r):
    left, right, base = 83, 884, 310
    samples = [(0, 0, 0), *r["cum"]]
    series = [
        ("Spread captured", "spread", [s for _, s, _ in samples]),
        ("Position", "position", [p for _, _, p in samples]),
        ("Before fees", "ink", [s + p for _, s, p in samples]),
    ]
    vals = [v for _, _, vs in series for v in vs]
    lo, hi = 500 * math.floor(min(vals) / 500), 500 * math.ceil(max(vals) / 500)
    x, y = scale(0, sim.DAY, left, right), scale(lo, hi, base, 54)
    items = [
        axes(
            x,
            y,
            [(h * 3600, f"{h:02d}:00") for h in range(0, 25, 6)],
            [(v, f"{v:,}".replace("-", "−")) for v in range(1000 * math.ceil(lo / 1000), hi + 1, 1000)],
            box=(left, right, base),
            xtitle="Time of day (hours)",
            ytitle="Cumulative profit and loss (USD)",
        )
    ]
    for name, col, values in series:
        points = [(x(s[0]), y(v)) for s, v in zip(samples, values)]
        items.append(K.trace(col, points, col, 3 if col == "ink" else 2))
        items.append(
            reveal(when(1), K.direct_label(right, points[-1][1], name, money(values[-1]), color=col))
        )
    return "".join(items)
