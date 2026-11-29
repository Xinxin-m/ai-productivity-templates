#!/usr/bin/env python3
"""The agent's side of a paper-diff page: read the reader's edits, answer with patches, export the approved text.

    python3 paper_diff_agent.py status PAGE.html [--json]
    python3 paper_diff_agent.py patch  PAGE.html --unit ID (--text NEW | --text-file F) [--expect CUR] [--note "..."]
                                       [--mode apply|suggest|note] [--done]
    python3 paper_diff_agent.py export PAGE.html --out FILE_OR_FOLDER

status lists each addition of the reader's as its own item (to expand, polish or answer), then every unit the reader edited, rejected
a change in, commented on or ticked, with the reader's current text next to the
proposed text, plus every comment and the patches the page has not picked up yet.
patch appends to PAGE.agent.json. The page applies it on its next load only if the unit still holds --expect (default:
the reader's current text), so an apply never overwrites a newer edit of the reader's; otherwise it shows as a suggestion card.
export writes the proposed document with the reader's edits, kept originals and rejections applied, in the source format
(a folder of .tex files when the page was built from a folder). Patches the reader has not loaded yet are applied the same way.
"""
import argparse
import difflib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_paper_diff as B  # noqa: E402


class Page:
    def __init__(self, path):
        self.path = Path(path).expanduser().resolve()
        h = self.path.read_text()
        data = lambda i: json.loads(re.search(r'<script type="application/json" id="%s">(.*?)</script>' % i, h, re.S)
                                    .group(1).replace("<\\/", "</"))
        self.units, self.hunks, self.docdata, self.pagedata = data("edit-data"), data("hunk-data"), data("doc-data"), data("page-data")
        self.U = {u["id"]: u for u in self.units}
        self.edits_file = self.path.with_name(self.path.stem + ".edits.json")
        self.agent_file = self.path.with_name(self.path.stem + ".agent.json")
        self.doc = json.loads(self.edits_file.read_text()) if self.edits_file.exists() else {}
        for k in ("units", "comments", "done", "applied", "rejected", "reviewed"):
            self.doc.setdefault(k, {})
        self.agent = json.loads(self.agent_file.read_text()) if self.agent_file.exists() else {"patches": []}
        self.pending = []
        for p in self.agent.get("patches", []):  # patches the page has not loaded yet, applied as the page would
            uid = self.resolve(p.get("unit"))
            if p.get("id") in self.doc["applied"] or not uid or p.get("done_ids") or p.get("mode") in ("note", "suggest"):
                continue
            if self.current(uid) == p.get("expect") and p.get("text") is not None:
                self.pending.append(p)
                self.doc["units"][uid] = {"text": p["text"], "agentPatch": p["id"], "pendingInPage": True}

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


