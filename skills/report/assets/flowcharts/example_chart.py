"""The template flow chart: a neutral story chart ("How a funding shock spreads") and one
hypothesis as a short chain, in the spec format of flowchart_kit. The structure (10 boxes in
4 columns, 4 kinds plus a dashed alternative, 3 line styles, 13 arrows) is the reference
structure; the content is a made-up example.

    python example_chart.py [out_dir]          # a Python with Playwright and Chromium

Copy this file as the starting point of a new chart: keep the structure, replace the content.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flowchart_kit as fk

# What a colour means: the role of the box. What a line style means: the kind of link.
KINDS = {
    "state":   {"color": "grey",   "label": "State"},
    "action":  {"color": "green",  "label": "A hit firm's own response"},
    "peer":    {"color": "blue",   "label": "The other firms"},
    "outcome": {"color": "orange", "label": "Credit and output"},
    "alt":     {"color": "grey",   "label": "Alternative explanation", "dashed": True},
}
LINKS = {
    "link":   {"style": "solid",  "label": "Hypothesised link, with its hypothesis letter"},
    "acct":   {"style": "dotted", "label": "Mechanical"},
    "common": {"style": "dashed", "label": "Common cause"},
}

# Read left to right; the number in each title is the reading order.
STORY = {
    "w": 1224, "h": 560, "kinds": KINDS, "links": LINKS,
    "nodes": [
        {"id": "s0", "x": 0, "y": 175, "w": 180, "h": 172, "kind": "state",
         "title": "0. Before the shock",
         "body": ["Each firm's size, leverage, cash holdings, credit lines and reliance on bank loans."]},
        {"id": "s1", "x": 256, "y": 0, "w": 230, "h": 88, "kind": "state",
         "title": "1. Funding shock hits",
         "body": ["A sudden rise in funding costs reaches every firm."]},
        {"id": "a1", "x": 256, "y": 114, "w": 230, "h": 86, "kind": "action",
         "title": "2a. Draw on cash",
         "body": ["Pays from reserves; the buffer shrinks."]},
        {"id": "a2", "x": 256, "y": 218, "w": 230, "h": 86, "kind": "action",
         "title": "2b. Cut or delay",
         "body": ["Postpones projects, or cancels them."]},
        {"id": "a3", "x": 256, "y": 322, "w": 230, "h": 136, "kind": "action",
         "title": "2c. Sell assets",
         "body": ["<b>Defensive:</b> restores the cash it used.", "<b>Strategic:</b> exits a line of business for good."]},
        {"id": "p1", "x": 622, "y": 100, "w": 230, "h": 150, "kind": "peer",
         "title": "3. Suppliers and buyers",
         "body": ["They lose the orders the first firms cancelled. Receivables rise against equity; then they cut too."]},
        {"id": "o1", "x": 978, "y": 100, "w": 236, "h": 100, "kind": "outcome",
         "title": "4. Credit tightens",
         "body": ["Fewer lenders willing to lend, wider loan spreads."]},
        {"id": "o2", "x": 978, "y": 250, "w": 236, "h": 128, "kind": "outcome",
         "title": "5. Output falls more",
         "body": ["The same shock cuts output more. Asset sales at low prices deepen the fall."]},
        {"id": "o3", "x": 978, "y": 428, "w": 236, "h": 132, "kind": "outcome",
         "title": "6. Who gains",
         "body": ["Early cutters: less exposure. Firms that held on gain if the shock reverts, lose if it persists."]},
        {"id": "n", "x": 0, "y": 410, "w": 180, "h": 150, "kind": "alt",
         "title": "Alternative: demand",
         "body": ["A demand shock causes the cuts, the asset sales and the output fall at once."]},
    ],
    "edges": [
        {"from": "s1", "to": "a1", "fs": "b", "ts": "t", "kind": "acct", "label": "costs hit cash", "ff": 0.15, "tf": 0.15, "side": True},
        {"from": "s0", "to": "a1", "fs": "r", "ts": "l"},
        {"from": "s0", "to": "a2", "fs": "r", "ts": "l", "label": "A: buffers"},
        {"from": "s0", "to": "a3", "fs": "r", "ts": "l"},
        {"from": "a2", "to": "p1", "fs": "r", "ts": "l", "label": "B: fewer orders\nfor the rest", "tf": 0.55},
        {"from": "a3", "to": "p1", "fs": "r", "ts": "l", "label": "B: bought by\nthe others", "ff": 0.15, "tf": 0.9, "lf": 0.3},
        {"from": "p1", "to": "o1", "fs": "r", "ts": "l", "label": "C: they cut,\nlending falls", "ff": 0.167, "tf": 0.25},
        {"from": "o1", "to": "p1", "fs": "l", "ts": "r", "label": "less credit,\nmore exposure", "ff": 0.78, "tf": 0.52, "below": True},
        {"from": "o1", "to": "o2", "fs": "b", "ts": "t", "label": "C: same shock, bigger fall", "ff": 0.1, "tf": 0.1, "side": True},
        {"from": "o2", "to": "o3", "fs": "b", "ts": "t", "label": "D: does the shock revert?", "ff": 0.1, "tf": 0.1, "side": True},
        {"from": "a3", "to": "o2", "fs": "r", "ts": "l", "label": "C: strategic exits make the fall last",
         "ff": 0.55, "tf": 0.5, "via": [[920, 396.8], [920, 314]], "lf": 0.42},
        {"from": "n", "to": "a3", "fs": "r", "ts": "l", "kind": "common", "ff": 0.15, "tf": 0.8},
        {"from": "n", "to": "o2", "fs": "r", "ts": "l", "kind": "common", "label": "or: demand moves both at once",
         "ff": 0.75, "tf": 0.8, "via": [[946, 522.5], [946, 352.4]], "lf": 0.4},
    ],
}

# One hypothesis as a chain. No "h" and no "y": fit() gives each box the height its text
# needs and centres it on its "cy" line.
CHAIN = {
    "kinds": KINDS,
    "nodes": [
        {"id": "c1", "x": 0, "cy": 150, "w": 200, "kind": "action", "title": "Hit firms sell assets",
         "body": ["Their asset sales in the event window rise."]},
        {"id": "c2", "x": 253, "cy": 70, "w": 200, "kind": "outcome", "title": "Credit tightens",
         "body": ["Lower collateral values cut what lenders will lend."]},
        {"id": "c3", "x": 253, "cy": 230, "w": 200, "kind": "peer", "title": "Other firms cut more",
         "body": ["They hold more receivables and delay their own projects."]},
        {"id": "c4", "x": 506, "cy": 150, "w": 200, "kind": "outcome", "title": "Same shock, bigger fall",
         "body": ["Each unit of the shock cuts output more."]},
        {"id": "c5", "x": 760, "cy": 150, "w": 200, "kind": "outcome", "title": "The fall lasts",
         "body": ["Strategic exits lower output for good; the rest recovers."]},
    ],
    "edges": [
        {"from": "c1", "to": "c2"}, {"from": "c1", "to": "c3"},
        {"from": "c2", "to": "c4"}, {"from": "c3", "to": "c4"}, {"from": "c4", "to": "c5"},
    ],
}

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("-"):
        sys.exit("usage: python example_chart.py [out_dir]")
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    out.mkdir(parents=True, exist_ok=True)
    fk.build(STORY, out / "example_chart.html", out / "example_chart.png", title="How a funding shock spreads")
    fk.build(CHAIN, out / "example_chain.html", out / "example_chain.png", title="Hypothesis C in one chain", height=420)
