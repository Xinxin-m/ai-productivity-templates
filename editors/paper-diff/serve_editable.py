#!/usr/bin/env python3
"""Static file server that can also save the edits of an editable HTML page.


    python3 serve_editable.py [--port N] --root <folder that holds the page>

GET: serves files under ROOT exactly like `python3 -m http.server`, with no caching for *.edits.json.
GET <stem>.edits.json?rev=N answers 204 while the file is still at revision N (a tab polls this every 3 s).
PUT <dir>/<stem>.edits.json (only when <dir>/<stem>.html exists under ROOT, body JSON of at most 8 MB):
  - a paper-diff tab sends {"page", "rev", "t", "changes": {key: value or null}}: the items it changed since the
    revision it last saw, t being the time of its last local change. Per item the later change wins: an item whose
    last accepted change on disk is newer than t keeps the disk value (2026-12-02: a tab loaded at 16:40 and used
    the next morning erased the evening's review by saving its whole copy). The reply carries the merged document
    and its revision, which the tab takes as its new state.
  - a whole paper-diff document (a page built before 2026-12-02, or a browser copy) is merged the same way, item by
    item using the times inside the items; it adds and updates items, never removes one.
  - any other JSON replaces the file, as before.
The write is atomic (temp file + rename) and the previous version is kept as <stem>.edits.prev.json.
<stem>.edits.history.jsonl is append-only: every accepted change set with what it refused (the values for a tab's
changes, the keys for a whole document, whose older values are in earlier snapshots), plus a full
snapshot at most once a minute, so no edit is ever lost. Binds 127.0.0.1 only, answers 403 to a request whose Host or Origin is not
127.0.0.1:PORT or localhost:PORT (a web page on another site cannot write or read), and 415 to a write that is not application/json.
Without --port the server takes a free port and prints it.
"""
import argparse
import functools
import json
import os
import threading
import time
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

MAX_BODY = 8 * 1024 * 1024
DICTS = ("units", "done", "rejected", "reviewed", "applied")
_last_snap = {}
_lock = threading.Lock()


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def items(d):
    """A paper-diff document as {key: value}: '<dict>/<id>', 'comments/<id>' ({k, c}), 'archived/<id>|<reason>'."""
    out = {f"{f}/{k}": v for f in DICTS for k, v in (d.get(f) or {}).items()}
    for k, lst in (d.get("comments") or {}).items():
        for c in lst or []:
            out["comments/" + c["id"]] = {"k": k, "c": c}
    for a in d.get("archived") or []:
        out[f"archived/{a.get('id')}|{a.get('reason')}"] = a
    if d.get("rejectedMerged"):
        out["meta/rejectedMerged"] = d["rejectedMerged"]
    return out


def item_time(key, v):
    if not isinstance(v, dict):
        return ""
    kind = key.split("/", 1)[0]
    if kind == "comments":
        c = v.get("c") or {}
        return max([c.get("created") or "", c.get("updated") or "", c.get("resolved") or ""]
                   + [r.get("created") or "" for r in c.get("replies") or []])
    return v.get("updated") or v.get("at") or v.get("archived") or ""


def put_item(d, key, v):
    kind, ident = key.split("/", 1)
    if kind in DICTS:
        m = d.setdefault(kind, {})
        if v is None:
            m.pop(ident, None)
        else:
            m[ident] = v
    elif kind == "comments":
        cms = d.setdefault("comments", {})
        for k in list(cms):
            lst = cms[k]
            for i, c in enumerate(lst):
                if c.get("id") == ident:
                    if v is not None and v["k"] == k:
                        lst[i] = v["c"]
                        return
                    del lst[i]
                    break
            if not lst:
                del cms[k]
        if v is not None:
            cms.setdefault(v["k"], []).append(v["c"])
    elif kind == "archived":
        arc = [a for a in d.setdefault("archived", []) if f"{a.get('id')}|{a.get('reason')}" != ident]
        d["archived"] = arc + ([v] if v is not None else [])
    elif kind == "meta":
        if v is None:
            d.pop(ident, None)
        else:
            d[ident] = v


def merge(doc, body):
    """Merge a PUT body into the document on disk; returns (accepted {key: value}, refused {key: value})."""
    stamps = doc.setdefault("stamps", {})
    cur = items(doc)
    accepted, refused = {}, {}
    if "changes" in body:
        t = body.get("t") or now_iso()
        for key, v in body["changes"].items():
            if v == cur.get(key):
                continue
            if t >= max(stamps.get(key, ""), item_time(key, cur.get(key))):
                accepted[key] = (v, t)
            elif v != cur.get(key):
                refused[key] = v
    else:
        for key, v in items(body).items():
            old = cur.get(key)
            if v == old:
                continue
            vt = item_time(key, v)
            newer = vt > max(stamps.get(key, ""), item_time(key, old)) if old is not None or key in stamps else True
            if newer:
                accepted[key] = (v, vt or now_iso())
            else:
                refused[key] = v
    for key, (v, t) in accepted.items():
        put_item(doc, key, v)
        stamps[key] = t
    doc.setdefault("v", 2)
    doc.setdefault("page", body.get("page"))
    if accepted:
        doc["rev"] = doc.get("rev", 0) + 1
        doc["updated"] = max(doc.get("updated") or "", max(t for _, t in accepted.values()))
    return {k: v for k, (v, _) in accepted.items()}, refused


