#!/usr/bin/env python3
"""The agent's side of a paper-diff page: read the user's edits, answer with patches, export the approved text.

    python3 paper_diff_agent.py review OLD NEW [--port N] [--out DIR] [--user NAME]   build the page from two versions and serve it
    python3 paper_diff_agent.py status PAGE.html [--json]
    python3 paper_diff_agent.py patch  PAGE.html --unit ID (--text NEW | --text-file F) [--expect CUR] [--note "..."]
                                       [--mode apply|suggest|note] [--done]
    python3 paper_diff_agent.py reply  PAGE.html (--file REPLIES.jsonl | --comment CID --text "...") [--resolve] [--author NAME]
    python3 paper_diff_agent.py propose PAGE.html --unit ID (--text NEW | --text-file F) [--note "why"]
    python3 paper_diff_agent.py flag   PAGE.html --comment CID [--comment CID ...] [--off]
    python3 paper_diff_agent.py export PAGE.html --out FILE_OR_FOLDER
    python3 paper_diff_agent.py since-pass PAGE.html [--json]      what the user changed since the agent last left each unit
    python3 paper_diff_agent.py mark-pass  PAGE.html [--unit ID ...] [--note ".."]   record the state the agent leaves as the new baseline
    python3 paper_diff_agent.py backfill-pass PAGE.html            baseline for a page that has history but no passes file
    python3 paper_diff_agent.py add-comment PAGE.html --unit ID --text ".." [--author NAME]   a comment card under the user's name
    python3 paper_diff_agent.py addressed PAGE.html --comment CID [--text "one line"]  tick the comment green, with a reply
    python3 paper_diff_agent.py done PAGE.html --unit ID [--unit ID ...] [--force]   move ticked, rejected or untouched blocks to Done
    python3 paper_diff_agent.py pass-start | pass-diff | pass-apply | pass-refreeze | pass-finish PAGE.html   the freeze-and-merge pass

status lists each addition of the user's as its own item (to expand, polish or answer), then every unit the user edited, rejected
a change in, commented on or ticked, with the user's current text next to the
proposed text, plus every comment and the patches the page has not picked up yet.
patch appends to PAGE.agent.json. The page applies it on its next load only if the unit still holds --expect (default:
the user's current text), so an apply never overwrites a newer edit of the user's; otherwise it shows as a suggestion card.
reply appends one ops patch of replies to the user's comments (JSONL lines {"comment": CID, "text": "...", "resolve": false});
the page adds each reply under its comment on the next load, once.
since-pass / mark-pass / backfill-pass: PAGE.passes.json holds, per unit or block, the state the agent last left it in (right-hand
text, the user's ticks and rejections, comments with their replies) with a pass id and time. since-pass compares the page's current
state with it. mark-pass records the state the page will have once the pass's patches are loaded (patches not yet loaded
by a browser are simulated, so run it right after the patches are written). The file is written only by these commands.
propose appends an ops patch with one `propose` op: the page writes NEW into the unit's right-hand proposal (a table block h:ID
takes --cells JSON and is merged per cell). The user's text is never lost: after the user's later edit the proposal waits behind the restore arrow,
and text it replaces stays in the unit (priorText) and in the undo history. Applied once on load.
Pass (one protocol): pass-start freezes the page state (PAGE.pass.json); while a pass is open propose, done, addressed, add-comment, reply
and flag are staged in that file, not written to PAGE.agent.json. pass-diff = since-pass against the freeze, plus the units the user has
open now (page presence, or edited in the last 20 s). pass-apply lands the staged changes unit by unit: a unit or cell the user changed since the
freeze keeps the user's content (reported), a unit the user has open waits (run pass-apply again later), the rest lands, so apply twice changes nothing.
pass-refreeze (once) freezes again so the kept ones can be redone; pass-finish cuts the next version (V1, V2, ...) and keeps the user's
unaddressed changes in the next since-pass. mark-pass is pass-finish when a pass is open, else a plain baseline.
flag appends an ops patch that marks comments high priority (or clears it with --off); they show in the page's
"High priority (n)" tab until resolved.
export writes the proposed document with the user's edits, kept originals and rejections applied, in the source format
(a folder of .tex files when the page was built from a folder). Patches the user has not loaded yet are applied the same way.
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_paper_diff as B  # noqa: E402


class Page:
    def __init__(self, path):
        self.path = Path(path).expanduser().resolve()
        self.t0 = utcnow()
        h = self.html = self.path.read_text()
        data = lambda i: json.loads(re.search(r'<script type="application/json" id="%s">(.*?)</script>' % i, h, re.S)
                                    .group(1).replace("<\\/", "</"))
        self.units, self.hunks, self.docdata, self.pagedata = data("edit-data"), data("hunk-data"), data("doc-data"), data("page-data")
        self.U = {u["id"]: u for u in self.units}
        self.edits_file = self.path.with_name(self.path.stem + ".edits.json")
        self.agent_file = self.path.with_name(self.path.stem + ".agent.json")
        self.pass_file = self.path.with_name(self.path.stem + ".pass.json")
        self.doc = json.loads(self.edits_file.read_text()) if self.edits_file.exists() else {}
        for k in ("units", "comments", "done", "applied", "rejected", "reviewed"):
            self.doc.setdefault(k, {})
        self.agent = json.loads(self.agent_file.read_text()) if self.agent_file.exists() else {"patches": []}
        self.real_n = len(self.agent.setdefault("patches", []))
        self.pass_state = json.loads(self.pass_file.read_text()) if self.pass_file.exists() else None
        if self.pass_state:
            self.agent["patches"] = self.agent["patches"] + self.pass_state["staged"]
        self.pending = []
        for p in self.agent["patches"][:self.real_n]:  # patches the page has not loaded yet, applied as the page would
            if p.get("ops") and p.get("id") not in self.doc["applied"]:
                for o in p["ops"]:
                    if o.get("op") == "propose":
                        self.simulate_propose(o, p)
                    else:
                        self.simulate(o, p)
            uid = self.resolve(p.get("unit"))
            if p.get("id") in self.doc["applied"] or not uid or p.get("done_ids") or p.get("ops") or p.get("mode") in ("note", "suggest"):
                continue
            if self.current(uid) == p.get("expect") and p.get("text") is not None:
                self.pending.append(p)
                self.doc["units"][uid] = {"text": p["text"], "agentPatch": p["id"], "pendingInPage": True}

    def simulate_propose(self, o, p):
        """A propose op the page has not loaded: it lands unless the user edited that text after the patch was written."""
        if o.get("cells") is not None:
            uid = "t:" + str(o.get("unit")).removeprefix("h:")
            old = self.doc["units"].get(uid) or {}
            have, ag = dict(old.get("cells") or {}), dict(old.get("agentCells") or {})
            for c, v in o["cells"].items():
                if not (c in have and have[c] != v and ag.get(c) != have[c]):
                    have[c] = v
            new = {"kind": "table", "cells": have, "agentCells": {**ag, **o["cells"]}, **({"userAt": user_at(old)} if user_at(old) else {})}
        else:
            uid = self.resolve(o.get("unit"))
            if not uid or o.get("text") is None:
                return
            new = {"text": o["text"]}
        e = self.doc["units"].get(uid)
        if o.get("cells") is None and e and not e.get("agentPatch") and (e.get("updated") or "") > (p.get("created") or ""):
            return
        self.pending.append(p)
        self.doc["units"][uid] = {**new, "agentPatch": p["id"], "pendingInPage": True}

    def comment(self, cid):
        return next(((k, c) for k, v in self.doc["comments"].items() for c in v if c["id"] == cid), (None, None))

    def simulate(self, o, p):
        """The other ops of a patch the page has not loaded yet, as the page will apply them (for mark-pass)."""
        op, now = o.get("op"), p.get("created") or utcnow()
        if op == "add":
            uid = self.resolve(o.get("unit"))
            if uid and not self.comment(o["id"])[1]:
                self.doc["comments"].setdefault(uid, []).append({"id": o["id"], "text": o.get("text", ""), "created": now, "author": o.get("author")})
        elif op == "done":
            for u in o.get("units") or [o.get("unit")]:
                if self.resolve(u):
                    self.doc["done"].setdefault(self.resolve(u), {"at": now})
        elif op == "keep":
            uid = self.resolve(o.get("unit"))
            if uid and uid not in self.doc["units"]:
                self.doc["units"][uid] = {"text": self.U[uid]["old"], "discarded": True, "pendingInPage": True}
        else:
            k, c = self.comment(o.get("comment"))
            if not c:
                return
            if op == "reply" or (op == "addressed" and o.get("text")):
                c.setdefault("replies", []).append({"id": o.get("id") or p["id"] + "-ad-" + c["id"], "author": o.get("author") or "Claude", "text": o.get("text", "")})
            if op == "addressed" or (op == "reply" and o.get("addressed")):
                c["addressed"] = now
            if op == "resolve" or (op == "reply" and o.get("resolve")):
                c["resolved"] = now
            if op == "reopen":
                c.pop("resolved", None)
            if op == "set" and o.get("priority") is not None:
                c["priority"] = bool(o["priority"]) or None

    def cell_src(self, h):
        """The proposal's cell texts of table block h as {'r,c': text}, read from the page."""
        i = self.html.find(f'data-h="{h}"')
        j = self.html.find('data-h="', i + 10) if i >= 0 else -1
        seg = self.html[i:j if j > 0 else len(self.html)]
        return {f"{r},{c}": unescape(t) for r, c, t in re.findall(r'data-r="(\d+)" data-c="(\d+)" data-src="([^"]*)"', seg)}

    def resolve(self, k):
        if k in self.U:
            return k
        return next((i for i, e in self.doc["units"].items() if e.get("migratedFrom") == k and i in self.U), None)

    def baseline(self, u):
        t = u["new"]
        for h in sorted(u["hunks"], key=lambda h: -h["s"]):
            if h["id"] in self.doc["rejected"]:
                t = t[:h["s"]] + h["old"] + t[h["e"]:]
        return t

    def current(self, uid):
        e = self.doc["units"].get(uid)
        return e["text"] if e is not None else self.baseline(self.U[uid])