def her_changes(ref, cur):
    """Each stretch the reader added (with what it replaces) and each stretch the reader only deleted, against the text the reader started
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
        adds, dels = her_changes(ref, cur) if state == "edited" else ([], [])
        rows.append({"unit": k, "kind": u["kind"], "where": u["where"], "file": u["file"], "line": u["line"], "state": state,
                     "rejected_hunks": len(rej), "done": done(k), "proposed": u["new"], "current": cur, "base": u["old"],
                     "agent_text": e.get("agentText") if e else None, "additions": adds, "deletions": dels,
                     "comments": [c["text"] for c in d["comments"].get(k, []) if c.get("text", "").strip()]})
    blocks = []
    for h in pg.hunks:
        if h["kind"] in ("table", "figure"):
            k = "h:" + h["id"]
            if h["id"] in d["rejected"] or d["comments"].get(k) or done(k):
                blocks.append({"key": k, "kind": h["kind"], "where": h["where"], "rejected": h["id"] in d["rejected"],
                               "done": done(k), "comments": [c["text"] for c in d["comments"].get(k, []) if c.get("text", "").strip()]})
    known = set(pg.U) | {b["key"] for b in blocks} | {"h:" + h["id"] for h in pg.hunks}
    orphans = {k: [c["text"] for c in v] for k, v in d["comments"].items() if k not in known and v}
    pending = [{"id": p["id"], "unit": p.get("unit"), "mode": p.get("mode", "apply"), "note": p.get("note", "")}
               for p in pg.agent.get("patches", []) if p.get("id") not in d["applied"]]
    additions = [{"item": f"{r['unit']}.{i + 1}", "unit": r["unit"], "file": r["file"], "line": r["line"], "where": r["where"], **a}
                 for r in rows for i, a in enumerate(r["additions"])]
    out = {"page": str(pg.path), "updated": d.get("updated"), "additions": additions, "units": rows, "blocks": blocks,
           "comments_not_on_page": orphans, "patches_open": pending}
    if as_json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    print(f"{pg.path.name}: saved {d.get('updated') or 'never'}; {len(rows)} units and {len(blocks)} blocks touched; "
          f"{len(additions)} additions by the reader to expand, polish or answer")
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
            print("  reader:   " + (r["current"] or "(deleted)"))
            print("  diff:     " + word_diff(r["agent_text"] if r["agent_text"] is not None else r["proposed"], r["current"]))
        for x in r["deletions"]:
            print(f"  deleted:  {x['deleted']}  (after ...{x['before']})")
        for c in r["comments"]:
            print("  comment:  " + c)
    for b in blocks:
        print(f"\n[{b['key']}] {b['kind']}, {b['where']}" + (": rejected" if b["rejected"] else "") + (", done" if b["done"] else ""))
        for c in b["comments"]:
            print("  comment:  " + c)
    for k, cs in orphans.items():
        for c in cs:
            print(f"\n[{k}] comment on an item no longer on the page: {c}")
    for p in pending:
        print(f"\npatch {p['id']} ({p['mode']}) on {p['unit']}: open (the page has not loaded it, or shows it to the reader as a suggestion)")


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
         "text": cur if text is None else text, "note": a.note or "", "mode": a.mode}
    if a.done:
        p["done"] = True
    patches.append(p)
    tmp = pg.agent_file.with_name(f".{pg.agent_file.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(pg.agent, ensure_ascii=False, indent=1) + "\n")
    os.replace(tmp, pg.agent_file)
    print(f"{pid} -> {pg.agent_file} ({a.mode} on {uid}); reload the page to see it")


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
            span = B.caption_span(s, e["fmt"]) if s and e["cap"] else None
            if span:
                s = s[:span[0]] + B.to_src(e["fmt"], "caption", pg.current(e["cap"]), "", "") + s[span[1]:]
        by_file[e["file"]] = by_file.get(e["file"], "") + s
    out = Path(out).expanduser()
    if dd.get("dir"):
        for f, s in by_file.items():
            (out / f).parent.mkdir(parents=True, exist_ok=True)
            (out / f).write_text(s)
        print(f"wrote {len(by_file)} files under {out}")
    else:
        out.write_text("".join(by_file.values()))
        print(f"wrote {out}")
    if pg.pending:
        print(f"note: {len(pg.pending)} patch(es) not yet loaded by the page were applied where the reader's text still matched")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("status")
    s.add_argument("page")
    s.add_argument("--json", action="store_true")
    p = sub.add_parser("patch")
    p.add_argument("page")
    p.add_argument("--unit", required=True)
    p.add_argument("--text")
    p.add_argument("--text-file")
    p.add_argument("--expect", help="the text the unit must still hold for an apply (default: the reader's current text)")
    p.add_argument("--note")
    p.add_argument("--mode", choices=("apply", "suggest", "note"), default="apply")
    p.add_argument("--done", action="store_true", help="also tick the unit when the patch applies")
    x = sub.add_parser("export")
    x.add_argument("page")
    x.add_argument("--out", required=True)
    a = ap.parse_args()
    pg = Page(a.page)
    if a.cmd == "status":
        status(pg, a.json)
    elif a.cmd == "patch":
        patch(pg, a)
    else:
        export(pg, a.out)


if __name__ == "__main__":
    main()
