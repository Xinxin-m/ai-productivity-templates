#!/usr/bin/env python3
"""Make an HTML report or slide deck editable in the browser.

  inject FILE [--definitions] [--glossary G]  add the editing layer (idempotent)
  strip FILE                                  remove the layer, byte for byte
  serve FILE [--port N]                       serve locally: text edits save into FILE,
                                              comments and highlights into <stem>.comments.json
  comments FILE                               list open comments with the text they quote
  reply FILE --id C3 --text "done: ..."       reply to a comment; a reply starting with "done" resolves it
  resolve FILE --id C3                        mark a comment resolved

Python 3.9+ standard library only.
"""
import argparse
import html
import json
import mimetypes
import os
import re
import sys
import tempfile
import threading
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

ASSETS = Path(__file__).resolve().parent.parent / 'assets'
START, END = '<!-- make-editable:start -->', '<!-- make-editable:end -->'
LAYER = re.compile(re.escape(START) + '.*?' + re.escape(END), re.S)
TEXT_LIMIT = 4000
DONE = re.compile(r'done\b', re.I)


# ---------- file bytes ----------

def read_html(path):
    return Path(path).read_bytes().decode('utf-8', 'surrogateescape')


def write_atomic(path, text):
    """Write next to the target, then rename into place, so a crash never leaves a half-written file."""
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix='.' + path.name + '.', suffix='.partial', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(text.encode('utf-8', 'surrogateescape'))
        os.chmod(tmp, path.stat().st_mode & 0o777 if path.exists() else 0o644)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def load_glossary(path):
    """glossary.json is {"term": "definition", ...} or [{"term": ..., "definition": ...}, ...]."""
    data = json.loads(Path(path).read_text('utf-8'))
    pairs = data.items() if isinstance(data, dict) else ((d.get('term'), d.get('definition')) for d in data)
    glossary = {}
    for term, definition in pairs:
        if not (isinstance(term, str) and isinstance(definition, str) and term.strip() and definition.strip()):
            raise ValueError(f'{path}: every entry needs a non-empty term and definition, got {term!r}')
        glossary[term.strip()] = definition.strip()
    return glossary


def layer(definitions=False, glossary=None):
    css = (ASSETS / 'editable.css').read_text('utf-8')
    js = (ASSETS / 'md-input.js').read_text('utf-8') + (ASSETS / 'editable.js').read_text('utf-8')
    for name, code in (('editable.css', css), ('md-input.js and editable.js', js)):
        if re.search(r'</(script|style)|make-editable:end', code, re.I):
            raise ValueError(f'{name} must not contain a closing script or style tag or the end marker')
    config = html.escape(json.dumps({'definitions': definitions, 'glossary': glossary or {}}, ensure_ascii=False))
    return (f'{START}<style id="me-style">\n{css}</style>'
            f'<script id="me-script" data-config="{config}">\n{js}</script>{END}')


def insert_at(source):
    """End of <head>, so the layer never becomes a child of <body> and :last-child rules keep matching."""
    low = source.lower()
    for marker in ('</head', '<body'):
        i = low.find(marker)
        if i >= 0:
            return i
    doctype = re.match(r'\s*<!doctype[^>]*>', source, re.I)
    return doctype.end() if doctype else 0


def inject_text(source, block):
    if START in source:
        if not LAYER.search(source):
            raise ValueError('found the start marker but not the end marker; remove the partial layer by hand')
        return LAYER.sub(lambda _: block, source, count=1)
    i = insert_at(source)
    return source[:i] + block + source[i:]


def strip_text(source):
    return LAYER.sub('', source, count=1)


# ---------- locating an edited block in the source ----------

VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
RAW = {'script', 'style', 'template', 'textarea', 'title', 'noscript'}
P_CLOSERS = {'address', 'article', 'aside', 'blockquote', 'details', 'div', 'dl', 'fieldset', 'figcaption', 'figure',
             'footer', 'form', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'header', 'hr', 'li', 'main', 'menu', 'nav', 'ol',
             'p', 'pre', 'section', 'table', 'ul', 'dd', 'dt', 'summary'}
