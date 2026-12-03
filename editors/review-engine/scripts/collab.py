#!/usr/bin/env python3
"""Shared editing page for one report, slide deck or text document, with authors, versions and comments.

Quick start (any file; the page opens in your browser):
  collab.py serve report.html     an ordinary HTML report: every heading, paragraph, list and table is editable
  collab.py serve deck.html       an HTML slide deck: slide strip, drag to reorder, per-slide history
  collab.py serve notes.docx      a Word file (needs pandoc); `collab.py export notes.md` writes it back to .docx
  collab.py serve paper.tex       LaTeX or plain text (.txt) or Markdown (.md): edited as paragraphs, saved byte for byte

History lives next to the file in .collab/<filename>/ (versions.json, comments.json; proposed.json
for staged slides; review.json for the user's decisions on changes by others; original.html, the page
as it was before it was split into blocks). The file on disk is always the latest version.

  collab.py serve   FILE [--port N] [--no-open] [--timeout MIN] [--me NAME]
  collab.py convert FILE.html [--out OUT.html]               write the block form of a report or deck without serving it
  collab.py export  FILE.md [--out OUT.docx]                 save the Markdown of a Word file back to .docx
  collab.py export  FILE.html --html OUT.html                write a playable page: the original head and scripts plus the current slides
  collab.py init    FILE [--version PATH:AUTHOR:NOTE ...]   seed history (oldest first; FILE itself is added last)
  collab.py commit  FILE --author Claude [--note "..."] [--base V]
                    record the file on disk as a new version; --base V merges an edit made on vN
                    with the user's later saves
  collab.py comment FILE --author Claude --quote "exact text" --text "..."
  collab.py reply   FILE --id C3 --author Claude --text "..." [--addressed]   an agent reply; --addressed gives the comment a green check
  collab.py comments FILE [--all]                            print open comments as JSON
  collab.py log     FILE                                     list versions
  collab.py pass-start FILE --author Claude     agent pass: freeze the document and comments; edit .collab/<file>/pass/work.md
  collab.py pass-diff FILE                      blocks the user changed since the freeze, and blocks open now
  collab.py pass-apply FILE                     merge work.md per block: untouched blocks take the agent's text, the user's changed
                                                or open blocks keep theirs (reported); safe to repeat as the user leaves blocks
  collab.py pass-refreeze FILE                  once per pass: freeze the merged text again to redo the kept or deferred blocks
  collab.py pass-finish FILE [--note "..."]     cut the next version (V1, V2, ...) from the merged text
  collab.py propose FILE --page 6 [--mode insert|replace] --html SLIDE.html --author Claude [--note "..."]
                    stage a slide outside the deck; it enters the deck only when the user clicks Approve

Authors: the user (--me, default "You"), Claude, Codex, ChatGPT; a suffix is allowed ("Claude review").
Agents: note the latest version (`log`), edit the file with your normal tools, then run
`commit --author <You> --base <that version>`. A commit made from an older text without --base is
refused: the user's latest text goes back on disk and the edited file is kept in .collab/<file>/refused/.
Unrecorded disk changes are committed as "External" when the page next polls; a file written from
an older text is merged with the user's later saves, and where both changed the same words the user's text stays
and the written file goes to refused/.
"""
import argparse, html.parser, urllib.parse, base64, bisect, copy, difflib, fcntl, gzip, hashlib, http.server, json, os, re, shutil, subprocess, sys, threading, time, webbrowser
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

ASSET = Path(__file__).resolve().parent.parent / "assets" / "collab.html"
COALESCE_SEC = 30 * 60  # consecutive saves by the same human within 30 min merge into one version
JOURNAL_TAIL = 8 << 20  # bytes of edits.jsonl searched for the text an agent started from
COMMENT_LIMIT = 4000  # UTF-16 units, matching the browser's textarea maxlength
NOTE_LIMIT = 32000
SLIDE_ATTR = re.compile(r'''\sdata-(?:slide|s)=(?:"([\w-]+)"|'([\w-]+)')''')
TRAILING_STYLE = re.compile(r'(?<=>)(\s*<style\b[^>]*>.*?</style>)\s*$', re.S | re.I)
PAGE_NUMBER = re.compile(r'(<span class="pg">)\d+(</span>)')
IMAGE = re.compile(r"data:(image/[\w.+-]+);base64,[A-Za-z0-9+/=]+")
IMAGE_URL = re.compile(r"/collab-img/([0-9a-f]{16})")
DISK_CHANGED = "The file changed on disk just now. Try again."
# notes of versions that rewrite the document: aligned by slide ID and never merged with later saves
SLIDE_CHANGE = ("moved slide ", "deleted slide ", "restored slide ", "undid v", "redid v")
MAX_BODY = 20 * 1024 * 1024
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}
UNDO_NOTE = re.compile(r"(undid|redid) v(\d+)\b")

# ---------- storage ----------
def sdir(f):
    d = f.parent / ".collab" / f.name
    d.mkdir(parents=True, exist_ok=True)
    return d

@contextmanager
def lock(f):
    with open(sdir(f) / ".lock", "w") as h:
        fcntl.flock(h, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(h, fcntl.LOCK_UN)

_loaded = {}  # path -> (sha1 of its bytes, parsed JSON); versions.json is parsed again only when it changes

def load(f, name, default):
    p = sdir(f) / name
    if not p.exists():
        return default
    raw = p.read_bytes()
    digest = hashlib.sha1(raw).digest()
    if _loaded.get(p, (None,))[0] != digest:
        _loaded[p] = (digest, json.loads(raw))
    return copy.deepcopy(_loaded[p][1])

def store(f, name, obj):
    p = sdir(f) / name
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1))
    os.replace(tmp, p)

def now():
    return time.time()

def add_version(f, text, author, note="", coalesce=False, ts=None):
    vs = load(f, "versions.json", [])
    if vs and vs[-1]["text"] == text:
        return vs
    # Keep every changed snapshot even when the review UI combines rapid saves.
    # Seed existing versions once so the pre-edit text survives the first coalesce.
    journal = sdir(f) / "edits.jsonl"
    initial = not journal.exists() or journal.stat().st_size == 0
    entries = [{"ts": v["ts"], "author": v["author"], "note": v.get("note", ""), "text": v["text"]} for v in vs] if initial else []
    t = ts or now()
    entries.append({"ts": t, "author": author, "note": note, "text": text})
    with journal.open("a") as out:
        for entry in entries:
            out.write(json.dumps(entry, ensure_ascii=False) + "\n")
    if (coalesce and len(vs) > 1 and vs[-1]["author"] == author
            and not vs[-1].get("note", "").startswith(SLIDE_CHANGE)
            and now() - vs[-1].get("start", vs[-1]["ts"]) < COALESCE_SEC):
        vs[-1].update(text=text, ts=t)
    else:
        vs.append({"v": len(vs), "ts": t, "start": t, "author": author, "note": note, "text": text})
    store(f, "versions.json", vs)
    return vs

def sync_disk(f):
    """Record unrecorded disk edits. Call under lock. A file written from an older text is merged
    with the saves made since, so it never replaces them; afterwards the disk holds vs[-1]."""
    while True:
        vs = load(f, "versions.json", [])
        disk = f.read_text()
        if not vs:
            return add_version(f, disk, "Base", "initial")
        latest = vs[-1]["text"]
        if latest == disk:
            return vs
        old, k = edited_from(f, vs, disk)
        if old == latest:
            return add_version(f, disk, "External", "changed on disk without commit")
        merged, conflicts = merge3(old, latest, disk)
        if write_atomic(f, merged, disk):
            break
    note = f"edited from v{k}, an older text; merged with newer saves"
    if conflicts:
        kept = keep_refused(f, disk, "External")
        note += f"; {len(conflicts)} block(s) changed words saved since, the newer text stays (written file: refused/{kept.name})"
        print(json.dumps({"event": "refused", "file": str(kept), "blocks": len(conflicts)}), file=sys.stderr, flush=True)
    return add_version(f, merged, "External", note)

# ---------- passes: V0 is the original; V1, V2, ... are cut only when an agent pass finishes ----------
PRESENCE_SECONDS = 6

def passes(f):
    ps = load(f, "passes.json", None)
    if ps is None:
        vs = load(f, "versions.json", [])
        ps = [{"n": 0, "v": 0, "ts": vs[0]["ts"] if vs else now(), "author": "Base", "note": "original"}]
    return ps

def pass_dir(f):
    d = sdir(f) / "pass"
    return d

def pass_info(f):
    p = pass_dir(f) / "pass.json"
    return json.loads(p.read_text()) if p.exists() else None

def locked_blocks(f, current):
    """Indexes of blocks of `current` that the page reports as focused, unsaved or just edited (the report expires)."""
    out = set()
    for b in load(f, "presence.json", {}).get("blocks", []):
        if b["until"] < now():
            continue
        if isinstance(b.get("i"), int) and 0 <= b["i"] < len(current):
            out.add(b["i"])
        out |= {j for j, c in enumerate(current) if b.get("text") and c.strip() == b["text"].strip()}
    return out

def merge_pass(frozen, work, current, locked, applied=None):
    """Per-block merge. Blocks the user did not touch since the freeze take the agent's result; blocks the user changed keep the user's text;
    a block the user has open (locked) is left as it is and reported as deferred. Returns (blocks, record, applied, kept, deferred), where record is what the next apply compares the user's page against with
    indexes into `current`."""
    wrows = align(frozen, work)
    to_work = {k: j for k, j in wrows if k is not None and j is not None}
    gone = {k for k, j in wrows if k is not None and j is None}
    after, last = {}, -1
    for k, j in wrows:
        if k is None:
            after.setdefault(last, []).append(work[j])
        else:
            last = k
    base = applied if applied is not None else frozen  # what the page held at the last apply: only a change to it is the user's
    bmap = {j: k for k, j in align(base, current) if k is not None and j is not None}
    seen = {c.strip() for c in current}
    out, rec, applied, kept, deferred = [], [], [], [], []
    def inserts(k):
        for b in after.get(k, []):
            if b.strip() not in seen:
                out.append(b); rec.append(b); seen.add(b.strip())
    inserts(-1)
    for k, j in align(frozen, current):
        if k is None:
            out.append(current[j]); rec.append(current[j])
            continue
        if j is None:
            inserts(k)
            continue
        f, c = frozen[k], current[j]
        w = None if k in gone else work[to_work[k]] if k in to_work else f
        if w == f or c == w:
            out.append(c); rec.append(c)
        elif c != (base[bmap[j]] if j in bmap else None):
            out.append(c); rec.append(f); kept.append(j)
        elif j in locked:
            out.append(c); rec.append(f); deferred.append(j)
        else:
            applied.append(j)
            if w is not None:
                out.append(w); rec.append(w)
        inserts(k)
    return out, rec, applied, kept, deferred

def pass_start(f, author, again=False):
    with lock(f):
        info = pass_info(f)
        if again and (not info or info["round"] >= 2):
            return None, "no pass to freeze again, or it was already frozen twice"
        if info and not again:
            return None, f"a pass by {info['author']} is already open; run pass-apply and pass-finish, or pass-refreeze"
        vs = sync_disk(f)
        d = pass_dir(f); d.mkdir(exist_ok=True)
        text = f.read_text()
        (d / "frozen.md").write_text(text)
        (d / "work.md").write_text(text)
        (d / "applied.md").unlink(missing_ok=True)
        (d / "frozen-comments.json").write_text(json.dumps(load(f, "comments.json", []), ensure_ascii=False, indent=1))
        info = {"author": info["author"] if again else author, "ts": now(), "round": 2 if again else 1, "frozen_v": len(vs) - 1, "merged_v": info["merged_v"] if again else None}
        (d / "pass.json").write_text(json.dumps(info))
    return {"frozen": str(d / "frozen.md"), "work": str(d / "work.md"), "round": info["round"]}, ""

def pass_diff(f):
    with lock(f):
        info = pass_info(f)
        if not info:
            return None, "no open pass; run pass-start"
        sync_disk(f)
        d = pass_dir(f)
        applied = d / "applied.md"
        frozen, current = paras((applied if applied.exists() else d / "frozen.md").read_text()), paras(f.read_text())
        rows = [{"i": j, "frozen": None if k is None else frozen[k], "current": None if j is None else current[j]}
                for k, j in align(frozen, current) if k is None or j is None or frozen[k] != current[j]]
        return {"changed_since_freeze": rows, "open_now": sorted(locked_blocks(f, current))}, ""