def utcnow():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def word_diff(a, b):
    """[-removed-]{+added+} word diff of two texts, for the terminal."""
    ta, tb = B.TOK.findall(a), B.TOK.findall(b)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        if op == "equal":
            out.append("".join(ta[i1:i2]))
            continue
        if i2 > i1:
            out.append("[-" + "".join(ta[i1:i2]) + "-]")
        if j2 > j1:
            out.append("{+" + "".join(tb[j1:j2]) + "+}")
    return "".join(out)


def user_changes(ref, cur):
    """Each stretch the user added (with what it replaces) and each stretch the user only deleted, against the text the user started
    from, with eight words of context on each side."""
    ta, tb = B.TOK.findall(ref), B.TOK.findall(cur)
    words = lambda toks, n: " ".join("".join(toks).split()[n:] if n < 0 else "".join(toks).split()[:n])
    adds, dels = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        added, removed = "".join(tb[j1:j2]).strip(), "".join(ta[i1:i2]).strip()
        if op == "equal" or not (added or removed):
            continue
        item = {"before": words(tb[:j1], -8), "after": words(tb[j2:], 8)}
        if added:
            adds.append({"added": added, "replaces": removed, **item})
        else:
            dels.append({"deleted": removed, **item})
    return adds, dels


def open_comments(d, k):
    return [("[HIGH PRIORITY] " if c.get("priority") else "") + c["text"] + "".join(f"\n    reply ({r.get('author', '')}): {r['text']}" for r in c.get("replies", []))
            for c in d["comments"].get(k, []) if c.get("text", "").strip() and not c.get("resolved")]


