#!/usr/bin/env python3
"""Build deck.html (6 slides) and seed its history: v0 Base, v1 You, v2 Claude (3 pending changes on 2 slides),
plus one staged slide in Proposed. Each run replaces .collab/deck.html/."""
import argparse, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLLAB = HERE.parent / "collab" / "collab.py"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("doc", nargs="?", type=Path, default=HERE / "deck.html", help="deck to build and seed (default: deck.html here)")
DOC = parser.parse_args().doc

STYLE = """<style>
:root{--measure:960px}
.draft-slide{background:#fcfcfb;color:#0b0b0b;border-inline:1px solid #e1e0d9;padding:5px 40px;font:17px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;white-space:normal;font-variant-numeric:tabular-nums}
.draft-slide.first{padding-top:30px;border-top:1px solid #e1e0d9;border-radius:10px 10px 0 0}
.draft-slide.last{padding-bottom:30px;border-bottom:1px solid #e1e0d9;border-radius:0 0 10px 10px;margin-bottom:28px}
.draft-slide.first.last{border-radius:10px}
.draft-slide h1,.draft-slide h2,.draft-slide p,.draft-slide ul{margin:0}
.draft-slide h1{font-size:44px;line-height:1.1;font-weight:650;letter-spacing:-.02em}
.draft-slide h2{font-size:28px;line-height:1.2;font-weight:650;letter-spacing:-.015em}
.draft-slide .sub{color:#52514e;margin-top:10px;font-size:18px}
.draft-slide .eyebrow{color:#2a78d6;font-size:13px;font-weight:650;letter-spacing:.12em;text-transform:uppercase;margin-bottom:14px}
.draft-slide[data-slide=cover]{background:#101418;color:#f0efec;border-color:#101418}
.draft-slide[data-slide=cover] .sub{color:#a9b2bd}
.draft-slide[data-slide=cover] .eyebrow{color:#6da7ec}
.draft-slide[data-slide=cover].first{padding-top:84px}
.draft-slide[data-slide=cover].last{padding-bottom:84px}
.draft-slide ul{padding-left:22px}
.draft-slide li{margin:6px 0}
.draft-slide li::marker{color:#2a78d6}
.draft-slide svg{display:block;max-width:100%;height:auto;overflow:visible}
.draft-slide svg text{font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;font-variant-numeric:tabular-nums;fill:#52514e}
.draft-slide svg .k{fill:#0b0b0b;font-weight:600}
.draft-slide svg.n{display:none}
.draft-slide .cap{font-size:14px;color:#52514e}
.draft-slide .stats{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:14px 0 4px}
.draft-slide .stats div{border:1px solid #e1e0d9;border-radius:10px;padding:12px 16px}
.draft-slide .stats b{display:block;font-size:30px;line-height:1.15;font-weight:650;letter-spacing:-.02em}
.draft-slide .stats span{font-size:13px;color:#52514e}
.draft-slide table{border-collapse:collapse;width:100%;font-size:16px}
.draft-slide th,.draft-slide td{padding:9px 12px;border-bottom:1px solid #e1e0d9;text-align:right}
.draft-slide th:first-child,.draft-slide td:first-child{text-align:left}
.draft-slide th{font-weight:600;font-size:13px;color:#52514e;letter-spacing:.01em;border-bottom:1.5px solid #0b0b0b}
.draft-slide math{font-size:24px}
.para:has(> .prose > .draft-slide){padding:0;margin:0}
.slide-preview-content .draft-slide.last{margin-bottom:0}
@media(max-width:800px){.draft-slide table{font-size:14px}.draft-slide th,.draft-slide td{padding:8px 4px;overflow-wrap:normal;word-break:normal}.draft-slide th{font-size:11px}.draft-slide svg.w{display:none}.draft-slide svg.n{display:block}main .draft-slide{padding-inline:16px}.draft-slide h1{font-size:34px}.draft-slide .stats{grid-template-columns:1fr}}
</style>"""

# Fictional company Fernlight, quarterly business review for July to September 2026 (all numbers made up).
INK, SEC, GRID, AXIS, BLUE, LBLUE, RED = "#0b0b0b", "#52514e", "#e1e0d9", "#c3c2b7", "#2a78d6", "#86b6ef", "#e34948"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep"]
NET_NEW = [52, 60, 90, 52, 73, 56, 75, 67, 63]    # net new MRR per month, USD thousands
PLAN = [56, 58, 62, 60, 62, 64, 62, 62, 62]
NRR = [("Starter", 0.96), ("Team", 1.04), ("Business", 1.19), ("Enterprise", 1.10)]