def pass_apply(f, author):
    with lock(f):
        info = pass_info(f)
        if not info:
            return None, "no open pass; run pass-start"
        d = pass_dir(f)
        vs = sync_disk(f)
        disk = f.read_text()
        frozen, work, current = (paras(x) for x in ((d / "frozen.md").read_text(), (d / "work.md").read_text(), disk))
        last = d / "applied.md"
        out, rec, applied, kept, deferred = merge_pass(frozen, work, current, locked_blocks(f, current), paras(last.read_text()) if last.exists() else None)
        merged = join(out)
        last.write_text(join(rec))
        if merged != disk:
            if not write_atomic(f, merged, disk):
                return None, "the document changed while merging; run pass-apply again"
            note = f"{info['author']} pass: {len(applied)} block(s) applied, {len(kept)} kept as the user's, {len(deferred)} deferred"
            vs = add_version(f, merged, info["author"], note)
        info["merged_v"] = len(vs) - 1
        (d / "pass.json").write_text(json.dumps(info))
        return {"applied": applied, "kept_hers": [{"i": j, "current": current[j]} for j in kept],
                "deferred_open_blocks": [{"i": j, "current": current[j]} for j in deferred], "round": info["round"]}, ""

def pass_finish(f, note=""):
    with lock(f):
        info = pass_info(f)
        if not info:
            return None, "no open pass; run pass-start"
        if info["merged_v"] is None:
            return None, "run pass-apply first"
        ps = passes(f)
        ps.append({"n": len(ps), "v": info["merged_v"], "ts": now(), "author": info["author"], "note": note or "agent pass"})
        store(f, "passes.json", ps)
        review = load(f, "review.json", None)
        if review:
            for d in review["decisions"].values():
                d.setdefault("finished", now())
            store(f, "review.json", review)
        shutil.rmtree(pass_dir(f))
        return {"version": f"V{ps[-1]['n']}"}, ""

def commit(f, author, note, base=None):
    """Record the file on disk as author's version. Call under lock. Returns (error, versions)."""
    vs = load(f, "versions.json", [])
    disk = f.read_text()
    if not vs or vs[-1]["text"] == disk:
        return "", add_version(f, disk, author, note)
    n, latest = len(vs) - 1, vs[-1]["text"]
    old, k = edited_from(f, vs, disk, base)
    if old == latest:
        return "", add_version(f, disk, author, note)
    merged, conflicts = merge3(old, latest, disk) if base is not None else (None, None)
    if merged is not None and not conflicts:
        if not write_atomic(f, merged, disk):
            return f"refused: {f.name} changed again during the commit. Run commit again.", vs
        return "", add_version(f, merged, author, (note + "; " if note else "") + f"edited from v{k}, merged with newer saves")
    kept = keep_refused(f, disk, author)
    write_atomic(f, latest, disk)
    if conflicts:
        where = "; ".join(re.sub(r"<[^>]+>|\s+", " ", b).strip()[:80] for b in conflicts)
        return (f"refused: {len(conflicts)} block(s) you edited were also changed in v{k + 1}..v{n}: {where}\n"
                f"{f.name} is back to v{n} and your file is kept at {kept}. Redo those edits on the current file."), vs
    return (f"refused: {f.name} was edited from v{k}, but v{k + 1}..v{n} were saved since. {f.name} is back to v{n} "
            f"and your file is kept at {kept}.\nTo merge: cp '{kept}' '{f}' && collab.py commit '{f}' --author {author} --base {k}"), vs

def keep_refused(f, text, author):
    d = sdir(f) / "refused"
    d.mkdir(exist_ok=True)
    p = d / f"{time.strftime('%Y%m%d-%H%M%S')}-{re.sub(r'[^\w-]+', '_', author)}{f.suffix}"
    p.write_text(text)
    return p

def snapshots(f, vs):
    """(text, version) for every text the file has held recently, oldest first. Saves within
    COALESCE_SEC overwrite one version, so the journal holds the in-between texts."""
    out = {v["text"]: (v["ts"], k) for k, v in enumerate(vs)}
    journal = sdir(f) / "edits.jsonl"
    if journal.exists():
        with journal.open("rb") as h:
            size = h.seek(0, 2)
            h.seek(max(0, size - JOURNAL_TAIL))
            lines = h.read().split(b"\n")[1 if size > JOURNAL_TAIL else 0:]
        starts = [v.get("start", v["ts"]) for v in vs]
        for line in lines:
            if line.strip():
                e = json.loads(line)
                out.setdefault(e["text"], (e["ts"], max(bisect.bisect_right(starts, e["ts"]) - 1, 0)))
    return [(text, k) for text, (ts, k) in sorted(out.items(), key=lambda x: x[1][0])]

def edited_from(f, vs, disk, base=None):
    """(text, version) the disk text was most likely made from: among the snapshots (of version base,
    if given) with the fewest changed blocks, the one with the fewest changed words. Ties go to the
    older one, which merges safely."""
    cands = [(t, k) for t, k in snapshots(f, vs) if base is None or k == base] or [(vs[base]["text"], base)]
    blocks = set(paras(disk))
    changed = [len(set(paras(t)) ^ blocks) for t, _ in cands]
    return min((c for c, n in zip(cands, changed) if n == min(changed)), key=lambda c: distance(c[0], disk))

def distance(a, b):
    """Words changed between texts a and b."""
    pa, pb = paras(a), paras(b)
    p, s = trimmed(pa, pb)
    d = 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, pa[p:len(pa) - s], pb[p:len(pb) - s], autojunk=False).get_opcodes():
        if op == "replace" and i2 - i1 == j2 - j1:
            for x, y in zip(pa[p + i1:p + i2], pb[p + j1:p + j2]):
                d += sum(max(c2 - c1, e2 - e1) for o, c1, c2, e1, e2 in opcodes(toks(x), toks(y)) if o != "equal")
        elif op != "equal":
            d += sum(len(toks(x)) for x in pa[p + i1:p + i2] + pb[p + j1:p + j2])
    return d

def touching(base, a, b):
    """True when the word edits base->a and base->b overlap or are adjacent."""
    bt = toks(base)
    ra, rb = ([(i1, i2) for op, i1, i2, _, _ in opcodes(bt, toks(x)) if op != "equal"] for x in (a, b))
    return any(x1 <= y2 and y1 <= x2 for x1, x2 in ra for y1, y2 in rb)

def merge3(base, ours, theirs):
    """Apply the block changes base->theirs (the written file) to ours (saved since). Where ours
    changed the same words or block, ours stays. Returns (text, blocks of theirs not applied)."""
    b, o, t = paras(base), paras(ours), paras(theirs)
    in_o = {i: k for i, k in align(b, o) if i is not None}
    rows = align(b, t)
    kept = {b[i] for i, j in rows if j is None and in_o[i] is not None and o[in_o[i]] != b[i]}
    out = [[x] for x in o]  # out[k]: what replaces the user's block k, followed by blocks inserted after it
    head, conflicts = [], [b[i] for i, j in rows if j is None and b[i] in kept]
    anchor = head
    for i, j in rows:
        if i is None:
            if t[j] not in kept and (t[j] not in o or t[j] in b):
                anchor.append(t[j])
            continue
        k = in_o[i]
        if k is not None:
            anchor = out[k]
        if j is not None and t[j] == b[i] or k is None and j is None:
            continue
        if k is None:
            conflicts.append(t[j])
        elif j is None:
            if o[k] == b[i]:
                out[k][0] = None
        elif o[k] == b[i]:
            out[k][0] = t[j]
        elif o[k] != t[j]:
            m = None if touching(b[i], o[k], t[j]) else unpatch(t[j], b[i], o[k])
            if m is None:
                conflicts.append(t[j])
            else:
                out[k][0] = m
    return join([x for x in head + sum(out, []) if x is not None]), conflicts

# ---------- text model ----------
def paras(t):
    return [p.strip("\n") for p in re.split(r"\n\s*\n", t.strip("\n")) if p.strip()]

def join(ps):
    return "\n\n".join(p.rstrip() for p in ps if p.strip()) + "\n"

def toks(s):
    return re.findall(r"\s+|\S+", s)

def slide_id(block):
    tag = re.match(r"^\s*<(?:div|section)\b[^>]*>", block or "", re.I)
    match = SLIDE_ATTR.search(tag[0]) if tag else None
    return (match[1] or match[2]) if match else None