P_SCOPE = {'button', 'td', 'th', 'table', 'caption', 'html', 'template', 'object', 'svg', 'math'}
IMPLIED = {  # start tag -> (open elements it closes, elements that stop the search)
    'li': ({'li'}, {'ul', 'ol', 'menu'}),
    'dt': ({'dt', 'dd'}, {'dl'}), 'dd': ({'dt', 'dd'}, {'dl'}),
    'td': ({'td', 'th'}, {'tr', 'table'}), 'th': ({'td', 'th'}, {'tr', 'table'}),
    'tr': ({'tr'}, {'table', 'tbody', 'thead', 'tfoot'}),
    'tbody': ({'tbody', 'thead', 'tfoot'}, {'table'}), 'thead': ({'tbody', 'thead', 'tfoot'}, {'table'}),
    'tfoot': ({'tbody', 'thead', 'tfoot'}, {'table'}),
    'option': ({'option'}, {'select', 'datalist', 'optgroup'}),
}


def norm(text):
    return ' '.join(text.split())


class BlockFinder(HTMLParser):
    """[content start, content end, text parts, start-tag offset] of every <tag> element,
    with the HTML end-tag rules a report needs."""

    def __init__(self, source, tag):
        super().__init__(convert_charrefs=True)
        self.tag, self.stack, self.found = tag, [], []
        self.lines = [0] + [m.end() for m in re.finditer('\n', source)]
        self.feed(source)
        super().close()
        self.close_from(0, len(source))

    def here(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def close_from(self, i, at):
        for _, record in self.stack[i:]:
            if record:
                record[1] = at
        del self.stack[i:]

    def implied_close(self, tag, at):
        rules = [IMPLIED[tag]] if tag in IMPLIED else []
        if tag in P_CLOSERS:
            rules.append(({'p'}, P_SCOPE))
        for closes, scope in rules:
            for i in range(len(self.stack) - 1, -1, -1):
                name = self.stack[i][0]
                if name in closes:
                    self.close_from(i, at)
                    break
                if name in scope:
                    break

    def handle_starttag(self, tag, attrs):
        at = self.here()
        self.implied_close(tag, at)
        if tag in VOID:
            return
        record = None
        if tag == self.tag:
            record = [at + len(self.get_starttag_text()), None, [], at]
            self.found.append(record)
        self.stack.append((tag, record))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)  # browsers ignore the slash on HTML elements

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                self.close_from(i, self.here())
                return

    def handle_data(self, data):
        if any(name in RAW for name, _ in self.stack):
            return
        for _, record in self.stack:
            if record:
                record[2].append(data)


class Conflict(Exception):
    pass


def find_block(source, edit):
    """The one element the browser means, by tag, text, and its place among elements with that text."""
    tag, text, count, index = edit['tag'], edit['text'], edit['count'], edit['index']
    if not (isinstance(tag, str) and re.fullmatch(r'[a-z][a-z0-9-]*', tag) and isinstance(text, str)
            and isinstance(count, int) and isinstance(index, int)):
        raise ValueError('bad edit request')
    matches = [r for r in BlockFinder(source, tag).found if norm(''.join(r[2])) == text]
    if not matches:
        raise Conflict('This text is not in the file (it changed on disk, or a script on the page wrote it). '
                       'Reload to edit the current version.')
    if len(matches) != count or not 0 <= index < count:
        raise Conflict(f'This text appears {len(matches)} times in the file and {count} times on the page, '
                       'so the edit could not be placed safely. Reload and try again.')
    return matches[index]


def splice_block(source, edit):
    """Replace the content of the one element the browser edited."""
    if not isinstance(edit.get('html'), str):
        raise ValueError('bad edit request')
    start, end, _, _ = find_block(source, edit)
    return source[:start] + edit['html'] + source[end:]


def remove_block(source, edit):
    """Cut the whole element (and its line, when it is alone on one). Returns the new source and the cut:
    the removed text with just enough context on each side to find the spot again."""
    _, end, _, start = find_block(source, edit)
    close = re.compile(rf'</{edit["tag"]}\s*>', re.I).match(source, end)
    end = close.end() if close else end
    line_start = source.rfind('\n', 0, start) + 1
    line_end = source.find('\n', end) + 1 or len(source)
    if not source[line_start:start].strip() and not source[end:line_end].strip():
        start, end = line_start, line_end
    rest = source[:start] + source[end:]
    width = 64
    while True:
        before, after = source[max(0, start - width):start], source[end:end + width]
        at = rest.find(before + after)
        if rest.find(before + after, at + 1) < 0 or width >= len(source):
            return rest, {'html': source[start:end], 'before': before, 'after': after}
        width *= 2


def restore_block(source, cut):
    """Put a removed element back between the context it was cut from."""
    if not all(isinstance(cut.get(k), str) for k in ('html', 'before', 'after')):
        raise ValueError('bad restore request')
    spot = cut['before'] + cut['after']
    at = source.find(spot)
    if at < 0 or source.find(spot, at + 1) >= 0:
        raise Conflict('The file changed around the deleted block, so it could not be put back. Reload to see the file.')
    at += len(cut['before'])
    return source[:at] + cut['html'] + source[at:]