def is_paperdiff(d):
    return isinstance(d, dict) and ("changes" in d or isinstance(d.get("units"), dict))


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        if urlsplit(self.path).path.endswith(".edits.json"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _local(self):
        port = self.server.server_address[1]
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return False
        return self.headers.get("Origin") in (None, f"http://127.0.0.1:{port}", f"http://localhost:{port}")

    def _inside(self):
        root = Path(self.directory).resolve()
        f = Path(self.translate_path(urlsplit(self.path).path)).resolve()
        return f == root or root in f.parents

    def _reply(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        if not self._local():
            return self._reply(403, {"ok": False, "error": "Host or Origin is not local"})
        if not self._inside():
            return self._reply(404, {"ok": False})
        super().do_HEAD()

    def do_GET(self):
        if not self._local():
            return self._reply(403, {"ok": False, "error": "Host or Origin is not local"})
        if not self._inside():
            return self._reply(404, {"ok": False})
        u = urlsplit(self.path)
        rev = parse_qs(u.query).get("rev")
        if rev and u.path.endswith(".edits.json"):
            f = Path(self.translate_path(u.path))
            if f.exists() and str(json.loads(f.read_bytes()).get("rev", 0)) == rev[0]:
                self.send_response(204)
                self.end_headers()
                return
        super().do_GET()

    def do_POST(self):
        self.do_PUT()

    def content_length(self):
        try:
            return int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return -1

    def do_PUT(self):
        if not self._local():
            return self._reply(403, {"ok": False, "error": "Host or Origin is not local"})
        if not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
            return self._reply(415, {"ok": False, "error": "Content-Type must be application/json"})
        n = self.content_length()
        if n < 0:
            return self._reply(400, {"ok": False, "error": "bad Content-Length"})
        root = Path(self.directory).resolve()
        rel = unquote(urlsplit(self.path).path).lstrip("/")
        target = (root / rel).resolve()
        if root in target.parents and target.name.endswith(".presence.json") and self.command == "POST":
            try:
                keys = [str(k) for k in json.loads(self.rfile.read(min(n, 4096))).get("keys", [])][:20]
            except (ValueError, AttributeError):
                return self._reply(400, {"ok": False})
            if not target.with_name(target.name[: -len(".presence.json")] + ".html").exists():
                return self._reply(404, {"ok": False})
            tmp = target.with_name("." + target.name + ".tmp")
            tmp.write_text(json.dumps({"at": now_iso(), "keys": keys}))
            os.replace(tmp, target)
            return self._reply(200, {"ok": True})
        if root not in target.parents or not target.name.endswith(".edits.json"):
            return self._reply(403, {"ok": False, "error": "only <page>.edits.json under the served folder"})
        page = target.with_name(target.name[: -len(".edits.json")] + ".html")
        if not page.exists():
            return self._reply(404, {"ok": False, "error": f"no page {page.name} beside it"})
        if n <= 0 or n > MAX_BODY:
            return self._reply(413, {"ok": False, "error": "empty or too large"})
        raw = self.rfile.read(n)
        try:
            body = json.loads(raw)
        except ValueError:
            return self._reply(400, {"ok": False, "error": "body is not JSON"})
        if self.command == "POST" and not (isinstance(body, dict) and isinstance(body.get("changes"), dict)):
            return self._reply(400, {"ok": False, "error": "POST takes {changes}"})
        stem = target.name[: -len(".edits.json")]
        with _lock:
            prev = target.read_bytes() if target.exists() else None
            old = json.loads(prev) if prev else {}
            if is_paperdiff(body) and (not old or is_paperdiff(old)):
                doc = old
                accepted, refused = merge(doc, body)
                out = json.dumps(doc, ensure_ascii=False, indent=1).encode()
                whole = "changes" not in body
                log = {"saved": now_iso(), "rev": doc.get("rev", 0), "from": "whole document" if whole else "changes",
                       "changes": accepted, "refused": sorted(refused) if whole else refused} if accepted or refused else None
            else:
                doc, out, accepted, refused, log = body, raw, None, None, None
            if prev != out:
                if prev is not None:
                    target.with_name(stem + ".edits.prev.json").write_bytes(prev)
                tmp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
                tmp.write_bytes(out)
                os.replace(tmp, target)
            now = time.time()
            snap = prev != out and now - _last_snap.get(str(target), 0) >= 60
            if log or snap:
                with open(target.with_name(stem + ".edits.history.jsonl"), "a") as fh:
                    if log:
                        fh.write(json.dumps(log, ensure_ascii=False) + "\n")
                    if snap:
                        _last_snap[str(target)] = now
                        fh.write(json.dumps({"saved": now_iso(), "data": doc}, ensure_ascii=False) + "\n")
        res = {"ok": True, "path": str(target), "saved": now_iso()}
        if accepted is not None:
            res.update(rev=doc.get("rev", 0), doc=doc, refused=sorted(refused))
        return self._reply(200, res)

    def log_message(self, fmt, *args):
        if self.command == "PUT":
            super().log_message(fmt, *args)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=0, help="default: a free port")
    ap.add_argument("--root", default=".")
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), functools.partial(Handler, directory=a.root))
    print(f"serving {a.root} on http://127.0.0.1:{srv.server_address[1]}/ (PUT *.edits.json enabled)", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