class TextOnly(html.parser.HTMLParser):
    """Visible text of a slide: no tags, no styles, no hover tips."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], []
    def handle_starttag(self, tag, attrs):
        hidden = tag in ("style", "script", "template") or "tip" in (dict(attrs).get("class") or "").split()
        if self.skip or hidden:
            self.skip.append(tag)
        elif tag in ("br", "p", "li", "h1", "h2", "h3", "h4", "div", "tr"):
            self.out.append("\n")
    def handle_endtag(self, tag):
        if self.skip and tag == self.skip[-1]:
            self.skip.pop()
        elif not self.skip and tag in ("p", "li", "h1", "h2", "h3", "h4", "div", "tr"):
            self.out.append("\n")
    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)

def slide_text(text, key):
    """Clean text of the blocks that make up slide `key`, or None when the version has no such slide."""
    blocks = paras(text)
    indices = slide_groups(blocks).get(key) if key else range(len(blocks))
    if not indices:
        return None
    parser = TextOnly()
    for i in indices:
        parser.feed(blocks[i])
    lines = [re.sub(r"[ \t]+", " ", l).strip() for l in "".join(parser.out).splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"

def slide_groups(blocks):
    """Return stable slide IDs and their contiguous block indices, in document order."""
    groups = {}
    for i, block in enumerate(blocks):
        key = slide_id(block)
        if key is None:
            continue
        indices = groups.setdefault(key, [])
        if indices and i != indices[-1] + 1:
            return {}
        indices.append(i)
    return groups

def trimmed(a, b):
    """Lengths of the common prefix and suffix; SequenceMatcher is quadratic on long HTML
    blocks, so only the differing middle goes through it."""
    p = len(os.path.commonprefix([a, b]))
    s = len(os.path.commonprefix([a[p:][::-1], b[p:][::-1]]))
    return p, s

def opcodes(a, b):
    p, s = trimmed(a, b)
    ops = [("equal", 0, p, 0, p)] if p else []
    sm = difflib.SequenceMatcher(None, a[p:len(a) - s], b[p:len(b) - s], autojunk=False)
    ops += [(op, i1 + p, i2 + p, j1 + p, j2 + p) for op, i1, i2, j1, j2 in sm.get_opcodes()]
    if s:
        ops.append(("equal", len(a) - s, len(a), len(b) - s, len(b)))
    return ops

def similarity(a, b, floor):
    """Approximate difflib ratio of a and b (frequent tokens ignored), or 0 when its upper bounds cannot beat floor."""
    p, s = trimmed(a, b)
    same, rest = 2 * (p + s), len(a) + len(b) - 2 * (p + s)
    sm = difflib.SequenceMatcher(None, a[p:len(a) - s], b[p:len(b) - s], autojunk=True)
    for bound in (sm.real_quick_ratio, sm.quick_ratio, sm.ratio):
        r = (same + bound() * rest) / (same + rest)
        if r <= floor:
            return 0.0
    return r

def align(old, new):
    """Rows (oi, ni) with None for missing side."""
    rows = []
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            rows += [(i1 + k, j1 + k) for k in range(i2 - i1)]
        elif op == "delete":
            rows += [(i, None) for i in range(i1, i2)]
        elif op == "insert":
            rows += [(None, j) for j in range(j1, j2)]
        else:
            oi = i1
            old_toks = {k: toks(old[k]) for k in range(i1, i2)}
            for j in range(j1, j2):
                best, bi, new_toks = 0.3, None, toks(new[j])
                for k in range(oi, i2):
                    r = similarity(old_toks[k], new_toks, best)
                    if r > best:
                        best, bi = r, k
                if bi is None:
                    rows.append((None, j))
                else:
                    rows += [(i, None) for i in range(oi, bi)]
                    rows.append((bi, j))
                    oi = bi + 1
            rows += [(i, None) for i in range(oi, i2)]
    return rows

def align_document(old, new):
    """Match moved slides by ID and keep the current slide order in the editor."""
    before, after = slide_groups(old), slide_groups(new)
    if not before or list(before) == list(after) or (not after and any(slide_id(p) for p in new)):
        return align(old, new)

    def align_indices(old_indices, new_indices):
        return [(old_indices[i] if i is not None else None, new_indices[j] if j is not None else None)
                for i, j in align([old[i] for i in old_indices], [new[j] for j in new_indices])]

    old_other = [i for i, p in enumerate(old) if slide_id(p) is None]
    new_other = [i for i, p in enumerate(new) if slide_id(p) is None]
    layout = align_indices(old_other, new_other)
    pairs = [(i, j) for i, j in layout if j is None]
    current = {j: i for i, j in layout if j is not None}
    for key in after.keys() | before.keys():
        for i, j in align_indices(before.get(key, []), after.get(key, [])):
            if j is None:
                pairs.append((i, None))
            else:
                current[j] = i
    # Put removed blocks before the next surviving block of the same slide if possible.
    positions = {i: j for j, i in current.items() if i is not None}
    removed = {}
    for i, _ in sorted(pairs):
        key = slide_id(old[i])
        target = next((positions[k] for k in before.get(key, []) if k > i and k in positions), len(new))
        removed.setdefault(target, []).append((i, None))
    rows = []
    for j in range(len(new)):
        rows.extend(removed.get(j, []))
        rows.append((current[j], j))
    rows.extend(removed.get(len(new), []))
    return rows

_built = []  # ((author, text), step) per version of the last build; its unchanged prefix is reused
_located = {}  # results of slow block matching against the latest version, which is _located["at"]

def build(vs):
    """Per version: paragraphs, token blame, parent map (new idx -> old idx)."""
    global _built
    keep = 0
    while keep < min(len(vs), len(_built)) and _built[keep][0] == (vs[keep]["author"], vs[keep]["text"]):
        keep += 1
    out = [step for _, step in _built[:keep]]
    for k, v in enumerate(vs[keep:], keep):
        ps = paras(v["text"])
        if k == 0:
            out.append({"ps": ps, "blame": [[None] * len(toks(p)) for p in ps], "parent": {}, "rows": []})
            continue
        prev = out[-1]
        blame, parent = [None] * len(ps), {}
        align_version = align_document if v.get("note", "").startswith(SLIDE_CHANGE) else align
        rows = align_version(prev["ps"], ps)
        for oi, ni in rows:
            if ni is None:
                continue
            nt = toks(ps[ni])
            if oi is None:
                blame[ni] = [v["author"]] * len(nt)
                continue
            parent[ni] = oi
            ob = prev["blame"][oi]
            if prev["ps"][oi] == ps[ni]:
                blame[ni] = ob
                continue
            b = [v["author"]] * len(nt)
            for op, i1, i2, j1, j2 in opcodes(toks(prev["ps"][oi]), nt):
                if op == "equal":
                    b[j1:j2] = ob[i1:i2]
            blame[ni] = b
        out.append({"ps": ps, "blame": blame, "parent": parent, "rows": rows})
    _built = [((v["author"], v["text"]), step) for v, step in zip(vs, out)]
    return out

def segs_push(segs, t, op, a):
    if segs and segs[-1]["op"] == op and segs[-1]["a"] == a:
        segs[-1]["t"] += t
    else:
        segs.append({"t": t, "op": op, "a": a})

def state(f, base=None, me="You"):
    with lock(f):
        vs = sync_disk(f)
        cs = load_comments(f, me)
        review = load(f, "review.json", None)
        if review is None:
            # Start reviewing after the user's last own version; later versions by others are pending.
            review = {"from": max([k for k, v in enumerate(vs) if v["author"] == me] or [0]), "decisions": {}}
            store(f, "review.json", review)
        proposals = [p for p in load(f, "proposed.json", []) if p["status"] == "pending"]
        revision = rev(f)
    n = len(vs) - 1
    ps = passes(f)
    base = ps[-1]["v"] if base is None else base
    base = max(n - 1, 0) if not 0 <= base <= n else base
    if n == 0:
        base = 0
    B = build(vs)
    cur, old = B[n], B[base]
    authors_since = {v["author"] for v in vs[base + 1:]}
    del_author = next(iter(authors_since)) if len(authors_since) == 1 else None
    # history per current paragraph
    def hist(ni):
        h, k, i = [], n, ni
        while k >= 0 and i is not None:
            t = B[k]["ps"][i]
            if not h or h[-1]["text"] != t:
                h.append({"v": k, "author": vs[k]["author"], "ts": vs[k]["ts"], "text": t})
            elif h:
                h[-1].update(v=k, author=vs[k]["author"], ts=vs[k]["ts"])  # earliest version with this text
            i = B[k]["parent"].get(i) if k > 0 else None
            k -= 1
        return h
    rows = []
    groups = slide_groups(cur["ps"])
    align_version = align_document if any(v.get("note", "").startswith(SLIDE_CHANGE) for v in vs[base + 1:]) else align
    for oi, ni in align_version(old["ps"], cur["ps"]):
        segs = []
        if ni is None:
            segs_push(segs, old["ps"][oi], "del", del_author)
            rows.append({"i": None, "cur": None, "old": old["ps"][oi], "segs": segs, "hist": [],
                         "slide": slide_id(old["ps"][oi])})
            continue
        nt, nb = toks(cur["ps"][ni]), cur["blame"][ni]
        if oi is None:
            for t, a in zip(nt, nb):
                segs_push(segs, t, "ins", a)
        else:
            ot = toks(old["ps"][oi])
            for op, i1, i2, j1, j2 in opcodes(ot, nt):
                if op in ("delete", "replace"):
                    segs_push(segs, "".join(ot[i1:i2]), "del", del_author)
                if op in ("insert", "replace"):
                    for t, a in zip(nt[j1:j2], nb[j1:j2]):
                        segs_push(segs, t, "ins", a)
                if op == "equal":
                    segs_push(segs, "".join(nt[j1:j2]), "eq", None)
        rows.append({"i": ni, "cur": cur["ps"][ni], "old": None if oi is None else old["ps"][oi],
                     "segs": segs, "hist": hist(ni), "slide": slide_id(cur["ps"][ni])})
    if f.suffix.lower() not in (".html", ".htm"):
        for row in rows:
            row["table"] = parse_table(row["cur"]) if row["cur"] else None
    # attach comments to current paragraphs, or to the block of a proposed slide
    for c in cs:
        c["row"] = None
        if c.get("proposal"):
            blocks = next((p["blocks"] for p in proposals if p["id"] == c["proposal"]), [])
            c["row"] = next((i for i, b in enumerate(blocks) if b == c.get("para") or (c.get("quote") and c["quote"] in b)), 0)
            continue
        para = c.get("para", "")
        key = slide_id(para)
        candidates = groups.get(key, []) if key else range(len(cur["ps"]))
        exact = next((i for i in candidates if cur["ps"][i] == para), None)
        if exact is not None:
            c["row"] = exact
            continue
        c["row"] = remembered((n, vs[-1]["ts"]), ("comment", para, c.get("quote")), lambda: closest(cur["ps"], candidates, para, c.get("quote")))
    meta = [{k: v[k] for k in ("v", "ts", "author", "note")} for v in vs]
    done, undone = undo_stack(vs, me)
    reviewed = pending_changes(vs, B, review, me, decided=True)
    changes = [c for c in reviewed if not c["finished"]]
    done_changes = [c for c in reviewed if c["finished"]]
    first = {}
    for c in changes:
        first.setdefault(c["slide"], c["v"])
    before = {key: [B[v - 1]["ps"][i] for i in slide_groups(B[v - 1]["ps"]).get(key, [])] for key, v in first.items() if key}
    return {"versions": meta, "latest": n, "base": base, "rows": rows, "comments": cs,
            "rev": revision, "kind": "html" if f.suffix.lower() in (".html", ".htm") else "md", "name": f.name,
            "slides": list(groups), "slide_deck": bool(groups or any(slide_groups(b["ps"]) for b in B)),
            "passes": ps, "pass_open": bool(pass_info(f)), "comment_limit": COMMENT_LIMIT, "note_limit": NOTE_LIMIT, "changes": changes, "done_changes": done_changes, "slides_before": before,
            "pending_blocks": sorted({remembered((n, vs[-1]["ts"]), c["new"], lambda: locate(cur["ps"], c["new"])) for c in changes if c["new"] is not None and not c["decision"]} - {None}),
            "proposals": proposals, "undo": meta[done[-1]] if done else None, "redo": meta[undone[-1]] if undone else None}

def rev(f):
    d = sdir(f)
    return "-".join(str(int((d / x).stat().st_mtime_ns)) if (d / x).exists() else "0"
                    for x in ("versions.json", "comments.json", "proposed.json", "review.json")) + "-" + str(f.stat().st_mtime_ns)

# ---------- mutations ----------
ZOOM = re.compile(r"""\s+style=(["'])\s*zoom:\s*[\d.]+;?\s*\1|(?<=style=["'])zoom:\s*[\d.]+;?\s*""")

def norm_ps(s, was=""):
    """Blocks of s as saved: no trailing space, none of the view-only zoom the page sets on slides, and no <tbody>
    the browser adds to a table that had none in the file `was`."""
    out = []
    for p in paras(s or ""):
        p = ZOOM.sub("", p.rstrip())
        out.append(re.sub(r"</?tbody\b[^>]*>", "", p) if "<tbody" in p and "<tbody" not in was else p)
    return out

def find_run(ps, i, old_ps):
    """Index where old_ps sits in ps as a consecutive run (prefer i), else None."""
    k = len(old_ps)
    cand = ([i] if isinstance(i, int) else []) + list(range(len(ps)))
    for j in cand:
        if 0 <= j and ps[j:j + k] == old_ps:
            return j
    return None

def edit_para(f, i, old, new, author, insert_after=None):
    """Replace the paragraph(s) the page was editing. The human's text always lands:
    trailing spaces and blank lines typed mid-edit are normalized, and if an agent changed
    the same paragraph meanwhile, the user's text replaces the closest match (the agent's text
    stays in the version history). Returns (ok, error, stored_text, note)."""
    new_ps = norm_ps(new, old)
    with lock(f):
        while True:
            note = ""
            vs = sync_disk(f)
            ps = [p.rstrip() for p in paras(vs[-1]["text"])]
            if insert_after is not None:
                ps[insert_after + 1:insert_after + 1] = new_ps
            else:
                old_ps = norm_ps(old)
                # An immediately saved empty draft removed its old run. Retyping
                # inserts at the same paragraph position instead of failing forever.
                j = find_run(ps, i, old_ps) if old_ps else min(max(i if isinstance(i, int) else len(ps), 0), len(ps))
                k = len(old_ps)
                if j is None and old_ps:
                    # someone else changed this paragraph: take the most similar one
                    best, j = 0.0, None
                    target = "\n\n".join(old_ps)
                    key = slide_id(old_ps[0])
                    candidates = slide_groups(ps).get(key, []) if key else range(len(ps))
                    if key and not candidates:
                        return False, "this slide was deleted in another tab", "", ""
                    for x in candidates:
                        r = difflib.SequenceMatcher(None, target, ps[x], autojunk=False).ratio()
                        if r > best:
                            best, j = r, x
                    if best >= 0.5:
                        k, note = 1, "merged over a newer change"
                    else:
                        j = candidates[-1] + 1 if key else min(max(i if isinstance(i, int) else len(ps), 0), len(ps))
                        k, note = 0, "added next to a changed paragraph"
                if j is None:
                    return False, "nothing to save", "", ""
                new_ps = norm_ps("\n\n".join(new_ps), "\n".join(ps[j:j + k]))
                ps[j:j + k] = new_ps
            text = join(ps)
            if text == vs[-1]["text"]:
                return True, "", "\n\n".join(new_ps), note
            if write_atomic(f, text, vs[-1]["text"]):
                break
        add_version(f, text, author, "edited in page" + (f" ({note})" if note else ""), coalesce=not note)
    return True, "", "\n\n".join(new_ps), note

def deck_error(parts, groups):
    if not groups and any(slide_id(p) for p in parts):
        return "Slide blocks must be contiguous"
    if groups and sum(map(len, groups.values())) != list(groups.values())[-1][-1] - next(iter(groups.values()))[0] + 1:
        return "Keep shared styles and other document blocks outside the slides"
    return ""

def write_slides(f, parts, groups, slides, order, expect):
    """Write the deck with slides (key -> blocks) in order, page numbers renumbered, if the disk
    still holds expect. Call under lock. Returns the text, or None."""
    # Some older decks store shared CSS after the cover's closing tag.
    # Lift it out before moving or removing that slide.
    styles = []
    for blocks in slides.values():
        for i, block in enumerate(blocks):
            style = TRAILING_STYLE.search(block)
            if style:
                css = style[1].strip()
                if css not in parts and css not in styles:
                    styles.append(css)
                blocks[i] = block[:style.start()].rstrip()
    first = min((indices[0] for indices in groups.values()), default=len(parts))
    text = join(parts[:first] + styles + [PAGE_NUMBER.sub(lambda m: f"{m[1]}{n}{m[2]}", p)
                for n, k in enumerate(order, 1) for p in slides[k]]
                + [p for p in parts[first:] if slide_id(p) is None])
    return text if write_atomic(f, text, expect) else None

def write_atomic(f, text, expect=None):
    """Replace f with text in one step; with expect, only while f still holds expect."""
    with NamedTemporaryFile(mode="w", dir=sdir(f), encoding="utf-8", delete=False) as tmp:
        temp = Path(tmp.name)
        try:
            tmp.write(text)
            tmp.close()
            group = f.stat().st_gid
            if temp.stat().st_gid != group:
                os.chown(temp, -1, group)
            shutil.copystat(f, temp)
            os.utime(temp, None)
            if expect is not None and f.read_text() != expect:
                return False
            os.replace(temp, f)
            return True
        finally:
            temp.unlink(missing_ok=True)

def slide_op(f, data, author):
    """Move, delete or restore a whole slide against the current saved order."""
    op, key = data.get("op"), data.get("slide")
    if op not in ("move", "delete", "restore") or not isinstance(key, str):
        return False, "Unknown slide action"
    with lock(f):
        vs = sync_disk(f)
        parts = paras(vs[-1]["text"])
        groups = slide_groups(parts)
        order = list(groups)
        if data.get("expected") != order:
            return False, "Slide order changed. Review the current order and try again."
        error = deck_error(parts, groups)
        if error:
            return False, error
        slides = {k: [parts[i] for i in indices] for k, indices in groups.items()}
        if op == "restore":
            base = data.get("base")
            if key in groups or type(base) is not int or not 0 <= base < len(vs) - 1:
                return False, "That slide version is no longer available"
            previous = paras(vs[base]["text"])
            old_groups = slide_groups(previous)
            if key not in old_groups:
                return False, "That slide version is no longer available"
            later = list(old_groups)[list(old_groups).index(key) + 1:]
            index = next((order.index(k) for k in later if k in order), len(order))
            order.insert(index, key)
            slides[key] = [previous[i] for i in old_groups[key]]
        else:
            if key not in groups:
                return False, "That slide is no longer available"
            if op == "move":
                before = data.get("before")
                if before == key or (before is not None and before not in order):
                    return False, "Choose another slide position"
                order.remove(key)
                order.insert(len(order) if before is None else order.index(before), key)
            else:
                if data.get("blocks") != slides[key]:
                    return False, "This slide changed. Review its latest version before deleting it."
                order.remove(key)

        if order == list(groups):
            return True, ""
        text = write_slides(f, parts, groups, slides, order, vs[-1]["text"])
        if text is None:
            return False, DISK_CHANGED
        note = {"move": "moved", "delete": "deleted", "restore": "restored"}[op] + f" slide {key}"
        if op == "delete" and isinstance(data.get("title"), str):
            note = f"deleted slide {list(groups).index(key) + 1}: {data['title']}"
        add_version(f, text, author, note)
    return True, ""

# ---------- undo and redo, each saved as a new version ----------
def undo_stack(vs, me):
    """The user's changes that can be undone (latest last) and the user's undone changes that can be redone (next last).
    Versions by anyone else are not on the user's stack."""
    done, undone = [], []
    for k in range(1, len(vs)):
        if vs[k]["text"] == vs[k - 1]["text"] or vs[k]["author"] != me:
            continue
        m = UNDO_NOTE.match(vs[k].get("note", ""))
        if m and m[1] == "undid" and done and done[-1] == int(m[2]):
            undone.append(done.pop())
        elif m and m[1] == "redid" and undone and undone[-1] == int(m[2]):
            done.append(undone.pop())
        else:
            done.append(k)
            undone.clear()
    return done, undone

def replay_change(current, before, after, direction):
    """current (blocks) with the block changes that turned before into after undone (or done again, for redo); None when
    someone's later edit overlaps one of them. Everything else in current stays."""
    strip = lambda b: b.strip() if b is not None else None
    before, after, current = [strip(b) for b in before], [strip(b) for b in after], [strip(b) for b in current]
    changes = [(before[oi] if oi is not None else None, after[ni] if ni is not None else None)
               for oi, ni in align(before, after) if oi is None or ni is None or before[oi] != after[ni]]
    for old, new in (reversed(changes) if direction == "undo" else changes):
        target = new if direction == "undo" else old
        if target is not None and target not in current:  # the block was changed again after the user's edit: leave it
            return None
        current = revert_change(current, before, old, new) if direction == "undo" else revert_change(current, after, new, old)
        if current is None:
            return None
    return current

def undo_op(f, data, me):
    """Undo the user's version v (the user's latest change) or redo it (the user's latest undone change), applied to the current text."""
    op, k = data.get("op"), data.get("v")
    with lock(f):
        vs = sync_disk(f)
        done, undone = undo_stack(vs, me)
        stack = {"undo": done, "redo": undone}.get(op)
        if not stack or stack[-1] != k:
            return False, "The document changed. Look at the current version and try again.", ""
        disk = f.read_text()
        out = replay_change(paras(disk), paras(vs[k - 1]["text"]), paras(vs[k]["text"]), op)
        note = vs[k].get("note") or f"edit by {vs[k]['author']}"
        if out is None:
            return False, f"Cannot {op} your change: someone changed the same text after it.", ""
        text = join(out)
        if not write_atomic(f, text, disk):
            return False, DISK_CHANGED, ""
        add_version(f, text, me, f"{'undid' if op == 'undo' else 'redid'} v{k}: {note}")
    return True, "", note

# ---------- review of changes by others ----------
def pending_changes(vs, B, review, me, decided=False):
    """Block-level changes in versions by others since the user's review point. By default only those the user has not decided;
    decided=True also returns the decided ones, each with its decision and whether pass-finish has filed it as done."""
    out = []
    for k in range(review["from"] + 1, len(vs)):
        if vs[k]["author"] == me:
            continue
        for oi, ni in B[k]["rows"]:
            old = B[k - 1]["ps"][oi] if oi is not None else None
            new = B[k]["ps"][ni] if ni is not None else None
            uid = f"{k}:{oi}:{ni}"
            d = review["decisions"].get(uid)
            if old != new and (d is None or decided):
                out.append({"id": uid, "v": k, "author": vs[k]["author"], "ts": vs[k]["ts"], "note": vs[k].get("note", ""),
                            "old": old, "new": new, "slide": slide_id(new or old),
                            "decision": d and d["decision"], "finished": bool(d and d.get("finished"))})
    return out

def unpatch(old, new, cur):
    """Undo the word edits that turned old into new inside cur, which may have changed since.
    None when a later edit overlaps one of them."""
    ot, nt, ct = toks(old), toks(new), toks(cur)
    at = {}
    for op, i1, i2, j1, j2 in opcodes(nt, ct):
        if op == "equal":
            at.update({i1 + x: j1 + x for x in range(i2 - i1)})
    edits = []
    for op, i1, i2, j1, j2 in opcodes(ot, nt):
        if op == "equal":
            continue
        if j2 > j1:
            span = [at.get(j) for j in range(j1, j2)]
            if None in span or span != list(range(span[0], span[0] + len(span))):
                return None
            a, b = span[0], span[-1] + 1
        elif at.get(j1 - 1) is not None:
            a = b = at[j1 - 1] + 1
        elif at.get(j1) is not None:
            a = b = at[j1]
        else:
            return None
        edits.append((a, b, ot[i1:i2]))
    for a, b, words in sorted(edits, reverse=True):
        ct[a:b] = words
    return "".join(ct)

def remembered(at, key, compute):
    """compute(), remembered until the latest version (at) changes."""
    global _located
    if _located.get("at") != at:
        _located = {"at": at}
    if key not in _located:
        _located[key] = compute()
    return _located[key]

def closest(ps, candidates, para, quote):
    """Index of the block holding quote, else of the block most like para (a commented block edited since)."""
    best, row = 0.0, None
    for k in candidates:
        if quote and quote in ps[k]:
            return k
        r = difflib.SequenceMatcher(None, para, ps[k], autojunk=False).quick_ratio()
        if r > best:
            best, row = r, k
    return row

def locate(ps, new):
    """Index of block new in ps, or of the block it most likely became since (same slide, similar words)."""
    if new in ps:
        return ps.index(new)
    key = slide_id(new)
    candidates = slide_groups(ps).get(key, []) if key else range(len(ps))
    best, j = max(((similarity(toks(new), toks(ps[x]), 0.5), x) for x in candidates), default=(0, None))
    return j if best else None

def revert_change(ps, before, old, new):
    """ps with one block change undone; before is the version the change was made on. None on conflict."""
    ps = list(ps)
    if new is None:
        if old in ps:
            return ps
        i = before.index(old)
        anchor = next((ps.index(b) + 1 for b in reversed(before[:i]) if b in ps), 0)
        return ps[:anchor] + [old] + ps[anchor:]
    j = locate(ps, new)
    if j is not None and ps[j] == new:
        return ps[:j] + ([] if old is None else [old]) + ps[j + 1:]
    merged = unpatch(old, new, ps[j]) if j is not None and old is not None else None
    return None if merged is None else ps[:j] + [merged] + ps[j + 1:]

def restore_change(f, vs, B, review, me, uid):
    """Put the agent's version of one decided change back: a rejection is re-applied, an approval just becomes undecided."""
    c = next((c for c in pending_changes(vs, B, review, me, decided=True) if c["id"] == uid and c["decision"] and not c["finished"]), None)
    if c is None:
        return False, "That change is not waiting in the list any more. Reload to see the current list."
    if c["decision"] == "rejected":
        ps = revert_change(paras(vs[-1]["text"]), B[c["v"]]["ps"], c["new"], c["old"])
        if ps is None:
            return False, "This block was edited again since you discarded it. Edit it directly in the Deck tab."
        text = join(ps)
        if not write_atomic(f, text, vs[-1]["text"]):
            return False, DISK_CHANGED
        add_version(f, text, me, f"restored a change by {c['author']} from v{c['v']}")
    del review["decisions"][uid]
    store(f, "review.json", review)
    return True, ""

def change_op(f, op, data, me):
    """Approve (ids) or reject (one id) changes by others. A rejection is saved as the user's version."""
    with lock(f):
        vs = sync_disk(f)
        review = load(f, "review.json", {"from": len(vs) - 1, "decisions": {}})
        B = build(vs)
        ids = data.get("ids") or [data.get("id")]
        if op == "restore":
            return restore_change(f, vs, B, review, me, ids[0])
        pending = {c["id"]: c for c in pending_changes(vs, B, review, me)}
        if any(i not in pending for i in ids):
            return False, "That change is no longer pending. Reload to see the current list."
        if op == "reject":
            c = pending[ids[0]]
            ps = revert_change(paras(vs[-1]["text"]), B[c["v"] - 1]["ps"], c["old"], c["new"])
            if ps is None:
                return False, "This block was edited again since that change. Edit it directly in the Deck tab."
            text = join(ps)
            if not write_atomic(f, text, vs[-1]["text"]):
                return False, DISK_CHANGED
            add_version(f, text, me, f"rejected a change by {c['author']} from v{c['v']}" + (f" on slide {c['slide']}" if c["slide"] else ""))
        elif op != "approve":
            return False, "Unknown action"
        for i in ids:
            review["decisions"][i] = {"decision": "approved" if op == "approve" else "rejected", "by": me, "ts": now()}
        store(f, "review.json", review)
    return True, ""

# ---------- proposed slides (outside the deck until the user approves) ----------
def with_key(block, key):
    head = re.match(r"^\s*<(?:div|section)\b[^>]*>", block, re.I)[0]
    if SLIDE_ATTR.search(head):
        new = re.sub(r"""(\sdata-(?:slide|s)=)(?:"[\w-]+"|'[\w-]+')""", lambda m: f'{m[1]}"{key}"', head, count=1)
    else:
        new = head[:-1] + f' data-s="{key}">'
    return new + block[len(head):]

def propose(f, html, page, mode, author, note):
    blocks = [b.rstrip() for b in paras(html)]
    if not blocks or not all(re.match(r"^\s*<(?:div|section)\b", b, re.I) for b in blocks):
        sys.exit("the proposed slide must be one or more <div> or <section> blocks separated by blank lines")
    with lock(f):
        vs = sync_disk(f)
        parts = paras(vs[-1]["text"])
        groups = slide_groups(parts)
        order = list(groups)
        if not order:
            sys.exit("this document has no slides (blocks with data-s or data-slide)")
        if not 1 <= page <= len(order) + (mode == "insert"):
            sys.exit(f"page must be 1 to {len(order) + (mode == 'insert')} for {mode}")
        anchor = order[page - 1] if mode == "replace" else (order[page - 2] if page > 1 else None)
        ps = load(f, "proposed.json", [])
        pid = f"P{1 + max([int(p['id'][1:]) for p in ps] or [0])}"
        ps.append({"id": pid, "page": page, "mode": mode, "anchor": anchor, "author": author, "ts": now(),
                   "note": note, "blocks": blocks, "status": "pending",
                   "replaces": [parts[i] for i in groups[anchor]] if mode == "replace" else None})
        store(f, "proposed.json", ps)
    return pid

def slide_edits(old, new):
    """Blocks of the slide that differ from old (page numbers aside), as 'block N: "snippet"'."""
    plain = lambda blocks: [PAGE_NUMBER.sub(r"\1\2", b) for b in blocks]
    snip = lambda b: " ".join(re.sub(r"<[^>]+>", " ", b).split())[:60]
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, plain(old), plain(new), autojunk=False).get_opcodes():
        if tag != "equal":
            out += [f'block {j + 1}: "{snip(new[j])}"' for j in range(j1, j2)] or [f'removed: "{snip(old[i])}"' for i in range(i1, i2)]
    return out

def proposal_op(f, op, data, me):
    with lock(f):
        ps = load(f, "proposed.json", [])
        p = next((p for p in ps if p["id"] == data.get("id") and p["status"] == "pending"), None)
        if p is None:
            return False, "This proposed slide is no longer pending"
        if op == "edit":
            i, blocks = data.get("i"), p["blocks"]
            if type(i) is not int or not 0 <= i < len(blocks) or norm_ps(data.get("old")) != norm_ps(blocks[i]):
                return False, "This proposed slide changed in another tab. Reload and try again."
            p.setdefault("original", list(blocks))
            blocks[i:i + 1] = norm_ps(data.get("new"))
        elif op == "reject":
            p.update(status="rejected", decided_by=me, decided_ts=now())
        elif op == "approve":
            if not p["blocks"]:
                return False, "This proposed slide is empty"
            vs = sync_disk(f)
            parts = paras(vs[-1]["text"])
            groups = slide_groups(parts)
            error = deck_error(parts, groups)
            if error:
                return False, error
            order = list(groups)
            slides = {k: [parts[i] for i in indices] for k, indices in groups.items()}
            if p["mode"] == "replace":
                key = p["anchor"]
                if key not in groups:
                    return False, "The slide it would replace is no longer in the deck"
                edits = slide_edits(p["replaces"], slides[key]) if p.get("replaces") else []
                if edits and not data.get("force"):
                    return False, "This slide changed after the proposal was made: " + "; ".join(edits) + ". Approve anyway and drop those changes?", True
            else:
                used = {m[1] or m[2] for v in vs for m in SLIDE_ATTR.finditer(v["text"])}
                own = slide_id(p["blocks"][0])
                numbers = [int(k) for k in used if k.isdigit()]
                key = own if own and own not in used else (str(max(numbers) + 1) if numbers else p["id"].lower())
                at = order.index(p["anchor"]) + 1 if p["anchor"] in groups else (0 if p["anchor"] is None else min(p["page"] - 1, len(order)))
                earlier = {q.get("slide") for q in ps if q["status"] == "approved" and q["mode"] == "insert"
                           and q["anchor"] == p["anchor"] and int(q["id"][1:]) < int(p["id"][1:])}
                while at < len(order) and order[at] in earlier:
                    at += 1
                order.insert(at, key)
            slides[key] = [with_key(b, key) for b in p["blocks"]]
            text = write_slides(f, parts, groups, slides, order, vs[-1]["text"])
            if text is None:
                return False, DISK_CHANGED
            page = order.index(key) + 1
            add_version(f, text, me, f"approved proposed slide {p['id']} by {p['author']} as page {page}")
            p.update(status="approved", decided_by=me, decided_ts=now(), slide=key, approved_page=page)
            cs = load(f, "comments.json", [])
            for c in cs:
                if c.get("proposal") == p["id"]:
                    del c["proposal"]
                    if re.match(r"^\s*<(?:div|section)\b", c.get("para", ""), re.I):
                        c["para"] = with_key(c["para"], key)
            store(f, "comments.json", cs)
        else:
            return False, "Unknown action"
        store(f, "proposed.json", ps)
    return True, ""

def load_comments(f, owner="You"):
    return load(f, "comments.json", [])


def comment_op(f, op, data, author, owner="You"):
    if op not in ("add", "edit", "delete", "resolve", "reply", "edit_reply", "delete_reply"):
        return None
    with lock(f):
        cs = load_comments(f, owner)
        writer = data.get("author", author)
        draft = data.get("draft")
        if op == "add":
            c = next((c for c in cs if draft and c.get("draft") == draft and c["author"] == writer), None)
        else:
            c = next((c for c in cs if c["id"] == data.get("id")), None)
            if c is None:
                return None
        note = (c.get("kind") if c else data.get("kind")) == "note"
        if op in ("add", "edit", "reply", "edit_reply"):
            limit, label = (NOTE_LIMIT, "note") if note else (COMMENT_LIMIT, "comment")
            text = data.get("text")
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"Enter a {label} before saving.")
            if len(text.encode("utf-16-le")) > 2 * limit:
                raise ValueError(f"A {label} can contain up to {limit:,} characters.")
        reply = None
        if op == "add":
            if c is None:
                nid = 1 + max([int(c["id"][1:]) for c in cs] or [0])
                c = {"id": f"C{nid}", "author": writer, "ts": now(),
                     "quote": data.get("quote", ""), "para": data.get("para", ""),
                     "text": text, "resolved": False, "replies": []}
                for field in ("proposal", "draft"):
                    if data.get(field):
                        c[field] = data[field]
                if note:
                    c["kind"] = "note"
                cs.append(c)
            elif c["text"] != text:
                c.update(text=text, edited=now())
        elif op == "edit":
            if c["text"] != text:
                c.update(text=text, edited=now())
        elif op == "delete":
            cs.remove(c)
        elif op == "resolve":
            c.update(resolved=bool(data.get("resolved", True)), resolution="manual")
        else:
            replies = c["replies"]
            if op == "reply":
                reply = next((r for r in replies if draft and r.get("draft") == draft and r["author"] == writer), None)
                reply_author = writer
            else:
                k = data.get("k")
                if not isinstance(k, int) or not 0 <= k < len(replies):
                    return None
                reply = replies[k]
                reply_author = reply["author"]
            if op == "delete_reply":
                replies.pop(k)
            else:
                if reply is None:
                    reply = {"author": writer, "ts": now(), "text": text}
                    if data.get("agent"):
                        reply["agent"] = True
                        reply["addressed"] = bool(data.get("addressed"))
                    if draft:
                        reply["draft"] = draft
                    replies.append(reply)
                else:
                    reply["text"] = text
        store(f, "comments.json", cs)
    return {"id": c["id"], "last_saved": now(), "comment": None if op == "delete" else c, "reply": reply if op in ("reply", "edit_reply") else None}