def chart(c=False):
    W, H, ml, mr, mt, mb = (380, 300, 34, 44, 52, 34) if c else (860, 340, 56, 70, 46, 40)
    fs, fl = (12, 11) if c else (14, 13)
    ph = H - mt - mb
    Y = lambda v: mt + ph * (1 - v / 100)
    slot = (W - ml - mr) / len(MONTHS)
    bw = slot * 0.6
    o = [f'<svg class="{"n" if c else "w"}" viewBox="0 0 {W} {H}" role="img" aria-label="Net new MRR by month against plan, January to September 2026">']
    o.append(f'<text x="0" y="14" font-size="{fl}">Net new MRR (USD thousands)</text>')
    for g in (0, 25, 50, 75, 100):
        o.append(f'<line x1="{ml}" x2="{W-mr}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" stroke="{AXIS if g == 0 else GRID}"/>'
                 f'<text x="{ml-8}" y="{Y(g)+4:.1f}" font-size="{fl}" text-anchor="end">{g}</text>')
    for i, (m, v) in enumerate(zip(MONTHS, NET_NEW)):
        x = ml + slot * i + (slot - bw) / 2
        q3 = i >= 6
        o.append(f'<rect x="{x:.1f}" y="{Y(v):.1f}" width="{bw:.1f}" height="{Y(0)-Y(v):.1f}" rx="{3 if c else 4}" fill="{BLUE if q3 else AXIS}"/>')
        o.append(f'<text x="{x+bw/2:.1f}" y="{H-mb+(18 if c else 22)}" font-size="{fs if not c else fl}" text-anchor="middle" class="k" style="font-weight:{600 if q3 else 400}">{m}</text>')
        if q3:
            o.append(f'<text x="{x+bw/2:.1f}" y="{Y(v)-7:.1f}" font-size="{fs}" text-anchor="middle" class="k">{v}</text>')
    for i, p in enumerate(PLAN):
        x0 = ml + slot * i + 2; x1 = ml + slot * (i + 1) - 2
        o.append(f'<line x1="{x0:.1f}" x2="{x1:.1f}" y1="{Y(p):.1f}" y2="{Y(p):.1f}" stroke="{INK}" stroke-width="2" stroke-dasharray="{"4 3" if c else "6 4"}"/>')
    xe = ml + slot * len(MONTHS)
    o.append(f'<text x="{xe+6:.1f}" y="{Y(PLAN[-1])+4:.1f}" font-size="{fs}" class="k">Plan</text>')
    qx0, qx1 = ml + slot * 6 + 4, xe - 4
    label = "Q3: $204k vs plan $186k" if c else "Q3: $204k against a plan of $186k"
    xm = (qx0 + qx1) / 2 if not c else qx1
    o.append(f'<line x1="{qx0:.1f}" x2="{qx1:.1f}" y1="{mt-12}" y2="{mt-12}" stroke="{BLUE}" stroke-width="2"/>'
             f'<text x="{xm:.1f}" y="{mt-20}" font-size="{fs}" text-anchor="{"end" if c else "middle"}" class="k">{label}</text>')
    o.append("</svg>")
    return "".join(o)

def lollipop(c=False):
    W, H, ml, mr, mt = (380, 250, 74, 44, 56) if c else (860, 250, 120, 60, 54)
    fs, fl = (12, 11) if c else (15, 13)
    lo, hi = 0.90, 1.22
    X = lambda v: ml + (W - ml - mr) * (v - lo) / (hi - lo)
    rowh = (H - mt - 36) / len(NRR)
    o = [f'<svg class="{"n" if c else "w"}" viewBox="0 0 {W} {H}" role="img" aria-label="Net revenue retention by plan">']
    o.append(f'<text x="0" y="14" font-size="{fl}">{"NRR by plan, 12 months to Sep 2026 (%)" if c else "Net revenue retention by plan, twelve months to September 2026 (%)"}</text>')
    for g in (0.9, 1.0, 1.1, 1.2):
        o.append(f'<line x1="{X(g):.1f}" x2="{X(g):.1f}" y1="{mt-6}" y2="{H-36}" stroke="{INK if g == 1.0 else GRID}" stroke-width="{1.5 if g == 1.0 else 1}"/>'
                 f'<text x="{X(g):.1f}" y="{H-14}" font-size="{fl}" text-anchor="middle">{g*100:.0f}%</text>')
    o.append(f'<text x="{X(1.0)+8:.1f}" y="{mt-16}" font-size="{fl}">100% means no net growth</text>')
    for i, (name, v) in enumerate(NRR):
        y = mt + rowh * i + rowh / 2
        col = BLUE if v >= 1 else RED
        o.append(f'<text x="{ml-12}" y="{y+5:.1f}" font-size="{fs}" text-anchor="end" class="k">{name}</text>')
        o.append(f'<line x1="{X(1.0):.1f}" x2="{X(v):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="4" stroke-linecap="round"/>')
        o.append(f'<circle cx="{X(v):.1f}" cy="{y:.1f}" r="{7 if c else 8}" fill="{col}" stroke="#fcfcfb" stroke-width="2.5"/>')
        o.append(f'<text x="{X(v)+(14 if v >= 1 else -14):.1f}" y="{y+5:.1f}" font-size="{fs}" text-anchor="{"start" if v >= 1 else "end"}" class="k">{v*100:.0f}%</text>')
    o.append("</svg>")
    return "".join(o)