# ---------- comments and highlights (the sidecar) ----------

def sidecar_path(html_path):
    p = Path(html_path)
    return p.with_name(p.stem + '.comments.json')


def load_state(path):
    if not path.exists():
        return {'version': 1, 'seq': 0, 'comments': [], 'highlights': []}
    state = json.loads(path.read_text('utf-8'))
    if not (isinstance(state, dict) and isinstance(state.get('comments'), list)
            and isinstance(state.get('highlights'), list) and isinstance(state.get('seq'), int)):
        raise ValueError(f'{path} is not a make-editable comments file')
    return state


def field(op, key, limit=TEXT_LIMIT, required=True):
    value = op.get(key, '')
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        raise ValueError(f'"{key}" must be text of 1 to {limit} characters')
    return value.strip() if required else value


def find_comment(state, cid):
    for c in state['comments']:
        if c['id'] == cid:
            return c
    raise KeyError(f'no comment with id {cid}')


def apply_op(state, op):
    """The one place that changes comments and highlights; editable.js mirrors it for plain-file mode."""
    kind = op.get('op')
    now = datetime.now(timezone.utc).isoformat(timespec='seconds')
    if kind in ('comment', 'highlight'):
        state['seq'] += 1
        item = {'id': ('C' if kind == 'comment' else 'H') + str(state['seq']), 'created': now,
                'quote': field(op, 'quote'), 'prefix': field(op, 'prefix', 64, False),
                'suffix': field(op, 'suffix', 64, False)}
        if kind == 'comment':
            if op.get('scope') is not None:
                if op['scope'] not in ('block', 'row', 'table'):
                    raise ValueError('"scope" must be block, row or table')
                item['scope'] = op['scope']
            item.update(author=field(op, 'author', 60), text=field(op, 'text'), resolved=False, replies=[])
            state['comments'].append(item)
        else:
            state['highlights'].append(item)
        return state
    if kind == 'delete':
        cid = field(op, 'id', 20)
        for key in ('comments', 'highlights'):
            kept = [x for x in state[key] if x['id'] != cid]
            if len(kept) < len(state[key]):
                state[key] = kept
                return state
        raise KeyError(f'no comment or highlight with id {cid}')
    comment = find_comment(state, field(op, 'id', 20))
    if kind == 'reply':
        text = field(op, 'text')
        comment['replies'].append({'author': field(op, 'author', 60), 'created': now, 'text': text})
        if DONE.match(text):
            comment['resolved'] = True
    elif kind == 'resolve':
        comment['resolved'] = bool(op.get('resolved', True))
    else:
        raise ValueError(f'unknown op {kind!r}')
    return state


def update_state(html_path, op):
    path = sidecar_path(html_path)
    state = apply_op(load_state(path), op)
    write_atomic(path, json.dumps(state, ensure_ascii=False, indent=1) + '\n')
    return state


# ---------- server ----------

class Handler(BaseHTTPRequestHandler):
    server_version = 'make-editable'

    def log_message(self, *args):
        pass

    def send(self, status, body, kind='application/json; charset=utf-8'):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str):
            body = body.encode('utf-8', 'surrogateescape')
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def state(self):
        return {'state': load_state(sidecar_path(self.server.html)), 'mtime': self.server.html.stat().st_mtime_ns}

    def do_GET(self):
        page = self.server.html
        route = unquote(urlsplit(self.path).path)
        if route == '/':
            self.send_response(302)
            self.send_header('Location', '/' + quote(page.name))
            self.send_header('Content-Length', '0')
            return self.end_headers()
        if route == '/__me/state':
            return self.send(200, self.state())
        target = (page.parent / route.lstrip('/')).resolve()
        if target == page:
            source = read_html(page)
            if START not in source:
                source = inject_text(source, layer())
            return self.send(200, source, 'text/html; charset=utf-8')
        if target.is_relative_to(page.parent) and target.is_file():
            return self.send(200, target.read_bytes(), mimetypes.guess_type(target.name)[0] or 'application/octet-stream')
        self.send(404, {'error': 'not found'})

    def do_POST(self):
        route = urlsplit(self.path).path
        origin = self.headers.get('Origin')
        if origin and origin != f'http://{self.headers.get("Host")}':
            return self.send(403, {'error': 'request from another site'})
        if not self.headers.get('Content-Type', '').startswith('application/json'):
            return self.send(415, {'error': 'expected JSON'})
        length = int(self.headers.get('Content-Length', '0'))
        if length > 20_000_000:
            return self.send(413, {'error': 'request too large'})
        try:
            body = json.loads(self.rfile.read(length))
            with self.server.lock:
                if route == '/__me/op':
                    update_state(self.server.html, body)
                    return self.send(200, self.state())
                if route == '/__me/save':
                    write_atomic(self.server.html, splice_block(read_html(self.server.html), body))
                    return self.send(200, {'mtime': self.server.html.stat().st_mtime_ns})
                if route == '/__me/remove':
                    source, cut = remove_block(read_html(self.server.html), body)
                    write_atomic(self.server.html, source)
                    return self.send(200, {'mtime': self.server.html.stat().st_mtime_ns, 'cut': cut})
                if route == '/__me/restore':
                    write_atomic(self.server.html, restore_block(read_html(self.server.html), body))
                    return self.send(200, {'mtime': self.server.html.stat().st_mtime_ns})
            self.send(404, {'error': 'not found'})
        except Conflict as exc:
            self.send(409, {'error': str(exc)})
        except (ValueError, KeyError, TypeError) as exc:
            self.send(400, {'error': str(exc).strip('"\'')})