COMMENT_FIELDS = ("id", "author", "ts", "quote", "para", "text", "resolved", "resolution", "replies", "kind", "proposal", "draft", "edited")
PATCH_FIELDS = ("resolved", "resolution", "text", "edited")

def comment_patch(f, data):
    """Undo and redo of one page action. Each op changes only what the action changed, so replies and edits that
    arrived since stay: set (fields), reply_remove / reply_insert / reply_text (a reply is found by its ts),
    restore (a deleted comment comes back), remove (an added comment goes away)."""
    cid, op = data.get("id"), data.get("op")
    with lock(f):
        cs = load(f, "comments.json", [])
        c = next((c for c in cs if c["id"] == cid), None)
        if op == "restore":
            new = {k: v for k, v in (data.get("comment") or {}).items() if k in COMMENT_FIELDS}
            if c is not None:
                raise ValueError("That comment already exists.")
            if new.get("id") != cid or not isinstance(new.get("text"), str) or not isinstance(new.get("replies"), list):
                raise ValueError("Not a comment.")
            cs.append(new); cs.sort(key=lambda x: int(x["id"][1:])); c = new
        elif c is None:
            if op != "remove":
                raise ValueError("That comment is gone.")
        elif op == "remove":
            if data.get("guard") and c["replies"]:
                raise ValueError("Not undone: this comment has replies now.")
            cs.remove(c)
        elif op == "set":
            for k, v in (data.get("fields") or {}).items():
                if k not in PATCH_FIELDS:
                    raise ValueError("Not a comment field.")
                if v is None:
                    c.pop(k, None)
                else:
                    c[k] = v
        else:
            replies = c["replies"]
            at = next((i for i, r in enumerate(replies) if r["ts"] == data.get("ts")), None)
            if op == "reply_remove" and at is not None:
                if at != len(replies) - 1:
                    raise ValueError("Not undone: there are later replies in this thread.")
                replies.pop(at)
            elif op == "reply_insert" and at is None:
                r = data.get("reply") or {}
                if not isinstance(r.get("text"), str) or "ts" not in r:
                    raise ValueError("Not a reply.")
                replies.insert(min(max(int(data.get("k", len(replies))), 0), len(replies)), {k: r[k] for k in ("author", "ts", "text", "agent", "addressed") if k in r})
            elif op == "reply_text" and at is not None:
                replies[at]["text"] = data.get("text", "")
            elif op not in ("reply_remove", "reply_insert", "reply_text"):
                raise ValueError("Unknown undo operation.")
        store(f, "comments.json", cs)
    return {"id": cid, "last_saved": now()}

