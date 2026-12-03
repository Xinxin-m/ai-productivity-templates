#!/usr/bin/env python3
"""Build (or reset) the template demo page with neutral sample text, and optionally serve it.

    python3 make_demo.py [--out DIR] [--port N | --serve]      rebuild the page and its starting state in DIR (default: ./site); with --port N or --serve (a free port) then serve it

The demo's state lives only in DIR (page, edits file, agent file); running this again restores the starting state.
Never point --out at a real project folder or at a git clone."""
import argparse, json, shutil, socket, subprocess, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path.insert(0, str(KIT))
LONG = ("The survey covers twelve towns along the coast and asks residents how they get to work. " * 2 +
        "Most of them drive, a quarter take the bus, and a small group cycle on the new lanes. " * 2)


def doc(v):
    mid = "Cycling grew faster than any other mode after the lanes opened. " if v else ""
    return f"""# Commuting survey

## Overview

The survey covers twelve towns. {"Residents were asked about their usual route." if v else "Residents were asked how they travel."}

{LONG}{mid}{LONG}

Bus ridership held steady across the period, with small dips in winter. {"We attribute the dips to weather." if v else ""}

## Results

Cycling is the fastest growing mode. {"The growth is concentrated in the three largest towns." if v else ""}

| Mode | Share 2024 | Share 2025 |
|---|---|---|
| Car | 61% | {"58%" if v else "60%"} |
| Bus | 24% | 24% |
| Bike | 7% | {"11%" if v else "9%"} |

![Commuters by mode in 2025{" (updated)" if v else ""}](figs/mode.svg)

Walking was not measured in this round. {"A later round will add it." if v else ""}

## Notes

This paragraph is identical in both versions and is not shown as a change.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "site"))
    ap.add_argument("--port", type=int, default=0, help="serve on this port (default: build only)")
    ap.add_argument("--serve", action="store_true", help="serve on a free port")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if "ai-productivity-templates" in str(out):
        raise SystemExit("refusing to write inside the GitHub clone")
    if out.exists():
        shutil.rmtree(out)
    (out / "src").mkdir(parents=True)
    (out / "src/figs").mkdir()
    (out / "src/figs/mode.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="360" height="120"><rect width="360" height="120" fill="#f4f4f0"/>'
        '<rect x="20" y="20" width="200" height="20" fill="#3d5a80"/><rect x="20" y="50" width="80" height="20" fill="#5f8f6e"/>'
        '<rect x="20" y="80" width="36" height="20" fill="#c0764a"/><text x="230" y="35" font-size="12">Car</text>'
        '<text x="110" y="65" font-size="12">Bus</text><text x="66" y="95" font-size="12">Bike</text></svg>')
    (out / "src/base.md").write_text(doc(0))
    (out / "src/proposed.md").write_text(doc(1))
    page = out / "demo.html"
    subprocess.run([sys.executable, KIT / "build_paper_diff.py", "--old", out / "src/base.md", "--new", out / "src/proposed.md", "--out", page,
                    "--title", "Template demo: commuting survey", "--old-label", "Base", "--new-label", "Proposed", "--user", "You"], check=True)
    import paper_diff_agent as A
    pg = A.Page(page)
    units = [u for u in pg.units if u["kind"] == "prose"]
    now = datetime.now(timezone.utc)
    iso = lambda m: (now - timedelta(minutes=m)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    first = next(u for u in units if u["old"].startswith("The survey covers twelve towns."))
    long_ = next(u for u in units if len(u["old"]) > 500)
    bus = next(u for u in units if u["old"].startswith("Bus ridership"))
    cyc = next(u for u in units if u["old"].startswith("Cycling is"))
    walk = next(u for u in units if u["old"].startswith("Walking"))
    cm = lambda cid, text, m, **kw: {"id": cid, "text": text, "created": iso(m), "updated": iso(m), **kw}
    meta = lambda u: {"kind": "prose", "file": u["file"], "line": u["line"], "where": u["where"], "old": u["old"], "proposed": u["new"]}
    edits = {"v": 2, "page": "demo.html", "updated": iso(1), "archived": [],
             "units": {walk["id"]: {"text": walk["old"], "discarded": True, "updated": iso(30), **meta(walk)}},
             "done": {first["id"]: {"at": iso(60), **meta(first)}, walk["id"]: {"at": iso(20), **meta(walk)}},
             "reviewed": {first["id"]: True, cyc["id"]: True}, "rejected": {}, "applied": {},
             "comments": {long_["id"]: [cm("d1", "Say which towns are the three largest.", 50, author="You",
                                           replies=[{"id": "d1r1", "author": "Claude", "text": "Added the three towns to the proposed text.", "created": iso(20)},
                                                    {"id": "d1r2", "author": "You", "by": "user", "text": "Good, thank you.", "created": iso(10)}]),
                                   cm("d2", "Is the winter dip also in the earlier rounds?", 40, author="You", priority=True)],
                          bus["id"]: [cm("d3", "Check the weather warning with the data note.", 36, author="You"),
                                    cm("d4", "Define what counts as a small dip.", 35, author="You"),
                                    cm("d5", "Typo in the last sentence.", 34, author="You", resolved=iso(8))]}}
    (out / "demo.edits.json").write_text(json.dumps(edits, indent=1))
    agent = {"patches": [{"id": "demo-propose", "created": iso(5), "ops": [
        {"op": "propose", "unit": bus["id"], "text": bus["new"].rstrip() + " The dips are largest in the two northern towns.", "comment": "d3",
         "note": "Added a sentence on where the dips are largest, as the data note describes."},
        {"op": "addressed", "comment": "d3"}]}]}
    (out / "demo.agent.json").write_text(json.dumps(agent, indent=1))
    print(f"demo built in {out}")
    if a.serve and not a.port:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            a.port = s.getsockname()[1]
    if a.port:
        print(f"open http://127.0.0.1:{a.port}/demo.html   (re-run this script to restore the starting state)", flush=True)
        subprocess.run([sys.executable, KIT / "serve_editable.py", "--root", out, "--port", str(a.port)])


if __name__ == "__main__":
    main()