def serve(path, port):
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.html, server.lock = path, threading.Lock()
    print(json.dumps({'url': f'http://127.0.0.1:{server.server_port}/{quote(path.name)}',
                      'file': str(path), 'comments': str(sidecar_path(path))}), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


# ---------- command line ----------

def print_comments(path):
    state = load_state(sidecar_path(path))
    open_comments = [c for c in state['comments'] if not c['resolved']]
    if not open_comments:
        print('No open comments.')
    indent = lambda text, pad: text.replace('\n', '\n' + pad)
    for c in open_comments:
        print(f'{c["id"]}  {c["author"]}  {c["created"]}')
        print(f'  on{" the whole " + c["scope"] if c.get("scope", "block") != "block" else ""}: "{c["quote"]}"')
        print('  ' + indent(c['text'], '  '))
        for r in c['replies']:
            print(f'  > {r["author"]}: {indent(r["text"], "    ")}')
        print()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('inject', help='add the editing layer')
    p.add_argument('file', type=Path)
    p.add_argument('--definitions', action='store_true', help='underline defined terms and show definitions on hover')
    p.add_argument('--glossary', type=Path, help='JSON file of extra terms and definitions (implies --definitions)')
    sub.add_parser('strip', help='remove the editing layer').add_argument('file', type=Path)
    p = sub.add_parser('serve', help='serve the file so edits and comments save')
    p.add_argument('file', type=Path)
    p.add_argument('--port', type=int, default=0, help='default: any free port')
    sub.add_parser('comments', help='list open comments').add_argument('file', type=Path)
    p = sub.add_parser('reply', help='reply to a comment')
    p.add_argument('file', type=Path)
    p.add_argument('--id', required=True)
    p.add_argument('--text', required=True)
    p.add_argument('--author', default='Claude')
    p = sub.add_parser('resolve', help='mark a comment resolved')
    p.add_argument('file', type=Path)
    p.add_argument('--id', required=True)
    args = ap.parse_args(argv)
    path = args.file.resolve(strict=True)

    try:
        if args.command == 'inject':
            glossary = load_glossary(args.glossary) if args.glossary else {}
            definitions = args.definitions or bool(glossary)
            write_atomic(path, inject_text(read_html(path), layer(definitions, glossary)))
            print(f'Injected into {args.file} (definitions {"on" if definitions else "off"}'
                  f'{f", {len(glossary)} glossary terms" if glossary else ""}).')
        elif args.command == 'strip':
            source = read_html(path)
            if START not in source:
                print(f'{args.file} has no editing layer.')
            else:
                write_atomic(path, strip_text(source))
                print(f'Removed the editing layer from {args.file}.')
        elif args.command == 'serve':
            serve(path, args.port)
        elif args.command == 'comments':
            print_comments(path)
        elif args.command == 'reply':
            update_state(path, {'op': 'reply', 'id': args.id, 'text': args.text, 'author': args.author})
            resolved = find_comment(load_state(sidecar_path(path)), args.id)['resolved']
            print(f'Replied to {args.id}{" and resolved it" if resolved else ""}.')
        elif args.command == 'resolve':
            update_state(path, {'op': 'resolve', 'id': args.id, 'resolved': True})
            print(f'Resolved {args.id}.')
    except (ValueError, KeyError) as exc:
        sys.exit(f'error: {str(exc).strip(chr(39))}')


if __name__ == '__main__':
    main()