# ---------- server ----------
# ---------- images: the page gets a URL per inline image, the file keeps the image ----------
def image_urls(text, images):
    """text with each inline base64 image replaced by /collab-img/<hash>, remembered in images."""
    def url(m):
        h = hashlib.sha1(m[0].encode()).hexdigest()[:16]
        images[h] = m[0]
        return "/collab-img/" + h
    return IMAGE.sub(url, text)

def with_image_urls(obj, images, seen):
    """obj (a reply to the page) with image_urls applied to every string; seen caches repeated strings."""
    if isinstance(obj, str):
        if "data:image" not in obj:
            return obj
        if obj not in seen:
            seen[obj] = image_urls(obj, images)
        return seen[obj]
    if isinstance(obj, list):
        return [with_image_urls(x, images, seen) for x in obj]
    if isinstance(obj, dict):
        return {k: with_image_urls(v, images, seen) for k, v in obj.items()}
    return obj

def find_image(f, h, images):
    """The inline image behind /collab-img/<h>, looked up in the history if this server has not sent it."""
    if h not in images:
        for text in [v["text"] for v in load(f, "versions.json", [])] + [b for p in load(f, "proposed.json", []) for b in p["blocks"]]:
            image_urls(text, images)
    return images.get(h)

def inline_images(obj, f, images):
    """obj from the page with every /collab-img/ URL turned back into its exact inline image."""
    if isinstance(obj, str):
        def image(m):
            uri = find_image(f, m[1], images)
            if uri is None:
                raise ValueError("An image in this block is no longer in the history. Reload the page.")
            return uri
        return IMAGE_URL.sub(image, obj)
    if isinstance(obj, list):
        return [inline_images(x, f, images) for x in obj]
    if isinstance(obj, dict):
        return {k: inline_images(v, f, images) for k, v in obj.items()}
    return obj