def deck(headline, mid_cov, note):
    S = []
    def slide(sid, *blocks):
        for k, b in enumerate(blocks):
            cls = "draft-slide" + (" first" if k == 0 else "") + (" last" if k == len(blocks) - 1 else "")
            S.append(f'<div class="{cls}" data-slide="{sid}">{b}</div>')
    slide("cover", '<p class="eyebrow">Quarterly business review</p><h1>Fernlight: Q3 2026</h1><p class="sub">July to September. Synthetic data for illustration.</p>')
    slide("summary", "<h2>Net new revenue beat plan, and expansion did the work</h2>", f"<p>{headline}</p>",
          '<div class="stats"><div><b>$2.33M</b><span>MRR at the end of September</span></div><div><b>113%</b><span>Net revenue retention</span></div><div><b>$204k</b><span>Net new MRR in the quarter</span></div></div>',
          "<ul><li>MRR ended September at $2.33M, up 9.7% in the quarter.</li><li>Expansion added $164k, against a plan of $120k.</li><li>New-customer MRR was $128k, below the plan of $150k.</li></ul>")
    slide("monthly", "<h2>All three months of Q3 ran above plan</h2>", chart() + chart(True),
          '<p class="cap">Net new MRR is new-customer MRR plus expansion, minus contraction and churn. Dashed marks are the monthly plan; Q3 bars are blue.</p>')
    slide("retention", "<h2>Larger plans keep and grow their revenue</h2>",
          '<p><math display="block"><mi>NRR</mi><mo>=</mo><mfrac><mrow><msub><mi>M</mi><mn>0</mn></msub><mo>+</mo><mi>E</mi><mo>&#8722;</mo><mi>C</mi><mo>&#8722;</mo><mi>X</mi></mrow><msub><mi>M</mi><mn>0</mn></msub></mfrac></math></p>',
          "<p>NRR is net revenue retention. M<sub>0</sub> is the MRR of customers who were paying twelve months ago, E is the expansion from those customers, C their contraction and X their churn, all in USD per month.</p>",
          lollipop() + lollipop(True))
    slide("pipeline", "<h2>Pipeline for Q4 by segment</h2>",
          "<table><tr><th>Segment</th><th>Open pipeline ($k)</th><th>Q4 target ($k)</th><th>Coverage</th><th>Win rate</th></tr>"
          "<tr><td>Enterprise</td><td>1,260</td><td>420</td><td>3.0x</td><td>24%</td></tr>"
          f"<tr><td>Mid-market</td><td>910</td><td>350</td><td>{mid_cov}</td><td>31%</td></tr>"
          "<tr><td>Small business</td><td>540</td><td>240</td><td>2.3x</td><td>36%</td></tr>"
          "<tr><td>Self-serve</td><td>310</td><td>140</td><td>2.2x</td><td>18%</td></tr></table>",
          f"<p>{note}</p>")
    slide("next", "<h2>Next quarter</h2>", "<ul><li>Add a renewal owner to every Enterprise account.</li><li>Close the new-customer gap in Mid-market.</li><li>Send the pipeline table to the sales team.</li></ul>")
    return STYLE + "\n\n" + "\n\n".join(S) + "\n"

V1 = deck("Net new MRR was $204k, 10% ahead of plan.", "2.9x", "Enterprise has the most pipeline.")
V2 = V1.replace("Expansion added $164k, against a plan of $120k.", "Expansion added $164k, against a plan of $120k, the most this year.")  # You
V3 = deck("Net new MRR was $204k, 10% ahead of plan. Expansion more than covered new-customer MRR that came in $22k under plan.", "2.6x", "Enterprise has the most pipeline and 3.0x coverage. Self-serve is the thinnest at 2.2x.")
V3 = V3.replace("Expansion added $164k, against a plan of $120k.", "Expansion added $164k, against a plan of $120k, the most this year.")

PROPOSED = '<div class="draft-slide first" data-slide="renewals"><h2>Proposal: a renewal owner for every Enterprise account</h2></div>\n\n<div class="draft-slide last" data-slide="renewals"><ul><li>Assign one customer-success owner to each of the 125 Enterprise accounts before the Q4 renewal window.</li><li>Expected gain: Enterprise net revenue retention from 110% toward the 119% that Business reaches.</li><li>Cost: two hires, starting in October.</li></ul></div>\n'

def run(*a):
    subprocess.run([sys.executable, str(COLLAB), *map(str, a)], check=True, stdout=subprocess.DEVNULL)

def main():
    shutil.rmtree(DOC.parent / ".collab" / DOC.name, ignore_errors=True)
    tmp = Path(tempfile.mkdtemp()); now = time.time()
    for name, text, age in (("v1.html", V1, 7200), ("v2.html", V2, 3600)):
        (tmp / name).write_text(text); os.utime(tmp / name, (now - age,) * 2)
    DOC.write_text(V3); os.utime(DOC, (now - 600,) * 2)
    run("init", DOC, "--force", "--version", f"{tmp/'v1.html'}:Base:first draft", "--version", f"{tmp/'v2.html'}:You:added the month-high note", "--author", "Claude", "--note", "corrected the coverage figure and tightened the summary")
    (tmp / "slide.html").write_text(PROPOSED)
    run("propose", DOC, "--page", "6", "--mode", "insert", "--html", tmp / "slide.html", "--author", "Claude", "--note", "staged for your approval")
    print("seeded", DOC)

main()