def status(pg, as_json):
    B.set_format(pg.pagedata.get("fmt", "md"))
    d, rows = pg.doc, []
    done = lambda k: bool(d["done"].get(k) or d["reviewed"].get(k))
    for u in pg.units:
        k = u["id"]
        rej = [h["id"] for h in u["hunks"] if h["id"] in d["rejected"]]
        e = d["units"].get(k)
        if not (e or rej or d["comments"].get(k) or done(k)):
            continue
        cur = pg.current(k)
        state = ("kept base text" if e and e.get("discarded") else "deleted" if e and cur == "" else
                 "edited" if e else "rejected changes" if rej else "unchanged")
        ref = e.get("agentText") if e and e.get("agentText") is not None else pg.baseline(u)
        adds, dels = user_changes(ref, cur) if state == "edited" else ([], [])
        rows.append({"unit": k, "kind": u["kind"], "where": u["where"], "file": u["file"], "line": u["line"], "state": state,
                     "rejected_hunks": len(rej), "done": done(k), "proposed": u["new"], "current": cur, "base": u["old"],
                     "agent_text": e.get("agentText") if e else None, "additions": adds, "deletions": dels,
                     "comments": open_comments(d, k)})
    blocks = []
    for h in pg.hunks:
        if h["kind"] in ("table", "figure"):
            k = "h:" + h["id"]
            cells = (d["units"].get("t:" + h["id"]) or {}).get("cells") or {}
            if h["id"] in d["rejected"] or d["comments"].get(k) or done(k) or cells:
                src = pg.cell_src(h["id"]) if cells else {}
                blocks.append({"key": k, "kind": h["kind"], "where": h["where"], "rejected": h["id"] in d["rejected"],
                               "done": done(k), "comments": open_comments(d, k),
                               "cells": [{"cell": c, "before": src.get(c), "after": v} for c, v in sorted(cells.items())]})
    known = set(pg.U) | {b["key"] for b in blocks} | {"h:" + h["id"] for h in pg.hunks}
    orphans = {k: open_comments(d, k) for k, v in d["comments"].items() if k not in known and open_comments(d, k)}
    pending = [{"id": p["id"], "unit": p.get("unit"), "mode": "ops" if p.get("ops") else p.get("mode", "apply"), "note": p.get("note", "")}
               for p in pg.agent.get("patches", []) if p.get("id") not in d["applied"]]
    additions = [{"item": f"{r['unit']}.{i + 1}", "unit": r["unit"], "file": r["file"], "line": r["line"], "where": r["where"], **a}
                 for r in rows for i, a in enumerate(r["additions"])]
    out = {"page": str(pg.path), "updated": d.get("updated"), "additions": additions, "units": rows, "blocks": blocks,
           "comments_not_on_page": orphans, "patches_open": pending}
    if as_json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    print(f"{pg.path.name}: saved {d.get('updated') or 'never'}; {len(rows)} units and {len(blocks)} blocks touched; "
          f"{len(additions)} additions of the user's to expand, polish or answer")
    for a in additions:
        print(f"\n+ [{a['item']}] {a['where']} ({a['file']}:{a['line']}): {a['added']}"
              + (f"\n    replaces: {a['replaces']}" if a["replaces"] else "")
              + f"\n    context:  ...{a['before']} [HERE] {a['after']}...")
    for r in rows:
        print(f"\n[{r['unit']}] {r['kind']}, {r['where']} ({r['file'] or 'doc'}:{r['line']}): {r['state']}"
              + (f", {r['rejected_hunks']} change(s) rejected" if r["rejected_hunks"] and r["state"] != "rejected changes" else "")
              + (", done" if r["done"] else ""))
        if r["current"] != r["proposed"]:
            print("  proposed: " + r["proposed"])
            if r["agent_text"] is not None:
                print("  agent:    " + r["agent_text"])
            print("  the user's:     " + (r["current"] or "(deleted)"))
            print("  diff:     " + word_diff(r["agent_text"] if r["agent_text"] is not None else r["proposed"], r["current"]))
        for x in r["deletions"]:
            print(f"  deleted:  {x['deleted']}  (after ...{x['before']})")
        for c in r["comments"]:
            print("  comment:  " + c)
    for b in blocks:
        print(f"\n[{b['key']}] {b['kind']}, {b['where']}" + (": rejected" if b["rejected"] else "") + (", done" if b["done"] else ""))
        for c in b["cells"]:
            print(f"  cell {c['cell']} (row,column from 0, row 0 is the header): {c['before']!r} -> {c['after']!r}")
        for c in b["comments"]:
            print("  comment:  " + c)
    for k, cs in orphans.items():
        for c in cs:
            print(f"\n[{k}] comment on an item no longer on the page: {c}")
    for p in pending:
        print(f"\npatch {p['id']} ({p['mode']}) on {p['unit']}: open (the page has not loaded it, or shows it to the user's as a suggestion)")