def serve(f, port, open_browser, timeout, me):
    last = {"t": now()}
    images = {}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *x):
            pass
        def send(self, code, obj, ctype="application/json; charset=utf-8", cache="no-store"):
            b = obj if isinstance(obj, bytes) else (obj if isinstance(obj, str) else json.dumps(with_image_urls(obj, images, {}), ensure_ascii=False)).encode()
            self.send_response(code)
            if ctype.startswith(("application/json", "text/javascript")) and len(b) > 65536 and "gzip" in self.headers.get("Accept-Encoding", ""):
                b = gzip.compress(b, 1)
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", cache)
            self.end_headers()
            try:
                self.wfile.write(b)
            except (BrokenPipeError, ConnectionResetError):
                pass  # the tab closed or reloaded before the reply arrived
        def host_ok(self):
            port = self.server.server_address[1]
            if self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}"):
                return True
            self.send(403, {"ok": False, "error": "unknown host"})
            return False
        def do_GET(self):
            if not self.host_ok():
                return
            last["t"] = now()
            if self.path == "/note-editor.js":
                return self.send(200, ASSET.with_name("note-editor.js").read_bytes(), "text/javascript; charset=utf-8")
            if self.path.startswith("/state"):
                q = dict(x.split("=", 1) for x in self.path.partition("?")[2].split("&") if "=" in x)
                if q.get("rev") and q["rev"] == rev(f):
                    return self.send(200, {"same": True, "last_saved": f.stat().st_mtime})
                base = int(q["base"]) if re.fullmatch(r"-?[0-9]+", q.get("base", "")) else None
                st = state(f, base, me)
                st["me"] = me
                st["last_saved"] = f.stat().st_mtime
                return self.send(200, st)
            if self.path.startswith("/version-text"):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                v = q.get("v", [""])[0]
                if v != "current" and not re.fullmatch(r"[0-9]+", v):
                    return self.send(400, {"ok": False, "error": "v must be a version number or current"})
                vs = load(f, "versions.json", [])
                text = f.read_text() if v == "current" else vs[int(v)]["text"] if re.fullmatch(r"[0-9]+", v) and int(v) < len(vs) else None
                if text is not None and "slide" in q:
                    text = slide_text(text, q["slide"][0])
                elif text is not None and "clean" in q and f.suffix.lower() in (".html", ".htm"):
                    text = slide_text(text, "")
                return self.send(404, {"ok": False}) if text is None else self.send(200, text.encode(), "text/plain; charset=utf-8")
            if self.path.startswith("/doc-file/"):
                rel = urllib.parse.unquote(self.path[len("/doc-file/"):].split("?")[0])
                try:
                    p = (f.parent / rel).resolve()
                except ValueError:
                    return self.send(400, {"ok": False, "error": "Not a file name."})
                ctype = IMAGE_TYPES.get(p.suffix.lower())
                if not ctype or f.parent.resolve() not in p.parents or not p.is_file():
                    return self.send(404, {"ok": False})
                return self.send(200, p.read_bytes(), ctype, "no-cache")
            m = IMAGE_URL.fullmatch(self.path)
            if m:
                uri = find_image(f, m[1], images)
                if uri is None:
                    return self.send(404, {"ok": False})
                return self.send(200, base64.b64decode(uri.split(",", 1)[1]), IMAGE.match(uri)[1], "public, max-age=31536000, immutable")
            self.send(200, ASSET.read_text(), "text/html; charset=utf-8")
        def do_POST(self):
            if not self.host_ok():
                return
            last["t"] = now()
            origin = self.headers.get("Origin")
            if origin and origin != f'http://{self.headers.get("Host")}':
                return self.send(403, {"ok": False, "error": "request from another site"})
            if not self.headers.get("Content-Type", "").startswith("application/json"):
                return self.send(415, {"ok": False, "error": "expected JSON"})
            length = self.headers.get("Content-Length", "")
            if not re.fullmatch(r"[0-9]+", length):
                return self.send(411, {"ok": False, "error": "Content-Length required"})
            if int(length) > MAX_BODY:
                return self.send(413, {"ok": False, "error": "request too large"})
            try:
                payload = json.loads(self.rfile.read(int(length)) or b"{}")
                if self.path.startswith("/comment/"):
                    # Comment and note bodies are literal text. Only the HTML anchor is hydrated.
                    d = dict(payload)
                    if "para" in d:
                        d["para"] = inline_images(d["para"], f, images)
                    if isinstance(d.get("comment"), dict) and "para" in d["comment"]:
                        d["comment"] = {**d["comment"], "para": inline_images(d["comment"]["para"], f, images)}
                else:
                    d = inline_images(payload, f, images)
                self.update_document(d)
            except ValueError as error:
                return self.send(400, {"ok": False, "error": str(error)})
            except OSError as error:
                print(f"Save failed for {f}: {error}", file=sys.stderr, flush=True)
                return self.send(503, {"ok": False, "error": f"Could not write to disk: {error.strerror or error}"})
        def update_document(self, d):
            if self.path == "/presence":
                blocks = [{"i": b.get("i"), "text": b.get("text", ""), "until": now() + min(float(b.get("ttl", 0)), PRESENCE_SECONDS * 1000) / 1000} for b in d.get("blocks", [])]
                store(f, "presence.json", {"blocks": blocks})
                return self.send(200, {"ok": True})
            if self.path == "/edit":
                ok, err, stored, note = edit_para(f, d.get("i"), d.get("old", ""), d.get("new", ""), me, d.get("insert_after"))
                return self.send(200 if ok else 409, {"ok": ok, "error": err, "stored": stored, "note": note, "last_saved": f.stat().st_mtime})
            if self.path == "/slide" and f.suffix.lower() in (".html", ".htm"):
                ok, err = slide_op(f, d, me)
                return self.send(200 if ok else 409, {"ok": ok, "error": err, "last_saved": f.stat().st_mtime})
            if self.path == "/undo":
                ok, err, note = undo_op(f, d, me)
                return self.send(200 if ok else 409, {"ok": ok, "error": err, "note": note, "last_saved": f.stat().st_mtime})
            if self.path.startswith(("/proposal/", "/change/")):
                handler = proposal_op if self.path.startswith("/proposal/") else change_op
                ok, err, *ask = handler(f, self.path.rsplit("/", 1)[1], d, me)
                return self.send(200 if ok else 409, {"ok": ok, "error": err, "confirm": bool(ask), "last_saved": f.stat().st_mtime})
            if self.path.startswith("/comment/"):
                op = self.path.rsplit("/", 1)[1]
                result = comment_patch(f, d) if op == "patch" else comment_op(f, op, d, me, me)
                return self.send(200 if result else 404, {"ok": bool(result), **(result or {})})
            self.send(404, {"ok": False})

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), H)
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(json.dumps({"event": "ready", "url": url}), flush=True)
    if open_browser:
        webbrowser.open(url)
    def reaper():
        while now() - last["t"] < timeout * 60:
            time.sleep(15)
        srv.shutdown()
    threading.Thread(target=reaper, daemon=True).start()
    srv.serve_forever()
    print(json.dumps({"event": "closed"}), flush=True)

TABLE_RULE = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")

def table_cells(line):
    line = line.strip()
    line = line[1:] if line.startswith("|") else line
    line = line[:-1] if line.endswith("|") and not line.endswith("\\|") else line
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]

def parse_table(block):
    """A GitHub-style Markdown table block as {"header": [...], "align": [left|right|center|None, ...], "rows": [[...], ...]},
    or None when the block is not one (a header line, a rule line of dashes, then rows)."""
    lines = block.strip("\n").split("\n")
    if len(lines) < 2 or "|" not in lines[0] or not TABLE_RULE.match(lines[1]) or "-" not in lines[1]:
        return None
    header, rule = table_cells(lines[0]), table_cells(lines[1])
    if len(header) != len(rule):
        return None
    align = [("center" if c.startswith(":") and c.endswith(":") else "left" if c.startswith(":") else "right" if c.endswith(":") else None) for c in rule]
    rows = [(table_cells(l) + [""] * len(header))[:len(header)] for l in lines[2:] if l.strip()]
    return {"header": header, "align": align, "rows": rows}

# ---------- ingest: any HTML page, deck or document becomes blank-line blocks the editor can open ----------
BLOCK_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "ul", "ol", "dl", "table", "figure", "pre", "blockquote", "hr", "details",
              "form", "fieldset", "address", "img", "picture", "svg", "math", "canvas", "video", "audio", "iframe"}
CONTAINER_TAGS = {"div", "section", "article", "main", "header", "footer", "aside", "nav", "center"}
ASSET_TAGS = {"style", "script", "link", "meta", "title", "base", "template"}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
CLOSE_RULES = {"li": ({"li"}, {"ul", "ol"}), "dt": ({"dt", "dd"}, {"dl"}), "dd": ({"dt", "dd"}, {"dl"}),
               "tr": ({"tr", "td", "th"}, {"table"}), "td": ({"td", "th"}, {"tr", "table"}), "th": ({"td", "th"}, {"tr", "table"}),
               "thead": ({"thead", "tbody", "tfoot", "tr", "td", "th"}, {"table"}), "tbody": ({"thead", "tbody", "tfoot", "tr", "td", "th"}, {"table"})}
BODY_ONLY = re.compile(r"^(margin|padding|max-width|min-width|width|height|min-height|display|position|overflow|background|grid|flex|border|box-sizing)", re.I)
INGEST_MARK = "data-collab-source"
SLIDE_PX = (1280, 720)

class Node:
    def __init__(self, tag, attrs, start, open_end):
        self.tag, self.attrs, self.start, self.open_end = tag, attrs, start, open_end
        self.close_start, self.end, self.kids = None, None, []
    def classes(self):
        return (self.attrs.get("class") or "").split()

