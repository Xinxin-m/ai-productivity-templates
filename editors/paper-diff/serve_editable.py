#!/usr/bin/env python3
"""Static file server that can also save the edits of an editable HTML page.

    python3 serve_editable.py [--port 8710] --root <folder that holds the page>

GET: serves files under ROOT exactly like `python3 -m http.server`, with no caching for *.edits.json.
PUT <dir>/<stem>.edits.json: writes the request body (JSON, at most 8 MB) to that file, but only when <dir>/<stem>.html
exists under ROOT. The write is atomic (temp file + rename). The previous version is kept as <stem>.edits.prev.json,
and a full snapshot is appended to <stem>.edits.history.jsonl at most once a minute, so no edit is ever lost.
Binds 127.0.0.1 only.
"""
import argparse
import functools
import json
import os
import time
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

MAX_BODY = 8 * 1024 * 1024
_last_snap = {}


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        if urlsplit(self.path).path.endswith(".edits.json"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _reply(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_PUT(self):
        root = Path(self.directory).resolve()
        rel = unquote(urlsplit(self.path).path).lstrip("/")
        target = (root / rel).resolve()
        if root not in target.parents or not target.name.endswith(".edits.json"):
            return self._reply(403, {"ok": False, "error": "only <page>.edits.json under the served folder"})
        page = target.with_name(target.name[: -len(".edits.json")] + ".html")
        if not page.exists():
            return self._reply(404, {"ok": False, "error": f"no page {page.name} beside it"})
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_BODY:
            return self._reply(413, {"ok": False, "error": "empty or too large"})
        raw = self.rfile.read(n)
        try:
            data = json.loads(raw)
        except ValueError:
            return self._reply(400, {"ok": False, "error": "body is not JSON"})
        stem = target.name[: -len(".edits.json")]
        if target.exists():
            prev = target.read_bytes()
            if prev == raw:
                return self._reply(200, {"ok": True, "path": str(target), "unchanged": True})
            target.with_name(stem + ".edits.prev.json").write_bytes(prev)
        tmp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
        tmp.write_bytes(raw)
        os.replace(tmp, target)
        now = time.time()
        if now - _last_snap.get(str(target), 0) >= 60:
            _last_snap[str(target)] = now
            with open(target.with_name(stem + ".edits.history.jsonl"), "a") as fh:
                fh.write(json.dumps({"saved": datetime.now(timezone.utc).isoformat(), "data": data},
                                    ensure_ascii=False) + "\n")
        return self._reply(200, {"ok": True, "path": str(target),
                                 "saved": datetime.now(timezone.utc).isoformat()})

    def log_message(self, fmt, *args):
        if self.command == "PUT":
            super().log_message(fmt, *args)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8710)
    ap.add_argument("--root", default=".")
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), functools.partial(Handler, directory=a.root))
    print(f"serving {a.root} on http://127.0.0.1:{a.port}/ (PUT *.edits.json enabled)", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