def patch(pg, a):
    uid = pg.resolve(a.unit)
    if not uid:
        raise SystemExit(f"unit {a.unit} is not on {pg.path.name}; run status to see the unit ids")
    text = Path(a.text_file).read_text() if a.text_file else a.text
    if text is None and a.mode != "note":
        raise SystemExit("--text or --text-file is required (except with --mode note)")
    cur = pg.current(uid)
    patches = pg.agent.setdefault("patches", [])
    pid = "p" + datetime.now().strftime("%Y%m%d-%H%M%S") + f"-{len(patches) + 1}"
    p = {"id": pid, "unit": uid, "expect": cur if a.expect is None else a.expect,
         "text": cur if text is None else text, "note": a.note or "", "mode": a.mode,
         "created": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")}
    if a.done:
        p["done"] = True
    patches.append(p)
    save_agent(pg)
    print(f"{pid} -> {pg.agent_file} ({a.mode} on {uid}); the open page shows it within about 3 seconds")


def save_agent(pg):
    if pg.pass_state:
        pg.pass_state["staged"] = pg.agent["patches"][pg.real_n:]
        write_json(pg.pass_file, pg.pass_state)
        print(f"(pass open: staged in {pg.pass_file.name}; run pass-apply to land it)")
        return
    write_json(pg.agent_file, {**pg.agent, "patches": pg.agent["patches"][:pg.real_n] + pg.agent["patches"][pg.real_n:]})


def write_json(path, data):
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    os.replace(tmp, path)


def reply(pg, a):
    rows = ([json.loads(l) for l in Path(a.file).read_text().splitlines() if l.strip()] if a.file
            else [{"comment": a.comment, "text": a.text, "resolve": a.resolve}])
    ids = {c["id"] for v in pg.doc["comments"].values() for c in v}
    bad = [r.get("comment") for r in rows if r.get("comment") not in ids or not (r.get("text") or "").strip()]
    if bad:
        raise SystemExit(f"no such comment or empty text: {bad}; comment ids are in {pg.edits_file.name} under comments")
    patches = pg.agent.setdefault("patches", [])
    pid = "p" + datetime.now().strftime("%Y%m%d-%H%M%S") + f"-{len(patches) + 1}"
    patches.append({"id": pid, "ops": [{"op": "reply", "comment": r["comment"], "id": f"{pid}-{i}", "text": r["text"],
                                        "author": r.get("author") or a.author, "resolve": bool(r.get("resolve"))}
                                       for i, r in enumerate(rows)]})
    save_agent(pg)
    print(f"{pid} -> {pg.agent_file} ({len(rows)} replies); the open page shows them within about 3 seconds")


def propose(pg, a):
    patches = pg.agent.setdefault("patches", [])
    pid = "p" + datetime.now().strftime("%Y%m%d-%H%M%S") + f"-{len(patches) + 1}"
    if a.cells:
        blocks = {"h:" + h["id"] for h in pg.hunks if h["kind"] == "table"}
        if a.unit not in blocks:
            raise SystemExit(f"--cells needs a table block id (h:...): {a.unit}")
        cells = json.loads(a.cells)
        op = {"op": "propose", "unit": a.unit, "cells": cells}
    else:
        text = Path(a.text_file).read_text() if a.text_file else a.text
        if text is None or a.unit not in pg.U:
            raise SystemExit(f"need --text or --text-file and a unit id of this page: {a.unit}")
        op = {"op": "propose", "unit": a.unit, "text": text}
    if a.note:
        op["note"] = a.note
    if a.comment:
        if not pg.comment(a.comment)[1]:
            raise SystemExit(f"no such comment: {a.comment}")
        op["comment"] = a.comment
    patches.append({"id": pid, "created": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"), "ops": [op]})
    save_agent(pg)
    print(f"{pid} -> {pg.agent_file} (propose on {a.unit}); the open page shows it within about 3 seconds")


def flag(pg, a):
    ids = {c["id"] for v in pg.doc["comments"].values() for c in v}
    bad = [c for c in a.comment if c not in ids]
    if bad:
        raise SystemExit(f"no such comment: {bad}; comment ids are in {pg.edits_file.name} under comments")
    patches = pg.agent.setdefault("patches", [])
    pid = "p" + datetime.now().strftime("%Y%m%d-%H%M%S") + f"-{len(patches) + 1}"
    patches.append({"id": pid, "ops": [{"op": "set", "comment": c, "priority": not a.off} for c in a.comment]})
    save_agent(pg)
    print(f"{pid} -> {pg.agent_file} ({len(a.comment)} comments); the open page shows it within about 3 seconds")


# ---------------------------------------------------------------- passes: what the user changed since the agent last left a unit
def passes_file(pg):
    return pg.path.with_name(pg.path.stem + ".passes.json")


def load_passes(pg):
    f = passes_file(pg)
    return json.loads(f.read_text()) if f.exists() else {"v": 1, "passes": [], "units": {}}


OLD_BY, OLD_AT = "h" + "er", "h" + "erAt"  # keys written by earlier builds; still read


def user_at(o):
    return o.get("userAt") or o.get(OLD_AT) or ""


def save_passes(pg, data):
    f = passes_file(pg)
    tmp = f.with_name(f".{f.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    os.replace(tmp, f)


def is_user(pg, author, by=None):
    user = pg.pagedata.get("user") or ""
    return by in ("user", OLD_BY) or author in (None, "", "Comment", "Your comment", user)


def keys_of(pg):
    ks = list(pg.U) + ["h:" + h["id"] for h in pg.hunks if h["kind"] in ("table", "figure")]
    return ks + [k for k in pg.doc["comments"] if k not in ks]


def hunk_ids(pg, k):
    if k in pg.U:
        return [h["id"] for h in pg.U[k]["hunks"]]
    return [k[2:]] if k.startswith("h:") else []


def state_of(pg, k):
    """The part of the page one unit or block holds that a pass cares about."""
    d = pg.doc
    e = d["units"].get(k) if k in pg.U else None
    st = {"cells": dict((d["units"].get("t:" + k[2:]) or {}).get("cells") or {}) if k.startswith("h:") else {},
          "text": pg.current(k) if k in pg.U else None, "discarded": bool(e and e.get("discarded")),
          "reviewed": bool(d["reviewed"].get(k)), "done": bool(d["done"].get(k)),
          "rejected": sorted(h for h in hunk_ids(pg, k) if h in d["rejected"]), "comments": {}}
    for c in d["comments"].get(k, []):
        st["comments"][c["id"]] = {"text": c.get("text", ""), "author": c.get("author"), "by": c.get("by"), "resolved": bool(c.get("resolved")),
                                   "addressed": bool(c.get("addressed")), "priority": bool(c.get("priority")),
                                   "replies": {r["id"]: {"text": r.get("text", ""), "author": r.get("author"), "by": r.get("by")} for r in c.get("replies", [])}}
    return st


def agent_vals(pg):
    """What the agent wrote through propose ops and legacy text patches: {unit: [(created, text)]}, {block: {cell: [(created, text)]}}."""
    text, cells = {}, {}
    for p in pg.agent["patches"][:pg.real_n]:
        made = p.get("created") or ""
        for o in p.get("ops") or []:
            if o.get("op") != "propose":
                continue
            if o.get("cells"):
                for c, v in o["cells"].items():
                    cells.setdefault(str(o["unit"]).removeprefix("h:"), {}).setdefault(c, []).append((made, v))
            elif o.get("text") is not None and pg.resolve(o.get("unit")):
                text.setdefault(pg.resolve(o["unit"]), []).append((made, o["text"]))
        if p.get("text") is not None and pg.resolve(p.get("unit")) and not p.get("ops") and p.get("mode") != "note":
            text.setdefault(pg.resolve(p["unit"]), []).append((made, p["text"]))
    return text, cells


def since(pg, base_units):
    """Per key, what differs between the baseline and the page now; keys with nothing new are left out. Text or a cell the agent
    wrote and the user has not changed since is never reported as the user's, whatever the order of propose and baseline."""
    out = []
    ag_text, ag_cells = agent_vals(pg)
    for k in keys_of(pg):
        cur, base = state_of(pg, k), base_units.get(k) or {"text": None, "discarded": False, "reviewed": False, "done": False, "rejected": [], "comments": {}}
        r = {}
        agt = ag_text.get(k, [])
        if (cur["text"] is not None and cur["text"] != base.get("text") and not any(v == cur["text"] for _, v in agt)
                and not (base.get("text") is None and cur["text"] == pg.baseline(pg.U[k]) and not cur["discarded"])):
            b = base["text"] if base.get("text") is not None else pg.baseline(pg.U[k])
            newer = [v for made, v in agt if made > (base.get("at") or "")]
            if newer:
                b = newer[-1]
            if cur["text"] == "":
                r["deleted"] = True
            elif cur["discarded"] and not base.get("discarded"):
                r["kept_original"] = True
            else:
                adds, dels = user_changes(b, cur["text"])
                r["text_diff"] = word_diff(b, cur["text"])
                r["additions"], r["deletions"] = adds, dels
        bc = base.get("cells") or {}
        if cur["cells"] != bc:
            src = pg.cell_src(k[2:])
            agc = ag_cells.get(k[2:], {})
            ref = lambda c: ([v for made, v in agc.get(c, []) if made > (base.get("at") or "")] or [bc.get(c, src.get(c))])[-1]
            r["cell_changes"] = [{"cell": c, "before": ref(c), "after": cur["cells"].get(c, src.get(c))}
                                 for c in sorted(set(cur["cells"]) | set(bc))
                                 if cur["cells"].get(c, src.get(c)) != ref(c) and cur["cells"].get(c, src.get(c)) not in [v for _, v in agc.get(c, [])]]
            if not r["cell_changes"]:
                del r["cell_changes"]
        if base.get("discarded") and not cur["discarded"]:
            r["restored"] = True
        if cur["reviewed"] and not base.get("reviewed"):
            r["ticked"] = True
        if base.get("reviewed") and not cur["reviewed"]:
            r["unticked"] = True
        if base.get("done") and not cur["done"]:
            r["reopened_from_done"] = True
        newrej = [h for h in cur["rejected"] if h not in base.get("rejected", [])]
        if newrej:
            hk = {x["id"]: x for x in pg.hunks}
            r["rejected_changes"] = [{"hunk": h, "old": hk[h]["old"], "new": hk[h]["new"]} for h in newrej]
        if [h for h in base.get("rejected", []) if h not in cur["rejected"]]:
            r["restored_changes"] = [h for h in base["rejected"] if h not in cur["rejected"]]
        cms = []
        for cid, c in cur["comments"].items():
            b = base["comments"].get(cid)
            mine = is_user(pg, c["author"], c["by"])
            if b is None:
                if mine:
                    cms.append({"comment": cid, "new": True, "text": c["text"]})
            else:
                if mine and c["text"] != b["text"]:
                    cms.append({"comment": cid, "edited": True, "before": b["text"], "text": c["text"]})
                new_rep = [{"reply": rid, "text": x["text"]} for rid, x in c["replies"].items() if rid not in b["replies"] and is_user(pg, x["author"], x["by"])]
                if new_rep:
                    cms.append({"comment": cid, "text": c["text"], "user_replies": new_rep})
                for f in ("resolved", "priority"):
                    if c[f] != b[f]:
                        cms.append({"comment": cid, f: c[f]})
        for cid in base["comments"]:
            if cid not in cur["comments"] and is_user(pg, base["comments"][cid]["author"], base["comments"][cid]["by"]):
                cms.append({"comment": cid, "deleted": True, "text": base["comments"][cid]["text"]})
        if cms:
            r["comments"] = cms
        if r:
            u = pg.U.get(k) or {}
            out.append({"unit": k, "where": u.get("where") or next((h["where"] for h in pg.hunks if "h:" + h["id"] == k), ""),
                        "since_pass": (base_units.get(k) or {}).get("pass"), "since": (base_units.get(k) or {}).get("at"), **r})
    return out


def since_pass(pg, as_json):
    data = load_passes(pg)
    rows = since(pg, pg.pass_state["frozen"] if pg.pass_state else data["units"])
    last = data["passes"][-1] if data["passes"] else None
    if pg.pass_state:
        last = {"id": "freeze", "at": pg.pass_state["ts"]}
    if as_json:
        print(json.dumps({"last_pass": last, "units": rows, **({"open_now": sorted(presence(pg))} if pg.pass_state else {})}, ensure_ascii=False, indent=1))
        return
    print(f"{pg.path.name}: since pass {last['id'] + ' at ' + last['at'] if last else '(none: everything the user changed counts)'}; {len(rows)} units changed")
    for r in rows:
        print(f"\n[{r['unit']}] {r['where']}")
        for f, label in (("deleted", "deleted the paragraph"), ("kept_original", "rejected the change (kept the base text)"), ("restored", "restored the proposed text"),
                         ("ticked", "ticked"), ("unticked", "unticked"), ("reopened_from_done", "reopened from Done")):
            if r.get(f):
                print("  " + label)
        if r.get("text_diff"):
            print("  the user's text vs the agent's last: " + r["text_diff"])
            for a in r["additions"]:
                print(f"    + {a['added']}" + (f"  (replaces: {a['replaces']})" if a["replaces"] else ""))
            for x in r["deletions"]:
                print(f"    - {x['deleted']}")
        for c in r.get("cell_changes", []):
            print(f"  cell {c['cell']}: {c['before']!r} -> {c['after']!r}")
        for h in r.get("rejected_changes", []):
            print(f"  rejected change {h['hunk']}: {h['old']!r} -> {h['new']!r}")
        for h in r.get("restored_changes", []):
            print(f"  restored change {h}")
        for c in r.get("comments", []):
            kind = [x for x in ("new", "edited", "deleted", "resolved", "priority") if x in c]
            print(f"  comment {c['comment']}" + (f" ({kind[0]}{'=' + str(c[kind[0]]) if kind[0] in ('resolved', 'priority') else ''})" if kind else "")
                  + (": " + c["text"] if c.get("text") else ""))
            for x in c.get("user_replies", []):
                print(f"    the user's reply {x['reply']}: {x['text']}")


def age(iso):
    return (datetime.now(timezone.utc) - datetime.fromisoformat(iso.replace("Z", "+00:00"))).total_seconds()


def presence(pg):
    """Keys of what the user has open now: the page's presence file (fresh within 15 s) and anything the user changed in the last 20 s."""
    ks = set()
    f = pg.path.with_name(pg.path.stem + ".presence.json")
    if f.exists():
        d = json.loads(f.read_text())
        if age(d["at"]) < 15:
            ks |= set(d["keys"])
    for k, e in pg.doc["units"].items():
        if e.get("updated") and not e.get("agentPatch") and age(e["updated"]) < 20:
            ks.add("h:" + k[2:] if k.startswith("t:") else k)
    for k, lst in pg.doc["comments"].items():
        if any(user_at(c) and age(user_at(c)) < 20 for c in lst):
            ks.add(k)
    return ks


def user_changed(pg, frozen):
    """Per key what the user changed since the freeze: {key: {'text': bool, 'cells': {cell}, 'comments': {id}}} (agent-written values excluded)."""
    out = {}
    for r in since(pg, frozen):
        out[r["unit"]] = {"text": bool(r.get("text_diff") or r.get("deleted") or r.get("kept_original")),
                          "cells": {c["cell"] for c in r.get("cell_changes", [])}, "comments": {c["comment"] for c in r.get("comments", [])}}
    return out


def pass_start(pg, a):
    if pg.pass_state:
        raise SystemExit("a pass is already open: run pass-apply and pass-finish (or pass-refreeze)")
    t = utcnow()
    write_json(pg.pass_file, {"author": a.author, "ts": t, "round": 1, "frozen": {k: {**state_of(pg, k), "at": t} for k in keys_of(pg)},
                              "staged": [], "landed": [], "kept": [], "applied": False})
    data = load_passes(pg)
    if not any(x["id"] == "V0" for x in data["passes"]):
        data["passes"].insert(0, {"id": "V0", "at": t, "units": len(keys_of(pg)), "note": "original, frozen at the first pass-start"})
        save_passes(pg, data)
    print(f"pass open since {t}: state frozen in {pg.pass_file.name}; changes you stage wait for pass-apply")


def need_pass(pg):
    if not pg.pass_state:
        raise SystemExit("no open pass; run pass-start")
    return pg.pass_state


def pass_diff(pg, a):
    need_pass(pg)
    since_pass(pg, a.json)
    if not a.json:
        print("\nopen now (the user has these open or just changed them): " + (", ".join(sorted(presence(pg))) or "none"))


def judge(pg, o, changed, pres):
    """('land', op) | ('defer', op) | ('keep', op, why) for one staged op, against what the user changed since the freeze."""
    op = o.get("op")
    if op == "propose" and o.get("cells"):
        k = str(o["unit"]) if str(o["unit"]).startswith("h:") else "h:" + str(o["unit"])
        if k in pres:
            return ("defer", o)
        mine = changed.get(k, {}).get("cells", set())
        keep = {c: v for c, v in o["cells"].items() if c in mine}
        rest = {c: v for c, v in o["cells"].items() if c not in mine}
        if not rest:
            return ("keep", o, "user cells: " + ", ".join(sorted(keep)))
        return ("land", {**o, "cells": rest}, ("keep", {**o, "cells": keep}, "user cells: " + ", ".join(sorted(keep))) if keep else None)
    if op == "propose":
        k = pg.resolve(o.get("unit")) or o.get("unit")
        return ("defer", o) if k in pres else ("keep", o, "changed since the freeze") if changed.get(k, {}).get("text") else ("land", o)
    if op == "done":
        us = o.get("units") or [o.get("unit")]
        wait = [u for u in us if (pg.resolve(u) or u) in pres]
        if wait:
            return ("defer", {**o, "units": wait}, ("land", {**o, "units": [u for u in us if u not in wait]}) if len(wait) < len(us) else None)
        return ("land", o)
    if op == "add":
        k = pg.resolve(o.get("unit")) or o.get("unit")
        return ("defer", o) if k in pres else ("land", o)
    if o.get("comment"):
        k = pg.comment(o["comment"])[0]
        if k in pres:
            return ("defer", o)
        if o["comment"] in changed.get(k, {}).get("comments", set()):
            return ("keep", o, "changed since the freeze")
    return ("land", o)


def pass_apply(pg, a):
    ps = need_pass(pg)
    changed, pres = user_changed(pg, ps["frozen"]), presence(pg)
    landed, staged, report = [], [], {"landed": [], "kept_hers": [], "deferred": []}
    for p in ps["staged"]:
        keep_ops = []
        for o in p.get("ops", []):
            v = judge(pg, o, changed, pres)
            if v[0] == "land":
                landed.append(v[1])
                if len(v) > 2 and v[2]:
                    ps["kept"].append({"patch": p["id"], "op": v[2][1], "why": v[2][2]}); report["kept_hers"].append(v[2][2])
            elif v[0] == "defer":
                keep_ops.append(v[1])
                if len(v) > 2 and v[2]:
                    landed.append(v[2][1])
                report["deferred"].append(str(o.get("unit") or o.get("units") or o.get("comment")))
            else:
                ps["kept"].append({"patch": p["id"], "op": o, "why": v[2]}); report["kept_hers"].append(v[2])
        if keep_ops:
            staged.append({**p, "ops": keep_ops})
    if landed:
        n = len(ps["landed"]) + 1
        pg.agent["patches"] = pg.agent["patches"][:pg.real_n] + [{"id": f"{ps['ts'].replace(':', '').replace('.', '')}-L{n}", "created": pg.t0, "ops": landed}]
        write_json(pg.agent_file, {**pg.agent, "patches": pg.agent["patches"]})
        ps["landed"].append(pg.agent["patches"][-1]["id"])
    ps["staged"], ps["applied"] = staged, True
    write_json(pg.pass_file, ps)
    report["landed"] = len(landed)
    print(json.dumps(report, ensure_ascii=False))


def pass_refreeze(pg, a):
    ps = need_pass(pg)
    if ps["round"] >= 2:
        raise SystemExit("already frozen twice in this pass; run pass-finish")
    t = utcnow()
    ps.update(round=2, ts=t, frozen={k: {**state_of(pg, k), "at": t} for k in keys_of(pg)}, kept=[])
    write_json(pg.pass_file, ps)
    print(f"frozen again at {t}: redo the changes that were kept as the user's (they are no longer staged), then pass-apply")


def pass_finish(pg, a):
    ps = need_pass(pg)
    if not ps["applied"]:
        raise SystemExit("run pass-apply first")
    if ps["staged"] and not a.force:
        raise SystemExit(f"{len(ps['staged'])} staged patch(es) still wait for a unit the user has open: pass-apply again after the user leaves, or --force to drop them")
    changed = user_changed(pg, ps["frozen"])
    data = load_passes(pg)
    t, vid = utcnow(), "V" + str(1 + sum(1 for x in data["passes"] if str(x["id"]).startswith("V") and x["id"] != "V0"))
    for k in keys_of(pg):
        st = ps["frozen"][k] if k in changed and k in ps["frozen"] else state_of(pg, k)
        data["units"][k] = {**st, "pass": vid, "at": t}
    data["passes"].append({"id": vid, "at": t, "units": len(keys_of(pg)), "note": a.note or "", "user_unaddressed": sorted(changed)})
    save_passes(pg, data)
    pg.pass_file.unlink()
    print(f"{vid} cut: baseline written to {passes_file(pg).name}; {len(changed)} unit(s) of the user's stay listed for the next pass")


def mark_pass(pg, a):
    if pg.pass_state:
        a.force = False
        return pass_finish(pg, a)
    data = load_passes(pg)
    t = utcnow()
    pid = "pass-" + datetime.now().strftime("%Y%m%d-%H%M%S")
    keys = a.unit or keys_of(pg)
    for k in keys:
        data["units"][k] = {"pass": pid, "at": t, **state_of(pg, k)}
    data["passes"].append({"id": pid, "at": t, "units": len(keys), "note": a.note or ""})
    save_passes(pg, data)
    print(f"{pid}: baseline of {len(keys)} units written to {passes_file(pg).name}")


def backfill_pass(pg, a):
    """A baseline for a page that has an edits history but no passes file: per unit, its state when the agent last touched it
    (the last applied patch that names it); a unit the agent never touched gets the state of the first snapshot (the build)."""
    hist = pg.edits_file.with_name(pg.edits_file.stem + ".history.jsonl")
    lines = [json.loads(l) for l in hist.read_text().splitlines() if l.strip()]
    import serve_editable as S  # noqa: E402  (same kit: items() and put_item())
    first = next(l for l in lines if "data" in l)
    touch = {}
    for p in pg.agent.get("patches", []):
        rec = pg.doc["applied"].get(p["id"])
        if not rec or rec.get("how") not in ("ops", "applied", "already", "note", "done marks") or rec.get("by") in ("user", OLD_BY):
            continue
        ks = {pg.resolve(p.get("unit"))} | {pg.resolve(u) for u in p.get("done_ids", [])}
        for o in p.get("ops", []):
            ks |= {pg.resolve(o.get("unit"))} | {pg.resolve(u) for u in o.get("units", [])}
            if o.get("comment"):
                ks.add(pg.comment(o["comment"])[0])
        for k in ks - {None}:
            touch[k] = max(touch.get(k, ""), rec["at"])
    cache = {}

    def items_at(t):
        if t in cache:
            return cache[t]
        snaps = [l for l in lines if "data" in l and l["saved"] <= t]
        base = snaps[-1] if snaps else first
        doc = json.loads(json.dumps(base["data"]))
        for l in lines:
            if "changes" in l and base["saved"] < l["saved"] <= t:
                for key, v in l["changes"].items():
                    S.put_item(doc, key, v)
        cache[t] = doc
        return doc
    saved = pg.doc
    data = {"v": 1, "passes": [{"id": "backfill", "at": utcnow(), "units": 0, "note": "from the edits history: each unit as of the agent's last patch on it"}], "units": {}}
    for k in keys_of(pg):
        t = touch.get(k) or first["saved"]
        pg.doc = {f: dict(items_at(t).get(f) or {}) for f in ("units", "done", "reviewed", "rejected", "applied")}
        pg.doc["comments"] = {kk: list(v) for kk, v in (items_at(t).get("comments") or {}).items()}
        for kk in ("units", "comments", "done", "applied", "rejected", "reviewed"):
            pg.doc.setdefault(kk, {})
        data["units"][k] = {"pass": "backfill", "at": t, **state_of(pg, k)}
    pg.doc = saved
    data["passes"][0]["units"] = len(data["units"])
    save_passes(pg, data)
    print(f"backfill: {len(data['units'])} units; {len(touch)} touched by the agent, the rest at {first['saved']} -> {passes_file(pg).name}")


def op_patch(pg, ops, label):
    patches = pg.agent.setdefault("patches", [])
    pid = "p" + datetime.now().strftime("%Y%m%d-%H%M%S") + f"-{len(patches) + 1}"
    patches.append({"id": pid, "created": utcnow(), "ops": [{**o, "id": f"{pid}-{i}"} if o["op"] in ("add", "reply", "addressed") else o for i, o in enumerate(ops)]})
    save_agent(pg)
    print(f"{pid} -> {pg.agent_file} ({label}); the open page shows it within about 3 seconds")


def add_comment(pg, a):
    uid = pg.resolve(a.unit)
    if not uid and a.unit not in {"h:" + h["id"] for h in pg.hunks}:
        raise SystemExit(f"unit {a.unit} is not on {pg.path.name}")
    op_patch(pg, [{"op": "add", "unit": uid or a.unit, "text": a.text, "author": a.author or pg.pagedata.get("user") or "Comment"}], "comment")


def addressed(pg, a):
    if not pg.comment(a.comment)[1]:
        raise SystemExit(f"no such comment: {a.comment}")
    op = {"op": "addressed", "comment": a.comment, "author": a.author}
    if a.text:
        op["text"] = a.text
    op_patch(pg, [op], "addressed")


def why_not_done(pg, k):
    """The reason a block should not go to Done yet, or "" when it is ticked, rejected, or untouched with no open comment."""
    d = pg.doc
    edit = d["units"].get(k if k in pg.U else "t:" + k.removeprefix("h:"))
    hunks = [h["id"] for h in pg.U[k]["hunks"]] if k in pg.U else [k[2:]]
    if d["reviewed"].get(k) or (edit and edit.get("discarded")) or any(h in d["rejected"] for h in hunks):
        return ""
    open_cm = [c["id"] for c in d["comments"].get(k, []) if not c.get("resolved")]
    if edit and not edit.get("agentPatch"):
        return "edited by the user's and not ticked"
    return f"{len(open_cm)} open comment(s)" if open_cm else ""


def done(pg, a):
    ks = {u: pg.resolve(u) or u for u in a.unit}
    bad = [u for u, k in ks.items() if k not in pg.U and k not in {"h:" + h["id"] for h in pg.hunks}]
    if bad:
        raise SystemExit(f"not on the page: {bad}")
    refused = {u: why_not_done(pg, k) for u, k in ks.items() if not a.force and why_not_done(pg, k)}
    if refused:
        raise SystemExit("not moved to Done (not ticked or rejected): " + "; ".join(f"{u}: {w}" for u, w in refused.items()) + ". --force overrides.")
    base = datetime.now(timezone.utc)
    ats = {u: (base + timedelta(milliseconds=i)).isoformat(timespec="milliseconds").replace("+00:00", "Z") for i, u in enumerate(a.unit)}
    op_patch(pg, [{"op": "done", "units": a.unit, "ats": ats}], f"{len(a.unit)} to Done")


def export(pg, out):
    dd = pg.docdata
    by_file = {}
    text = lambda ref: ref["text"] if "text" in ref else pg.current(ref["unit"])
    for e in dd["entries"]:
        s = ""
        if e["t"] == "same":
            s = e["raw"]
        elif e["t"] == "units":
            body = text(e["body"])
            if body.strip():
                s = B.to_src(e["fmt"], e["kind"], body, e["pre"], e["suf"], [text(f) for f in e["fns"]]) + e["sep"]
        else:
            s = e["old"] if e["h"] and e["h"] in pg.doc["rejected"] else e["new"]
            span = B.caption_span(s) if s and e["cap"] else None
            if span:
                s = s[:span[0]] + B.to_src(e["fmt"], "caption", pg.current(e["cap"]), "", "") + s[span[1]:]
        by_file[e["file"]] = by_file.get(e["file"], "") + s
    out = Path(out).expanduser()
    if out.resolve() in {Path(dd["old"]).resolve(), Path(dd["new"]).resolve()}:
        raise SystemExit(f"--out {out} is one of the source files; write the export somewhere else")
    if dd.get("dir"):
        for f, s in by_file.items():
            (out / f).parent.mkdir(parents=True, exist_ok=True)
            (out / f).write_text(s)
        print(f"wrote {len(by_file)} files under {out}")
    else:
        out.write_text("".join(by_file.values()))
        print(f"wrote {out}")
    cells = [(k, e) for k, e in pg.doc["units"].items() if k.startswith("t:") and e.get("cells")]
    if cells:
        lines = ["# Table cell edits (not written into the source: a LaTeX or Markdown table is changed by hand from this list)", ""]
        for k, e in cells:
            where = next((h["where"] for h in pg.hunks if h["id"] == k[2:]), k)
            src = pg.cell_src(k[2:])
            lines += [f"## {where} (block {k[2:]})", ""] + [f"- row {c.split(',')[0]}, column {c.split(',')[1]} (counted from 0): proposal {src.get(c, '?')!r} -> {v!r}" for c, v in sorted(e["cells"].items())] + [""]
        listing = (out / "table-cell-edits.md") if dd.get("dir") else out.with_name(out.name + ".table-cell-edits.md")
        listing.write_text("\n".join(lines))
        print(f"table cell edits are not applied to the source; per-cell list in {listing}")
    if pg.pending:
        print(f"note: {len(pg.pending)} patch(es) not yet loaded by the page were applied where the user's text still matched")


def review(a):
    """Build the page from two versions (.md, .txt, .tex, a folder of .tex, or .docx through pandoc) and serve it."""
    import shutil
    import socket
    here = Path(__file__).resolve().parent
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    srcs = []
    for label, p in (("old", a.old), ("new", a.new)):
        p = Path(p).resolve()
        if not p.exists():
            raise SystemExit(f"{p} does not exist")
        if p.suffix.lower() == ".docx":
            if not shutil.which("pandoc"):
                raise SystemExit(f"{p.name} is a .docx file: install pandoc (https://pandoc.org) or convert it yourself with `pandoc {p.name} -t gfm -o {p.stem}.md`")
            md = out / f"{label}-{p.stem}.md"
            subprocess.run(["pandoc", str(p), "-t", "gfm", "--wrap=none", "-o", str(md)], check=True)
            md.write_text(re.sub(r"^\|\s*\|\n\|:?-+:?\|\n\|\s*([^|\n]+?)\s*\|\n", r"\1\n", md.read_text(), flags=re.M))  # pandoc turns an image it cannot fetch into a one-cell table
            p = md
        srcs.append(p)
    page = out / "review.html"
    if (out / "review.edits.json").exists() and page.exists():
        print(f"{page.name} already has review state in {out}: serving it as it is (use a new --out for a fresh page)")
    else:
        subprocess.run([sys.executable, str(here / "build_paper_diff.py"), "--old", str(srcs[0]), "--new", str(srcs[1]), "--out", str(page),
                        "--user", a.user, "--old-label", Path(a.old).name, "--new-label", Path(a.new).name], check=True)
    port = a.port
    while port is None or socket.socket().connect_ex(("127.0.0.1", port)) == 0:
        port = 48600 if port is None else port + 1
    print(f"open http://127.0.0.1:{port}/review.html   (Ctrl-C stops the server; edits are saved in {out})", flush=True)
    os.execv(sys.executable, [sys.executable, str(here / "serve_editable.py"), "--root", str(out), "--port", str(port)])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    rv = sub.add_parser("review", help="build the page from two versions and serve it")
    rv.add_argument("old")
    rv.add_argument("new")
    rv.add_argument("--port", type=int, help="default: the first free port from 48600")
    rv.add_argument("--out", default="paperdiff-review", help="folder for the page and the review state (default: ./paperdiff-review)")
    rv.add_argument("--user", default="You", help="your name on your comments and replies")
    s = sub.add_parser("status")
    s.add_argument("page")
    s.add_argument("--json", action="store_true")
    p = sub.add_parser("patch")
    p.add_argument("page")
    p.add_argument("--unit", required=True)
    p.add_argument("--text")
    p.add_argument("--text-file")
    p.add_argument("--expect", help="the text the unit must still hold for an apply (default: the user's current text)")
    p.add_argument("--note")
    p.add_argument("--mode", choices=("apply", "suggest", "note"), default="apply")
    p.add_argument("--done", action="store_true", help="also tick the unit when the patch applies")
    r = sub.add_parser("reply")
    r.add_argument("page")
    r.add_argument("--file", help='JSONL, one {"comment": CID, "text": "...", "resolve": false} per line')
    r.add_argument("--comment")
    r.add_argument("--text")
    r.add_argument("--resolve", action="store_true", help="also move the comment to Closed")
    r.add_argument("--author", default="Claude")
    q = sub.add_parser("propose")
    q.add_argument("page")
    q.add_argument("--unit", required=True)
    q.add_argument("--text")
    q.add_argument("--text-file")
    q.add_argument("--cells", help='a table block (--unit h:ID): JSON {"row,col": "new cell text"}')
    q.add_argument("--comment", help="the comment this answers: the one-line --note goes in a reply there, with the user's wording before")
    q.add_argument("--note", help="one line: what was done (with no --comment it becomes the single short note card)")
    f = sub.add_parser("flag")
    f.add_argument("page")
    f.add_argument("--comment", action="append", required=True)
    f.add_argument("--off", action="store_true", help="clear the flag")
    sp = sub.add_parser("since-pass")
    sp.add_argument("page")
    sp.add_argument("--json", action="store_true")
    mp = sub.add_parser("mark-pass")
    mp.add_argument("page")
    mp.add_argument("--unit", action="append")
    mp.add_argument("--note")
    bp = sub.add_parser("backfill-pass")
    bp.add_argument("page")
    ac = sub.add_parser("add-comment")
    ac.add_argument("page")
    ac.add_argument("--unit", required=True)
    ac.add_argument("--text", required=True)
    ac.add_argument("--author", help="default: the page's user name, else 'Comment'")
    ad = sub.add_parser("addressed")
    ad.add_argument("page")
    ad.add_argument("--comment", required=True)
    ad.add_argument("--text", help="one line: what was done")
    ad.add_argument("--author", default="Claude")
    for name in ("pass-start", "pass-diff", "pass-apply", "pass-refreeze", "pass-finish"):
        q2 = sub.add_parser(name)
        q2.add_argument("page")
        if name == "pass-start":
            q2.add_argument("--author", default="Claude")
        if name == "pass-diff":
            q2.add_argument("--json", action="store_true")
        if name == "pass-finish":
            q2.add_argument("--note")
            q2.add_argument("--force", action="store_true")
    dn = sub.add_parser("done")
    dn.add_argument("page")
    dn.add_argument("--unit", action="append", required=True)
    dn.add_argument("--force", action="store_true", help="also move blocks that are edited or have open comments")
    x = sub.add_parser("export")
    x.add_argument("page")
    x.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "review":
        return review(a)
    pg = Page(a.page)
    if a.cmd == "status":
        status(pg, a.json)
    elif a.cmd == "patch":
        patch(pg, a)
    elif a.cmd == "propose":
        propose(pg, a)
    elif a.cmd == "flag":
        flag(pg, a)
    elif a.cmd == "reply":
        reply(pg, a)
    elif a.cmd == "since-pass":
        since_pass(pg, a.json)
    elif a.cmd == "mark-pass":
        mark_pass(pg, a)
    elif a.cmd == "backfill-pass":
        backfill_pass(pg, a)
    elif a.cmd == "add-comment":
        add_comment(pg, a)
    elif a.cmd == "addressed":
        addressed(pg, a)
    elif a.cmd == "done":
        done(pg, a)
    elif a.cmd in ("pass-start", "pass-diff", "pass-apply", "pass-refreeze", "pass-finish"):
        globals()[a.cmd.replace("-", "_")](pg, a)
    else:
        export(pg, a.out)


if __name__ == "__main__":
    main()