class Tree(html.parser.HTMLParser):
    """The element tree of a page with the source offset of every tag, so blocks are exact slices of the file."""
    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.text = text
        self.lines = [0] + [m.end() for m in re.finditer("\n", text)]
        self.root = Node("#root", {}, 0, 0)
        self.stack = [self.root]
        self.feed(text)
        self.close()
        self.pop_to(1, len(text))
        self.root.end = len(text)
    def at(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col
    def pop_to(self, i, at):
        for n in self.stack[i:]:
            n.end = at
        del self.stack[i:]
    def implied(self, tag, at):
        if self.stack[-1].tag == "p" and (tag in BLOCK_TAGS or tag in CONTAINER_TAGS or tag == "li"):
            self.pop_to(len(self.stack) - 1, at)
        if tag == "body":
            for i, n in enumerate(self.stack):
                if n.tag == "head":
                    self.pop_to(i, at)
                    break
        if tag in CLOSE_RULES:
            closes, stops = CLOSE_RULES[tag]
            lowest = None
            for i in range(len(self.stack) - 1, 0, -1):
                if self.stack[i].tag in stops:
                    break
                if self.stack[i].tag in closes:
                    lowest = i
            if lowest is not None:
                self.pop_to(lowest, at)
    def add(self, tag, attrs, void):
        at = self.at()
        self.implied(tag, at)
        n = Node(tag, dict(attrs), at, at + len(self.get_starttag_text()))
        self.stack[-1].kids.append(n)
        if void or tag in VOID_TAGS:
            n.end = n.open_end
        else:
            self.stack.append(n)
    def handle_starttag(self, tag, attrs):
        self.add(tag, attrs, False)
    def handle_startendtag(self, tag, attrs):
        self.add(tag, attrs, True)
    def handle_endtag(self, tag):
        at = self.at()
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                node = self.stack[i]
                self.pop_to(i, at)
                node.close_start, node.end = at, self.text.index(">", at) + 1
                return

def first_node(node, tag):
    if node.tag == tag:
        return node
    for kid in node.kids:
        found = first_node(kid, tag)
        if found:
            return found

def find_slides(root):
    """Slide elements, outermost first: data-slide marked, else class "slide", else reveal.js sections under .slides.
    Returns (slides, vertical wrappers to drop)."""
    def collect(node, test, found):
        for kid in node.kids:
            if test(kid):
                found.append(kid)
            else:
                collect(kid, test, found)
        return found
    marked = collect(root, lambda n: n.tag in ("div", "section") and ("data-slide" in n.attrs or "data-s" in n.attrs), [])
    if len(marked) > 1:
        return marked, set()
    classed = collect(root, lambda n: n.tag in ("div", "section") and "slide" in n.classes(), [])
    if len(classed) > 1:
        return classed, set()
    slides, dropped = [], set()
    def reveal(node):
        for kid in node.kids:
            if "slides" in kid.classes():
                for s in (k for k in kid.kids if k.tag == "section"):
                    inner = [k for k in s.kids if k.tag == "section"]
                    if inner:
                        slides.extend(inner)
                        dropped.add(s)
                    else:
                        slides.append(s)
            else:
                reveal(kid)
    reveal(root)
    return (slides, dropped) if len(slides) > 1 else ([], set())

def split_decls(body):
    return [d for d in re.split(r";(?![^()]*\))", body) if d.strip()]

def scope_css(css, pre, deck=False, size=SLIDE_PX):
    """The page's own CSS, kept but scoped to `pre` so it cannot restyle the editor. html/body rules keep only their text
    properties; the page's dark rules apply under the editor's dark theme (:root[data-theme=dark])."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    if deck:
        css = re.sub(r"(-?\d*\.?\d+)vw\b", lambda m: f"{float(m[1]) * size[0] / 100:g}px", css)
        css = re.sub(r"(-?\d*\.?\d+)vh\b", lambda m: f"{float(m[1]) * size[1] / 100:g}px", css)
    dark_pre = f":root[data-theme=dark] {pre}"
    out, i = [], 0
    while i < len(css):
        j = css.find("{", i)
        if j < 0:
            break
        depth, k = 1, j + 1
        while depth and k < len(css):
            depth += {"{": 1, "}": -1}.get(css[k], 0)
            k += 1
        sel, body = css[i:j].strip(), css[j + 1:k - 1]
        i = k
        if sel.startswith("@media"):
            if "prefers-color-scheme: dark" in sel:
                out.append(scope_css(body, pre, deck, size).replace(pre, dark_pre))
            elif "print" not in sel:
                inner = scope_css(body, pre, deck, size)
                if inner:
                    out.append(f"{sel}{{{inner}}}")
            continue
        if sel.startswith("@import"):
            continue
        if sel.startswith("@"):
            out.append(f"{sel}{{{body}}}")
            continue
        keep = []
        for one in (x.strip() for x in sel.split(",")):
            dark = re.match(r"(?:html|body|:root)?(?:\[data-theme=[\"']?dark[\"']?\]|\.dark)\s*", one)
            page = re.fullmatch(r"(html|body|html\s+body)", one)
            if dark:
                rest = one[dark.end():].strip()
                if deck:
                    rest = re.sub(r"^(?:section|div)?\.slide(?![\w-])", "", rest).strip()
                one = dark_pre + (" " + rest if rest else "")
            elif page:
                one = pre
            elif one == ":root":
                one = pre
            elif one == "*":
                if deck:
                    continue
                one = f"{pre} *"
            elif re.match(r"(html|body)\s*[ >]", one):
                one = f"{pre} " + re.sub(r"^(html|body)\s*>?\s*", "", one)
            elif deck and re.match(r"(?:section|div)?\.slide(?![\w-])", one):
                one = "section.slide" + re.sub(r"^(?:section|div)?\.slide", "", one)
            elif one.startswith(pre):
                pass
            else:
                one = f"{pre} {one}"
            keep.append((one, bool(page)))
        if not keep:
            continue
        if all(p for _, p in keep):
            body = ";".join(d for d in split_decls(body) if d.strip().startswith("--") or not BODY_ONLY.match(d.strip()))
        out.append(f"{','.join(s for s, _ in keep)}{{{body.strip()}}}")
    return "".join(out)

def design_size(css):
    """(width, height) in px of a deck's page: its @page size, else the width and height of its slide rule (or width and
    aspect-ratio); SLIDE_PX when the CSS names none."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    num = r"(\d+(?:\.\d+)?)"
    page = re.search(r"@page\s*\{[^}]*?size:\s*" + num + r"px\s+" + num + "px", css)
    if page:
        return float(page[1]), float(page[2])
    for slide_rule in (True, False):
        for sel, body in re.findall(r"([^{}@]+)\{([^{}]*)\}", css):
            if slide_rule != bool(re.search(r"\.slide(?![\w-])", sel)) or not re.search(r"\.slide|#deck|\.deck|\.stage|#stage", sel):
                continue
            w = re.search(r"(?:^|;)\s*width:\s*" + num + "px", body)
            h = re.search(r"(?:^|;)\s*height:\s*" + num + "px", body)
            ratio = re.search(r"aspect-ratio:\s*" + num + r"\s*/\s*" + num, body)
            if w and h:
                return float(w[1]), float(h[1])
            if w and ratio:
                return float(w[1]), round(float(w[1]) * float(ratio[2]) / float(ratio[1]), 2)
    return SLIDE_PX

def stylesheet_text(node, base, notes):
    href = node.attrs.get("href") or ""
    if "stylesheet" not in (node.attrs.get("rel") or "").lower():
        return ""
    local = (base / urllib.parse.unquote(href.split("?")[0])) if href and not re.match(r"([a-z]+:|//)", href) else None
    if local is not None and local.is_file():
        return local.read_text(errors="replace")
    notes.append(f"stylesheet not applied (not a local file): {href}")
    return ""

def tag_slide(open_tag, key):
    tag = re.sub(r"^<div\b", "<section", open_tag)
    if not re.search(r"\sdata-(?:slide|s)=", tag):
        tag = re.sub(r"^<(\w+)", lambda m: f'<{m[1]} data-slide="{key}"', tag, count=1)
    cls = re.search(r"""\sclass=(["'])(.*?)\1""", tag)
    if cls is None:
        return re.sub(r"^<(\w+)", lambda m: f'<{m[1]} class="slide"', tag, count=1)
    if "slide" not in cls[2].split():
        tag = tag[:cls.start(2)] + "slide " + cls[2] + tag[cls.end(2):]
    return tag

def squeeze(block):
    """A block may not hold a blank line (that is the block separator)."""
    return re.sub(r"\n[ \t]*(?:\n[ \t]*)+", "\n", block.strip())

TEXT_TAGS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "table", "blockquote", "figure"}

def viewer_chrome(node):
    """A deck's own viewer controls (arrows, replay, theme, exit): a body-level element named like controls that holds no text blocks.
    The editor does not show it; the slide show and export put it back."""
    named = re.search(r"control|toolbar|viewer|navbar|hud", (node.attrs.get("id") or "") + " " + (node.attrs.get("class") or ""), re.I)
    def has_text(n):
        return n.tag in TEXT_TAGS or any(has_text(k) for k in n.kids)
    return bool(named) and not has_text(node)

def html_blocks(src, base):
    """(text, info): src as blank-line separated blocks. One block per heading, paragraph, list, table, figure and so on;
    one block per slide; the page's styles, scripts and links go into one inert <template> in the first block, and its CSS,
    scoped, in a live <style>. The markup of every block is the file's own, byte for byte, except blank lines inside it."""
    tree = Tree(src)
    html_node, head, body = (first_node(tree.root, t) for t in ("html", "head", "body"))
    full = bool(html_node or head or body)
    slides, dropped = find_slides(body or html_node or tree.root)
    slide_ids = {}
    for n, s in enumerate(slides, 1):
        want = s.attrs.get("data-slide") or s.attrs.get("data-s") or ""
        key = want if re.fullmatch(r"[\w-]+", want) and want not in slide_ids.values() else f"s{n}"
        while key in slide_ids.values():
            key += "x"
        slide_ids[id(s)] = key
    keep_open = set()
    def mark(node, target):
        if node is target:
            return True
        hit = any([mark(k, target) for k in node.kids])
        if hit:
            keep_open.add(id(node))
        return hit
    for s in slides:
        mark(tree.root, s)
    out, assets, notes = [], [], []
    def content(node):
        pos, end = node.open_end, node.close_start if node.close_start is not None else node.end
        for kid in node.kids:
            if node.tag == "html" and kid.tag == "head":
                pos = kid.end
                continue
            yield ("text", pos, kid.start)
            yield ("el", kid)
            pos = kid.end
        yield ("text", pos, end)
    def walk(node):
        run = None
        def flush():
            nonlocal run
            if run and src[run[0]:run[1]].strip():
                out.append(squeeze(src[run[0]:run[1]]))
            run = None
        for item in content(node):
            if item[0] == "text":
                seg = src[item[1]:item[2]]
                if seg.strip():
                    run = [run[0] if run else item[1] + len(seg) - len(seg.lstrip()), item[2] - (len(seg) - len(seg.rstrip()))]
                continue
            kid = item[1]
            if (kid.tag in ASSET_TAGS or (len(slides) > 1 and node.tag == "body" and kid.tag in ("div", "nav") and id(kid) not in slide_ids and viewer_chrome(kid))) and full:
                flush()
                assets.append(kid)
            elif kid.tag in ASSET_TAGS:
                flush()
                out.append(squeeze(src[kid.start:kid.end]))
            elif id(kid) in slide_ids:
                flush()
                open_tag = tag_slide(src[kid.start:kid.open_end], slide_ids[id(kid)])
                rest = src[kid.open_end:kid.end]
                if kid.tag == "div" and kid.close_start is not None:
                    rest = rest[:kid.close_start - kid.open_end] + "</section>" + src[kid.close_start:kid.end].replace("</div>", "", 1)
                out.append(squeeze(open_tag + rest))
            elif kid in dropped or id(kid) in keep_open or (kid.tag in CONTAINER_TAGS and any(k.tag in BLOCK_TAGS or k.tag in CONTAINER_TAGS for k in kid.kids)):
                flush()
                if kid not in dropped:
                    out.append(src[kid.start:kid.open_end])
                walk(kid)
                if kid not in dropped and kid.close_start is not None:
                    out.append(squeeze(src[kid.close_start:kid.end]))
            elif kid.tag in BLOCK_TAGS or kid.tag in CONTAINER_TAGS:
                flush()
                out.append(squeeze(src[kid.start:kid.end]))
            else:
                run = [run[0] if run else kid.start, kid.end]
        flush()
    walk(body or html_node or tree.root)
    if not out:
        raise ValueError("no content found in the page")
    deck = len(slides) > 1
    if full:
        head_assets = list(head.kids) if head else []
        sheets = [src[n.open_end:n.close_start] for n in head_assets + assets if n.tag == "style" and n.close_start is not None]
        sheets += [stylesheet_text(n, base, notes) for n in head_assets + assets if n.tag == "link"]
        size = design_size("".join(s for s in sheets if s)) if deck else SLIDE_PX
        css = "".join(scope_css(s, "section.slide" if deck else "#doc .prose", deck, size) for s in sheets if s)
        if deck:
            shown = re.findall(r"section\.slide(?:\.(?:active|present|current))?\{[^}]*?display:\s*([a-z-]+)", css)
            display = next((d for d in reversed(shown) if d != "none"), "block")
            css = (f"section.slide{{--slide-w:{size[0]:g}px;--slide-h:{size[1]:g}px;position:relative;box-sizing:border-box;width:{size[0]:g}px;height:{size[1]:g}px;overflow:hidden}}" + css
                   + f"section.slide{{position:relative;inset:auto;transform:none;opacity:1;visibility:visible;display:{display};flex:none;margin:0;width:{size[0]:g}px;height:{size[1]:g}px}}"
                   + ("section.slide::after{content:none}" if "attr(data-n)" in css else ""))
        head_inner = squeeze(src[head.open_end:head.close_start if head.close_start is not None else head.end]) if head else ""
        first_tag = min([n.start for n in (html_node, head, body) if n] or [0])
        meta = {"data-doctype": src[:first_tag].strip(), "data-html": src[html_node.start + 5:html_node.open_end - 1].strip() if html_node else "",
                "data-body": src[body.start + 5:body.open_end - 1].strip() if body else ""}
        attrs = "".join(f' {k}="{html.escape(v, quote=True)}"' for k, v in meta.items())
        body_assets = "\n".join(squeeze(src[n.start:n.end]) for n in assets)
        head_block = (f"<style data-collab-scoped>{css}</style>\n<template {INGEST_MARK}=\"head\"{attrs}>{head_inner}</template>"
                      + (f"\n<template {INGEST_MARK}=\"body\">{body_assets}</template>" if body_assets else ""))
        out.insert(0, head_block)
    scripts = sum(1 for n in (head.kids if head else []) + assets if n.tag == "script")
    info = {"kind": "deck" if deck else "report", "slides": len(slides), "blocks": len(out), "scripts_kept_inert": scripts, "notes": notes}
    return join(out), info

def export_html(text):
    """A playable page from the editor's block form: the original doctype, <html>, <head> (styles and scripts) and <body>
    attributes stored in the first block, then every block as it stands. The same page the slide show is built from."""
    blocks = paras(text)
    m = re.search(rf'<template {INGEST_MARK}="head"([^>]*)>(.*?)</template>', blocks[0], re.S) if blocks else None
    if not m:
        return text
    attr = lambda n: html.unescape((re.search(rf'data-{n}="([^"]*)"', m[1]) or [None, ""])[1])
    extra = re.search(rf'<template {INGEST_MARK}="body">(.*?)</template>', blocks[0], re.S)
    return (f"{attr('doctype') or '<!doctype html>'}<html {attr('html')}><head>{m[2]}</head><body {attr('body')}>"
            + "\n\n".join(blocks[1:]) + "\n" + (extra[1] if extra else "") + "</body></html>\n")

def needs_ingest(f):
    """A fresh HTML file that is not yet in the editor's own block form. Files with a history, already converted files and
    fragments whose slides are all found by their data-slide marks are left exactly as they are."""
    if f.suffix.lower() not in (".html", ".htm") or load(f, "versions.json", []):
        return False
    text = f.read_text()
    if INGEST_MARK in text:
        return False
    if re.search(r"<(?:!doctype|html|head|body)\b", text, re.I):
        return True
    blocks = paras(text)
    marked = {m[1] or m[2] for m in SLIDE_ATTR.finditer(text)}
    if marked:
        return set(slide_groups(blocks)) != marked
    return len(paras(html_blocks(text, f.parent)[0])) > len(blocks)

def pandoc(*args):
    exe = shutil.which("pandoc")
    if not exe:
        sys.exit("pandoc is not installed, and Word files need it. Install it (macOS: brew install pandoc; Debian or Ubuntu: apt install pandoc; "
                 "other systems: https://pandoc.org/installing.html), or save the file as .md or .txt and serve that.")
    done = subprocess.run([exe, *map(str, args)], capture_output=True, text=True)
    if done.returncode:
        sys.exit("pandoc failed: " + done.stderr.strip())

def open_docx(f):
    """The Markdown file that stands in for a .docx: made once with pandoc next to it, then edited there."""
    md = f.with_suffix(".md")
    tag = sdir(md) / "source.json"
    if md.exists():
        if not tag.exists() or json.loads(tag.read_text()).get("source") != f.name:
            sys.exit(f"{md.name} already exists and was not made from {f.name}; move it, or serve it directly")
        return md
    pandoc(f, "-f", "docx", "-t", "gfm", "--wrap=none", f"--extract-media={f.stem}_media", "-o", md)
    if not md.read_text().strip():
        md.unlink()
        sys.exit(f"pandoc found no text in {f.name}")
    tag.write_text(json.dumps({"source": f.name}))
    return md

def export_docx(md, out, force):
    """Save the Markdown back to Word, with the styles of the original .docx it came from."""
    tag = sdir(md) / "source.json"
    source = md.parent / json.loads(tag.read_text())["source"] if tag.exists() else None
    if out.exists() and not force:
        sys.exit(f"{out} exists; give another --out or add --force to replace it")
    ref = ["--reference-doc", source] if source and source.exists() else []
    pandoc(md, "-f", "gfm", "-t", "docx", *ref, "-o", out)

def prepare(f):
    """Make f ready to serve: a Word file becomes Markdown, an ordinary HTML page becomes blocks. Returns (file, summary)."""
    if f.suffix.lower() == ".docx":
        return open_docx(f), {"kind": "docx", "markdown": f.with_suffix(".md").name}
    if needs_ingest(f):
        src = f.read_text()
        out, info = html_blocks(src, f.parent)
        original = sdir(f) / "original.html"
        if not original.exists():
            original.write_text(src)
        if out != src and not write_atomic(f, out, src):
            sys.exit(DISK_CHANGED)
        return f, info
    return f, {"kind": "as is"}

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True, metavar="COMMAND", title="commands")
    def cmd(name, summary):
        p = sp.add_parser(name, help=summary, description=summary)
        p.add_argument("file", help="the document (.md, .txt, .tex, .html, or .docx for serve)")
        return p
    p = cmd("serve", "open the editing page for a document (a report, a slide deck, Markdown, LaTeX, text, or Word)")
    p.add_argument("--port", type=int, default=0, help="port to listen on (default: any free port)")
    p.add_argument("--no-open", action="store_true", help="print the address and do not open a browser")
    p.add_argument("--timeout", type=float, default=240, help="stop after this many idle minutes (default 240)")
    p.add_argument("--me", default="You", help="your name on edits and comments (default: You)")
    p = cmd("convert", "turn an ordinary HTML report or slide deck into the block form the editor uses, as a new file")
    p.add_argument("--out", help="where to write the converted file (default: NAME.editable.html next to it)")
    p.add_argument("--force", action="store_true", help="replace OUT if it exists")
    p = cmd("export", "write the edited Markdown of a Word file back to .docx, or (with --html) a deck or report back to a playable page")
    p.add_argument("--html", metavar="OUT", help="for an HTML deck or report: write the original page (head, styles, scripts) with the current blocks to OUT")
    p.add_argument("--out", help="the .docx to write (default: the original name with .edited.docx)")
    p.add_argument("--force", action="store_true", help="replace OUT if it exists")
    p = cmd("init", "seed the history of a document from older copies")
    p.add_argument("--version", action="append", default=[], metavar="PATH:AUTHOR:NOTE", help="an older copy, oldest first; repeat for several")
    p.add_argument("--author", default="Claude", help="author of the file as it is now"); p.add_argument("--note", default="current file")
    p.add_argument("--force", action="store_true", help="replace an existing history")
    p = cmd("commit", "record the file on disk as a new version (for an agent that edited it directly)")
    p.add_argument("--author", required=True, help="who made the edit, for example Claude"); p.add_argument("--note", default="", help="what changed")
    p.add_argument("--base", type=int, help="the version your edit started from (see log)")
    p = cmd("comment", "add a comment on a quoted passage")
    p.add_argument("--author", required=True, help="who is commenting"); p.add_argument("--quote", default="", help="exact words in the document")
    p.add_argument("--text", required=True, help="the comment")
    p.add_argument("--kind", choices=("comment", "note"), default="comment")
    p = cmd("reply", "reply to a comment")
    p.add_argument("--id", required=True, help="comment id, for example C3")
    p.add_argument("--author", required=True, help="who is replying"); p.add_argument("--text", required=True, help="the reply")
    p.add_argument("--addressed", action="store_true", help="mark the comment as addressed by this reply (green check)")
    p = cmd("comments", "print the open comments as JSON")
    p.add_argument("--all", action="store_true", help="include closed comments")
    cmd("log", "list the versions of a document")
    p = cmd("pass-start", "agent pass: freeze the document, then edit .collab/<file>/pass/work.md")
    p.add_argument("--author", default="Claude", help="the agent's name")
    cmd("pass-refreeze", "agent pass: freeze the merged text again, to redo kept or deferred blocks")
    cmd("pass-diff", "agent pass: blocks the user changed since the freeze, and blocks open now")
    p = cmd("pass-apply", "agent pass: merge work.md per block; the user's changed or open blocks keep theirs")
    p.add_argument("--author", default="Claude", help="the agent's name")
    p = cmd("pass-finish", "agent pass: cut the next version from the merged text")
    p.add_argument("--note", default="", help="what the pass did")
    p = cmd("propose", "stage a slide outside the deck; it enters the deck only when approved in the page")
    p.add_argument("--page", type=int, required=True, help="slide position")
    p.add_argument("--mode", choices=("insert", "replace"), default="insert"); p.add_argument("--html", required=True, help="file holding the slide's HTML")
    p.add_argument("--author", default="Claude"); p.add_argument("--note", default="")
    a = ap.parse_args()
    f = Path(a.file).resolve()
    if a.cmd == "init":
        if load(f, "versions.json", []) and not a.force:
            sys.exit("history exists; use --force to replace it")
        store(f, "versions.json", [])
        for spec in a.version:
            path, author, note = (spec.split(":", 2) + ["", ""])[:3]
            add_version(f, Path(path).read_text(), author or "Base", note, ts=Path(path).stat().st_mtime)
        add_version(f, f.read_text(), a.author, a.note, ts=f.stat().st_mtime)
        print(json.dumps({"versions": len(load(f, "versions.json", []))}))
    elif a.cmd == "serve":
        f, info = prepare(f)
        if info["kind"] != "as is":
            print(json.dumps({"event": "prepared", "file": str(f), **info}), file=sys.stderr, flush=True)
        state(f, me=a.me)  # builds the blame cache before the first page load
        serve(f, a.port, not a.no_open, a.timeout, a.me)
    elif a.cmd == "convert":
        if f.suffix.lower() not in (".html", ".htm"):
            sys.exit("convert reads an .html file")
        out = Path(a.out).resolve() if a.out else f.with_name(f.stem + ".editable.html")
        if out.exists() and not a.force:
            sys.exit(f"{out} exists; give another --out or add --force to replace it")
        text, info = html_blocks(f.read_text(), f.parent)
        out.write_text(text)
        print(json.dumps({"out": str(out), **info}))
    elif a.cmd == "export" and a.html:
        out = Path(a.html).resolve()
        if out.exists() and not a.force:
            sys.exit(f"{out.name} exists; use --force to replace it")
        out.write_text(export_html(f.read_text()))
        print(json.dumps({"out": str(out)}))
    elif a.cmd == "export":
        tag = sdir(f) / "source.json"
        if not tag.exists():
            sys.exit("export is for a Markdown file made from a .docx by serve")
        source = json.loads(tag.read_text())["source"]
        out = Path(a.out).resolve() if a.out else f.with_name(Path(source).stem + ".edited.docx")
        export_docx(f, out, a.force)
        print(json.dumps({"out": str(out)}))
    elif a.cmd == "commit":
        with lock(f):
            error, vs = commit(f, a.author, a.note, a.base)
        if error:
            sys.exit(error)
        print(json.dumps({"latest": len(vs) - 1, "author": vs[-1]["author"]}))
    elif a.cmd == "comment":
        para = next((p for p in paras(f.read_text()) if a.quote and a.quote in p), "")
        if a.quote and not para:
            sys.exit("quote not found in the current file")
        try:
            comment_op(f, "add", {"author": a.author, "quote": a.quote, "para": para, "text": a.text, "kind": a.kind}, a.author)
        except ValueError as error:
            sys.exit(str(error))
        print("ok")
    elif a.cmd == "reply":
        try:
            if not comment_op(f, "reply", {"id": a.id, "author": a.author, "text": a.text, "agent": True, "addressed": a.addressed}, a.author):
                sys.exit("no such comment")
        except ValueError as error:
            sys.exit(str(error))
        print("ok")
    elif a.cmd == "comments":
        with lock(f):
            cs = load_comments(f)
        print(json.dumps([c for c in cs if a.all or not c["resolved"]], ensure_ascii=False, indent=1))
    elif a.cmd.startswith("pass-"):
        result, error = {"pass-start": lambda: pass_start(f, a.author), "pass-refreeze": lambda: pass_start(f, "", True),
                         "pass-diff": lambda: pass_diff(f), "pass-apply": lambda: pass_apply(f, a.author),
                         "pass-finish": lambda: pass_finish(f, a.note)}[a.cmd]()
        if error:
            sys.exit(error)
        print(json.dumps(result, ensure_ascii=False, indent=1))
    elif a.cmd == "propose":
        pid = propose(f, Path(a.html).read_text(), a.page, a.mode, a.author, a.note)
        print(json.dumps({"proposal": pid, "page": a.page, "mode": a.mode}))
    elif a.cmd == "log":
        for v in load(f, "versions.json", []):
            print(f'v{v["v"]}  {time.strftime("%Y-%m-%d %H:%M", time.localtime(v["ts"]))}  {v["author"]:<10} {v["note"]}')

if __name__ == "__main__":
    main()
