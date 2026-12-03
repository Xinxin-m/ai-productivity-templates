#!/usr/bin/env python3
"""Build an editable word-diff page (paper-diff) between a base and a proposed version of a long text.

    python3 build_paper_diff.py --old BASE --new PROPOSED --out PAGE.html [--title T] [--old-label Base] [--new-label Proposed]

BASE and PROPOSED are .md, .txt or .tex files, or folders of .tex files (main.tex and the files it \\input{}s, else every
.tex in name order). Both are split into blocks (paragraphs, headings, display equations, lists, code, tables, figures),
the blocks are aligned, and every changed block becomes a row of the page: base on the left, proposal on the right, with
a word diff. The reader edits either side in place; serve_editable.py saves the user's edits to PAGE.edits.json, and
paper_diff_agent.py reads them, answers with patches and exports the approved text. The page is one file (images are
inlined; KaTeX and fonts load from their CDNs).

Unit ids hash the base text of a block, so a rebuild with a new proposal keeps every id whose base text is unchanged; edits
saved on ids that disappear are moved by the page's migration (same or similar base text) or listed as older items.
"""
import argparse
import base64
import difflib
import hashlib
import html
import json
import mimetypes
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ---------------------------------------------------------------- reading
def read_doc(path):
    """(fmt, [(logical file, text, folder)]) for a file or a folder of .tex files. fmt is 'tex' or 'md' (.md and .txt)."""
    p = Path(path).expanduser()
    if not p.exists():
        raise SystemExit(f"not found: {p}")
    if p.is_file():
        return ("tex" if p.suffix == ".tex" else "md"), [("", p.read_text(errors="replace"), p.parent)]
    files = []
    main = p / "main.tex"
    if main.exists():
        seen = set()

        def walk(f):
            if f in seen or not f.exists():
                return
            seen.add(f)
            files.append(f)
            for m in re.finditer(r"^[^%\n]*?\\(?:input|include)\{([^}]+)\}", f.read_text(errors="replace"), re.M):
                walk(f.parent / (m.group(1) if m.group(1).endswith(".tex") else m.group(1) + ".tex"))
        walk(main)
    else:
        files = sorted(p.rglob("*.tex"))
    if not files:
        raise SystemExit(f"no .tex files in {p}")
    return "tex", [(str(f.relative_to(p)), f.read_text(errors="replace"), p) for f in files]  # LaTeX resolves paths from the root


# ---------------------------------------------------------------- splitting into blocks
# A block: {file, line, kind, raw, sep, dir}; raw + sep over all blocks of a file is the file exactly.
# kinds: prose, heading, equation, list, quote, code, source, comment, table, figure
TEX_HEAD = re.compile(r"\s*\\(part|chapter|section|subsection|subsubsection|paragraph)(\*?)\s*(?:\[[^\]]*\])?\s*\{")
TEX_ENV = {**{e: "equation" for e in ("equation", "align", "gather", "multline", "eqnarray", "displaymath", "flalign")},
           **{e: "table" for e in ("table", "longtable", "tabular", "tabularx", "sidewaystable", "papertable")},
           "figure": "figure", "itemize": "list", "enumerate": "list", "description": "list",
           "verbatim": "code", "lstlisting": "code", "minted": "code"}
INLINE_CMDS = {"footnote", "emph", "textbf", "textit", "texttt", "cite", "citep", "citet", "ref", "eqref", "cref", "Cref",
               "url", "href", "mbox", "text", "textsc", "underline"}
CMD_LINE = re.compile(r"\\([A-Za-z]+)\*?(?:\[[^\]]*\])?(?:\{[^{}]*\})*\s*(?:%.*)?")
LEVEL = {"part": 0, "chapter": 1, "section": 2, "subsection": 3, "subsubsection": 4, "paragraph": 5}


def env_end(lines, i, env):
    depth = 0
    for j in range(i, len(lines)):
        code = code_part(lines[j])
        depth += code.count("\\begin{%s}" % env) - code.count("\\end{%s}" % env)
        if depth <= 0:
            return j
    return len(lines) - 1


def split_blocks(text, file, fmt, folder):
    lines = text.splitlines(keepends=True)
    blocks, para = [], []

    def add(kind, i, j):  # lines[i:j]
        blocks.append({"file": file, "line": i + 1, "kind": kind, "raw": "".join(lines[i:j]), "sep": "", "dir": str(folder)})

    def flush(i):
        if para:
            add("prose", para[0], i)
            para.clear()

    i, n = 0, len(lines)
    if fmt == "tex":
        k = next((k for k, l in enumerate(lines) if "\\begin{document}" in code_part(l)), None)
        if k is not None:
            add("source", 0, k + 1)
            i = k + 1
    elif lines and lines[0].strip() == "---":
        k = next((k for k in range(1, n) if lines[k].strip() in ("---", "...")), None)
        if k is not None:
            add("source", 0, k + 1)
            i = k + 1
    while i < n:
        l, s = lines[i], lines[i].strip()
        if not s:
            flush(i)
            if blocks:
                blocks[-1]["sep"] += l
            else:
                add("source", i, i + 1)
            i += 1
            continue
        if fmt == "tex":
            m = re.match(r"\\begin\{([A-Za-z]+)\*?\}", s)
            if s.startswith("%") and not para:
                j = i
                while j < n and lines[j].strip().startswith("%"):
                    j += 1
                add("comment", i, j)
                i = j
                continue
            if m and m.group(1) in TEX_ENV:
                flush(i)
                j = env_end(lines, i, s[len("\\begin{"):s.index("}")])
                add(TEX_ENV[m.group(1)], i, j + 1)
                i = j + 1
                continue
            if s.startswith("\\["):
                flush(i)
                j = next((j for j in range(i, n) if "\\]" in code_part(lines[j])), n - 1)
                add("equation", i, j + 1)
                i = j + 1
                continue
            if TEX_HEAD.match(l):
                flush(i)
                add("heading", i, i + 1)
                i += 1
                continue
            mc = CMD_LINE.fullmatch(s)
            if mc and mc.group(1) not in INLINE_CMDS:
                flush(i)
                add("source", i, i + 1)
                i += 1
                continue
        else:
            fence = re.match(r"(`{3,}|~{3,})", s)
            if fence:
                flush(i)
                j = next((j for j in range(i + 1, n) if lines[j].strip().startswith(fence.group(1))), n - 1)
                add("code", i, j + 1)
                i = j + 1
                continue
            if re.match(r"#{1,6}\s", s):
                flush(i)
                add("heading", i, i + 1)
                i += 1
                continue
            if not para:
                start = None
                if s.startswith("$$"):
                    j = i if (len(s) > 2 and s.endswith("$$") and len(s) >= 4) else \
                        next((j for j in range(i + 1, n) if lines[j].rstrip().endswith("$$")), n - 1)
                    add("equation", i, j + 1)
                    i = j + 1
                    continue
                if s.startswith("<!--"):
                    j = next((j for j in range(i, n) if "-->" in lines[j]), n - 1)
                    add("comment", i, j + 1)
                    i = j + 1
                    continue
                if re.fullmatch(r"(?:[-*_]\s*){3,}", s):
                    add("source", i, i + 1)
                    i += 1
                    continue
                if re.fullmatch(r"!\[[^\]]*\]\([^)]+\)(\{[^}]*\})?", s):
                    add("figure", i, i + 1)
                    i += 1
                    continue
                if s.startswith("|"):
                    start = "table"
                elif re.match(r"([-*+]|\d+[.)])\s", s):
                    start = "list"
                elif s.startswith(">"):
                    start = "quote"
                if start:
                    j = i
                    while j < n and lines[j].strip() and (start != "table" or lines[j].strip().startswith("|")):
                        j += 1
                    add(start, i, j)
                    i = j
                    continue
        para.append(i)
        i += 1
    flush(n)
    return blocks


# ---------------------------------------------------------------- text of a block (what the reader sees and edits)
def code_part(line):
    return re.split(r"(?<!\\)%", line, maxsplit=1)[0]


def brace_arg(s, i):
    """(content, index after the closing brace) of the brace group opening at s[i]."""
    depth, j = 0, i
    while j < len(s):
        if s[j] == "{" and (j == 0 or s[j - 1] != "\\"):
            depth += 1
        elif s[j] == "}" and s[j - 1] != "\\":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    return s[i + 1:], len(s)


def split_footnotes(s):
    """Body with each \\footnote{..} replaced by [^k] (k from 1), and the footnote texts."""
    out, notes, i = "", [], 0
    while True:
        k = s.find("\\footnote{", i)
        if k < 0:
            return out + s[i:], notes
        body, end = brace_arg(s, k + len("\\footnote"))
        notes.append(body)
        out += s[i:k] + f"[^{len(notes)}]"
        i = end


MD_MATH = re.compile(r"(?<![\\$])\$(?=\S)([^$\n]+?)(?<=\S)\$(?!\d)")


def unit_text(s, fmt, keep_lines=False):
    """Source text to the unit text: comments dropped (LaTeX), $..$ as \\(..\\) and $$..$$ as \\[..\\] for KaTeX,
    whitespace collapsed (kept line by line for lists and quotes)."""
    if fmt == "tex":
        s = "\n".join(code_part(l) for l in s.split("\n")).replace("\\$", "\x01")
        s = re.sub(r"\$\$(.+?)\$\$", r"\\[\1\\]", s, flags=re.S)
        s = re.sub(r"\$(.+?)\$", r"\\(\1\\)", s, flags=re.S).replace("\x01", "\\$")
    else:
        s = re.sub(r"(?<!\\)\$\$(.+?)\$\$", r"\\[\1\\]", s, flags=re.S)
        s = MD_MATH.sub(r"\\(\1\\)", s)
    if keep_lines:
        return "\n".join(re.sub(r"[ \t]+", " ", l).rstrip() for l in s.strip("\n").split("\n"))
    return re.sub(r"\s+", " ", s).strip()


def to_katex(body):
    t = re.sub(r"\\(?:label|tag)\{[^}]*\}", "", body).replace("\\nonumber", "").replace("\\notag", "")
    return re.sub(r"\s+", " ", t).strip()


def caption_span(raw):
    """Span of the caption text: \\caption{..}, else the body of an exhibitnotes environment (papertable)."""
    m = re.search(r"\\caption(?:\[[^\]]*\])?\{", raw)
    if m:
        _, end = brace_arg(raw, m.end() - 1)
        return m.end(), end - 1
    m = re.search(r"\\begin\{exhibitnotes\}[ \t]*\n?(.*?)\s*\\end\{exhibitnotes\}", raw, re.S)
    return m.span(1) if m else None


def prep(b, fmt):
    """Fill b with text (unit text), fns (LaTeX footnote texts), pre and suf (source around the text), key (alignment)."""
    k, raw = b["kind"], b["raw"]
    b.update(text=None, fns=[], pre="", suf="\n")
    if k == "prose":
        body, notes = split_footnotes(raw) if fmt == "tex" else (raw, [])
        b["text"], b["fns"] = unit_text(body, fmt), [unit_text(x, fmt) for x in notes]
    elif k == "heading":
        if fmt == "tex":
            m = TEX_HEAD.match(raw)
            inner, end = brace_arg(raw, m.end() - 1)
            b.update(pre=raw[:m.end()], suf=raw[end - 1:], text=unit_text(inner, fmt),
                     level=LEVEL[m.group(1)], star=bool(m.group(2)))
        else:
            m = re.match(r"(\s*#+\s+)(.*?)(\s*)$", raw, re.S)
            b.update(pre=m.group(1), suf=m.group(3), text=unit_text(m.group(2), fmt), level=len(m.group(1).strip()))
    elif k in ("list", "quote"):
        b["text"] = unit_text(raw, fmt, keep_lines=True)
    elif k in ("code", "source"):
        b["text"] = raw.rstrip("\n")
    elif k == "equation":
        m = re.match(r"(\s*\\begin\{(\w+\*?)\}(?:\s*\\label\{[^}]*\})?)(.*?)(\\end\{\2\}.*)$", raw, re.S)
        if m:
            env = m.group(2).rstrip("*")
            body = "\n".join(code_part(l) for l in m.group(3).split("\n"))
            if env in ("align", "flalign", "eqnarray"):
                body = "\\begin{aligned}" + body + "\\end{aligned}"
            elif env == "gather":
                body = "\\begin{gathered}" + body + "\\end{gathered}"
            b.update(pre=m.group(1), suf=m.group(4), text="\\[" + to_katex(body) + "\\]")
        elif fmt == "tex":
            b["text"] = to_katex("\n".join(code_part(l) for l in raw.split("\n")))
        else:
            b["text"] = "\\[" + to_katex(raw.strip()[2:-2]) + "\\]"
    elif k in ("table", "figure"):
        span = caption_span(raw)
        b["cap"] = unit_text(raw[span[0]:span[1]], fmt) if span else ""
        b["body"] = raw[:span[0]] + raw[span[1]:] if span else raw
        b["grid"] = parse_grid(raw, fmt) if k == "table" else None
        b["imgs"] = images(raw, fmt, Path(b["dir"])) if k == "figure" else []
        if k == "table" and b["grid"] is None:  # no table we can draw: the source itself is the unit
            b.update(kind="source", text=raw.rstrip("\n"))
    k = b["kind"]
    b["key"] = (k, b["text"], tuple(b["fns"])) if b["text"] is not None else (k, re.sub(r"\s+", "", b["raw"]))


# ---------------------------------------------------------------- tables and figures
def tex_cell(c, fmt):
    c = re.sub(r"\\\\(?:\[[^\]]*\])?", " ", c)
    c = re.sub(r"\\unitcell\{((?:[^{}]|\{[^{}]*\})*)\}\{((?:[^{}]|\{[^{}]*\})*)\}", r"\1 (\2)", c)
    c = re.sub(r"\\(?:makecell|textbf|textit|emph)(?:\[[^\]]*\])?\{(.*)\}", r"\1", c.strip(), flags=re.S)
    c = re.sub(r"\{\\(?:scriptsize|footnotesize|small)\s*(.*?)\}", r"\1", c, flags=re.S)
    return unit_text(c, fmt)


def split_top(s, sep):
    """Split s at matches of the regex sep that lie outside braces."""
    out, depth, last, i = [], 0, 0, 0
    pat = re.compile(sep)
    while i < len(s):
        ch = s[i]
        if ch == "\\" and depth == 0:
            m = pat.match(s, i)
            if m and m.end() > i:
                out.append(s[last:i])
                last = i = m.end()
                continue
            i += 2
            continue
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        elif depth == 0:
            m = pat.match(s, i)
            if m and m.end() > i:
                out.append(s[last:i])
                last = i = m.end()
                continue
        i += 1
    return out + [s[last:]]


GRID_ENV = re.compile(r"\\begin\{(tabular[x*]?|longtable|paperrows)\}")


def parse_grid(raw, fmt):
    """Rows of (text, colspan) cells for a Markdown table, or for every LaTeX tabular of a block (a papertable's panels
    in order, with its title, subtitle and panel titles as full-width rows); None when there is none."""
    if fmt == "md":
        rows = []
        for l in raw.strip().split("\n"):
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            rows.append([(unit_text(c, fmt), 1) for c in cells])
        return rows or None
    src = "\n".join(code_part(l) for l in raw.split("\n"))
    rows, titles, pos = [], [], 0
    m = re.match(r"\s*\\begin\{papertable\}(?:\[[^\]]*\])*\{", src)
    if m:
        titles.append(brace_arg(src, m.end() - 1)[0])
        st = re.search(r"\\tablesubtitle\{", src)
        if st:
            titles.append(brace_arg(src, st.end() - 1)[0])
    for m in GRID_ENV.finditer(src):
        if m.start() < pos:
            continue
        gap = src[pos:m.start()]
        for p in re.finditer(r"\\(?:paneltitle|textit)\{", gap):
            t = brace_arg(gap, p.end() - 1)[0]
            if t.strip().startswith("Panel"):
                titles.append(t)
        j = m.end()
        while True:  # skip the width and column-spec arguments
            mm = re.match(r"\s*(\[[^\]]*\]|\{)", src[j:])
            if not mm:
                break
            j = brace_arg(src, j + mm.end() - 1)[1] if mm.group(1) == "{" else j + mm.end()
        end = src.find("\\end{%s}" % m.group(1), j)
        body = src[j:end if end > 0 else None]
        pos = end if end > 0 else len(src)
        for h in reversed(list(re.finditer(r"\\tablehead\{\d+\}\{", body))):  # \tablehead{n}{rows}: keep the rows
            inner, e = brace_arg(body, h.end() - 1)
            body = body[:h.start()] + inner + body[e:]
        panel = []
        for r in split_top(body, r"\\\\(?:\[[^\]]*\])?"):
            r = re.sub(r"\\(?:hline|toprule|midrule|bottomrule|addlinespace|endhead|endfirsthead)(?:\[[^\]]*\])?|\\cline\{[^}]*\}"
                       r"|\\cmidrule(?:\([^)]*\))?\{[^}]*\}", "", r).strip()
            if not r:
                continue
            cells = []
            for c in split_top(r, r"&"):
                mc = re.match(r"\s*\\multicolumn\{(\d+)\}\{[^}]*\}\{(.*)\}\s*$", c, re.S)
                cells.append((tex_cell(mc.group(2), fmt), int(mc.group(1))) if mc else (tex_cell(c, fmt), 1))
            panel.append(cells)
        width = max((sum(n for _, n in r) for r in panel), default=1)
        rows += [[(unit_text(t, fmt), width)] for t in titles] + panel
        titles = []
    return rows or None


def grid_html(rows, other, side):
    """A table; cells that differ from the other version are tinted (old side: del, new side: ins)."""
    tint = "del" if side == "old" else "ins"
    key = lambda r: tuple(t for t, _ in r)
    pairs = {}
    if other is not None:
        a, b = (rows, other) if side == "old" else (other, rows)
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [key(r) for r in a], [key(r) for r in b], autojunk=False).get_opcodes():
            for d in range(max(i2 - i1, j2 - j1)):
                i, j = i1 + d, j1 + d
                mine, theirs = (i, j) if side == "old" else (j, i)
                lo, hi = (i1, i2) if side == "old" else (j1, j2)
                tlo, thi = (j1, j2) if side == "old" else (i1, i2)
                if lo <= mine < hi:
                    pairs[mine] = theirs if tlo <= theirs < thi else None
    out = ['<div class="tscroll"><table><tbody>']
    for n, r in enumerate(rows):
        o = other[pairs[n]] if other is not None and pairs.get(n) is not None else None
        tds = []
        for k, (t, span) in enumerate(r):
            changed = other is not None and (o is None or k >= len(o) or o[k][0] != t) and (t or o)
            cls = ("lab" if k == 0 else "num" if re.fullmatch(r"[\s\u2212+\-$\d.,%()*]+", t or " ") else "txt") + (f" {tint}" if changed else "")
            sp = f' colspan="{span}"' if span > 1 else ""
            at = f' data-r="{n}" data-c="{k}" data-src="{html.escape(t, quote=True)}"' if side == "new" else ""
            tds.append(f'<td class="{cls}"{sp}{at}>{pretty(html.escape(t, quote=False))}</td>')
        out.append("<tr>" + "".join(tds) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def images(raw, fmt, folder):
    pat = r"!\[[^\]]*\]\(([^)\s]+)" if fmt == "md" else r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}"
    out = []
    for rel in re.findall(pat, raw):
        p = folder / rel
        if not p.suffix:
            p = next((p.with_suffix(x) for x in (".png", ".jpg", ".jpeg", ".pdf", ".svg") if p.with_suffix(x).exists()), p)
        out.append((rel, data_uri(p) if p.is_file() else None))
    return out


def data_uri(p):
    if p.suffix.lower() == ".pdf":
        with tempfile.TemporaryDirectory() as d:
            try:
                subprocess.run(["pdftoppm", "-r", "130", "-png", "-singlefile", str(p), f"{d}/p"], check=True, capture_output=True)
            except (OSError, subprocess.CalledProcessError):
                subprocess.run(["sips", "-s", "format", "png", str(p), "--out", f"{d}/p.png"], capture_output=True)
            q = Path(f"{d}/p.png")
            return "data:image/png;base64," + base64.b64encode(q.read_bytes()).decode() if q.exists() else None
    mime = mimetypes.guess_type(p.name)[0] or "image/png"
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def figure_html(b):
    if not b["imgs"]:
        return f'<p class="code">{html.escape(b["body"].strip())}</p>'
    shown = "".join(f'<img alt="{html.escape(Path(rel).stem)}" src="{uri}">' if uri else
                    f'<p class="none">Image not found: {html.escape(rel)}</p>' for rel, uri in b["imgs"])
    return shown + (f'<p class="code">{html.escape(b["body"].strip())}</p>' if any(u is None for _, u in b["imgs"]) else "")


# ---------------------------------------------------------------- display of unit text (same rules as pretty() in page.js)
FMT = "md"
ATOM_TEX = r"\\\(.*?\\\)|\\\[.*?\\\]|\\[A-Za-z]+\*?(?:\[[^\]]*\])*\{(?:[^{}]|\{[^{}]*\})*\}|\[\^\w+\]"
ATOM_MD = ATOM_TEX + r"|\*\*[^*\n]+?\*\*|`[^`\n]+`|\[[^\]\n]+\]\([^)\s]+\)"
NUM = r"[\u2212+\-]?(?:\\?\$)?\d[\d,.]*%?"
TOK = ATOM = None


def set_format(fmt):
    global FMT, TOK, ATOM
    FMT = fmt
    ATOM = re.compile(ATOM_MD if fmt == "md" else ATOM_TEX, re.S)
    TOK = re.compile(ATOM.pattern + r"|\s+|[A-Za-z]+|" + NUM + "|.", re.S)


set_format("md")
PRETTY = [(r"\\(?:emph|textit)\{([^{}]*)\}", r"<i>\1</i>"), (r"\\textbf\{([^{}]*)\}", r"<b>\1</b>"),
          (r"\\texttt\{([^{}]*)\}", r"<code>\1</code>"),
          (r"\\(?:cite[pt]?|citeauthor|citeyear|parencite|textcite)\*?(?:\[[^\]]*\])*\{([^{}]*)\}", r'<span class="ref">[\1]</span>'),
          (r"\\(?:ref|eqref|[cC]ref|autoref|pageref)\{([^{}]*)\}", r'<span class="ref">\1</span>'),
          (r"\\url\{([^{}]*)\}", r"\1"), (r"\\label\{[^{}]*\}", ""), (r"\[\^(\w+)\]", r'<sup class="fn">\1</sup>')]
PRETTY_MD = [(r"\*\*([^*\n]+?)\*\*", r"<b>\1</b>"), (r"\[([^\]\n]+)\]\(([^)\s]+)\)", r'<span class="lnk" data-tip="\2">\1</span>')]
PRETTY_TEX = [(r"\\%", "%"), (r"\\&amp;", "&amp;"), (r"\\\$", "$"), (r"\\([#_])", r"\1"), ("~", "\u00a0"), ("``", "\u201c"),
              ("''", "\u201d"), ("---", "\u2014"), ("--", "\u2013")]
FNRE = re.compile(r"\\footnote\{((?:[^{}]|\{[^{}]*\})*)\}")


def pretty(h):
    """Escaped text to display HTML; formulas (and Markdown code) untouched."""
    skip = r"(\\\(.*?\\\)|\\\[.*?\\\]|`[^`\n]+`)" if FMT == "md" else r"(\\\(.*?\\\)|\\\[.*?\\\])"
    out = []
    for i, x in enumerate(re.split(skip, h, flags=re.S)):
        if i % 2:
            out.append(f"<code>{x[1:-1]}</code>" if x[0] == "`" else x)
            continue
        for a, b in PRETTY + (PRETTY_MD if FMT == "md" else PRETTY_TEX):
            x = re.sub(a, b, x)
        out.append(FNRE.sub(lambda m: '<sup class="fnx" data-tip="Footnote: %s">fn</sup>'
                            % re.sub(r"<[^>]*>", "", m.group(1)).replace('"', "&quot;"), x))
    return "".join(out)


# ---------------------------------------------------------------- word diff with rejectable hunks and edit units
HUNKS, EDITS, _SEEN = [], [], {}


def make_id(*parts):
    base = hashlib.sha1("|".join(parts).encode()).hexdigest()[:10]
    _SEEN[base] = _SEEN.get(base, 0) + 1
    return base if _SEEN[base] == 1 else f"{base}-{_SEEN[base]}"


CUT = re.compile("\ue100(.*?)\ue101(.*?)\ue102", re.S)


def cut(ell, hidden):
    """A stretch of unchanged text the collapsed view hides: its ellipsis and the hidden words (both kept in the page)."""
    return "\ue100" + ell + "\ue101" + hidden + "\ue102" if hidden else ""


def render_piece(kind, text, raw=False):
    def one(t):
        t = html.escape(t, quote=False)
        return t if raw else pretty(t)
    if kind == "eq":
        parts = CUT.split(text)
        esc = "".join(one(x) if i % 3 == 0 else (f'<span class="ctxe">{html.escape(x)}</span>' if i % 3 == 1 else
                      f'<span class="ctxm">{one(x)}</span>') for i, x in enumerate(parts))
        return esc
    tag = "del" if kind == "del" else "ins"
    return f"<{tag}>{one(text)}</{tag}>"


ELL = " \u2026 "
SENT_END = re.compile(r"(?<=[.?!])\s+")
TRIM_WORDS = 22


def trim_eq(t, before, after, maxw=TRIM_WORDS):
    """Mark the part of an unchanged stretch that the collapsed view hides: keep the end of the sentence a change sits
    in (before) and the start of the sentence the next change sits in (after); the rest is wrapped by cut()."""
    if not (before or after):
        return t
    ends = [m.end() for m in SENT_END.finditer(t)]

    def head(s):
        w = re.split(r"(\s+)", s)
        return (s, "") if len(w) <= 2 * maxw else ("".join(w[:2 * maxw]), "".join(w[2 * maxw:]))

    def tail(s):
        w = re.split(r"(\s+)", s)
        return ("", s) if len(w) <= 2 * maxw else ("".join(w[:-2 * maxw]), "".join(w[-2 * maxw:]))
    if before and after:
        if not ends:
            if len(re.findall(r"\S+", t)) <= 2 * maxw:
                return t
            h, r1 = head(t)
            tr, tl = tail(r1)
            return h + cut(ELL, tr) + tl
        h, hr = head(t[:ends[0]])
        tr, tl = tail(t[ends[-1]:])
        return h + cut(ELL, hr + t[ends[0]:ends[-1]] + tr) + tl
    if after:
        start = ends[-1] if ends else 0
        tr, tl = tail(t[start:])
        hidden = t[:start] + tr
        return cut("\u2026 " if hidden.strip() else "", hidden) + tl
    h, hr = head(t[:ends[0] if ends else len(t)])
    hidden = hr + t[ends[0] if ends else len(t):]
    return h + cut(" \u2026" if hidden.strip() else "", hidden)


def trim_atoms(t, before, after):
    """trim_eq that never cuts inside a formula, a command or other atom (each counts as one word)."""
    toks = []

    def ph(m):
        toks.append(m.group(0))
        return chr(0xF0000 + len(toks) - 1)
    out = trim_eq(ATOM.sub(ph, t), before, after)
    return re.sub("[\U000F0000-\U000FFFFD]", lambda m: toks[ord(m.group(0)) - 0xF0000], out)


def word_diff_h(old, new, file="", line=0, kind="prose", where="", trim=True):
    """Word diff whose changed regions are rejectable hunks. Registers one edit unit (EDITS) and its hunks (HUNKS) and
    returns (left html, right html), each wrapped in <span class="eu eu-l|eu-r" data-e=id> so the page can edit it.
    The unit id hashes the base text (and the proposal when there is no base text)."""
    raw = kind in ("code", "source")
    a, b = TOK.findall(old), TOK.findall(new)
    cum = [0]
    for t in b:
        cum.append(cum[-1] + len(t))
    unit = {"id": make_id(file, kind, old) if old else make_id(file, kind, "", new), "file": file, "line": line,
            "kind": kind, "where": where, "old": old, "new": new, "hunks": []}
    ops = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    # a region is a run of changes joined across unchanged runs of at most three words without a sentence end
    groups, cur = [], None
    for k, op in enumerate(ops):
        if op[0] != "equal":
            cur = (cur or []) + [op]
            continue
        txt = "".join(a[op[1]:op[2]])
        if cur is not None and k + 1 < len(ops) and len(re.findall(r"[A-Za-z0-9]+", txt)) <= 3 and not re.search(r"[.;:?!]\s", txt):
            cur.append(op)
            continue
        if cur is not None:
            groups.append(("hunk", cur))
            cur = None
        groups.append(("eq", [op]))
    if cur is not None:
        groups.append(("hunk", cur))
    L, R = [], []
    hpos = [k for k, (gk, _) in enumerate(groups) if gk == "hunk"]
    for gi, (gk, gops) in enumerate(groups):
        if gk == "eq":
            _, i1, i2, j1, j2 = gops[0]
            ta, tb = "".join(a[i1:i2]), "".join(b[j1:j2])
            if trim and not raw:
                bf, af = bool(hpos) and hpos[0] < gi, bool(hpos) and hpos[-1] > gi
                ta, tb = trim_atoms(ta, bf, af), trim_atoms(tb, bf, af)
            L.append(render_piece("eq", ta, raw))
            R.append(render_piece("eq", tb, raw))
            continue
        old_txt = "".join("".join(a[o[1]:o[2]]) for o in gops)
        new_txt = "".join("".join(b[o[3]:o[4]]) for o in gops)
        hid = make_id(file, old_txt.strip(), new_txt.strip())
        j_lo, j_hi = gops[0][3], gops[-1][4]
        HUNKS.append({"id": hid, "file": file, "line": line, "kind": kind, "where": where, "old": old_txt.strip(),
                      "new": new_txt.strip(), "context": "".join(b[max(0, j_lo - 12):j_lo]) + "[\u2026]" + "".join(b[j_hi:j_hi + 12])})
        unit["hunks"].append({"id": hid, "s": cum[j_lo], "e": cum[j_hi], "old": old_txt})
        lh, rh = [], []
        for o in gops:
            k2 = "eq" if o[0] == "equal" else None
            if o[2] > o[1]:
                lh.append(render_piece(k2 or "del", "".join(a[o[1]:o[2]]), raw))
            if o[4] > o[3]:
                rh.append(render_piece(k2 or "ins", "".join(b[o[3]:o[4]]), raw))
        gap = "Deleted." if not new.strip() else "\u2038"
        newpart = "".join(rh) if new_txt.strip() else f'<span class="hk-gap" data-tip="text deleted">{gap}</span>'
        L.append(f'<span class="hk" data-h="{hid}">{"".join(lh)}</span>')
        R.append(f'<span class="hk" data-h="{hid}"><span class="hk-new">{newpart}</span>'
                 f'<span class="hk-old">{render_piece("eq", old_txt, raw) if old_txt.strip() else ""}</span>'
                 f'<button type="button" class="hk-x" aria-label="Discard this one change" data-tip="Discard this one change">{ICONS["x"]}</button>'
                 f'<button type="button" class="hk-undo" aria-label="Discarded; click to undo" data-tip="Discarded; click to undo">{ICONS["undo"]}</button></span>')
    EDITS.append(unit)
    wrap = lambda s, side: f'<span class="eu eu-{side}" data-e="{unit["id"]}">{s}</span><!--/eu-->' if s else s
    return wrap("".join(L), "l"), wrap("".join(R), "r"), unit["id"]


# ---------------------------------------------------------------- alignment of base and proposed blocks
def similarity(a, b):
    if a["kind"] != b["kind"]:
        return 0.0
    ta, tb = (a["text"] or a["raw"]).split(), (b["text"] or b["raw"]).split()
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    return sm.ratio() if sm.real_quick_ratio() >= 0.35 and sm.quick_ratio() >= 0.35 else 0.0


def pair_region(A, B, floor=0.35):
    """Monotone pairing of two runs of blocks that maximises the summed similarity; the rest stay one-sided."""
    n, m = len(A), len(B)
    S = [[similarity(A[i], B[j]) for j in range(m)] for i in range(n)]
    F = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            F[i][j] = max(F[i + 1][j], F[i][j + 1], (S[i][j] + F[i + 1][j + 1]) if S[i][j] >= floor else -1)
    out, i, j = [], 0, 0
    while i < n or j < m:
        if i < n and j < m and S[i][j] >= floor and F[i][j] == S[i][j] + F[i + 1][j + 1]:
            out.append((A[i], B[j]))
            i, j = i + 1, j + 1
        elif i < n and (j == m or F[i][j] == F[i + 1][j]):
            out.append((A[i], None))
            i += 1
        else:
            out.append((None, B[j]))
            j += 1
    return out


def pair_rewrites(pairs):
    """A deleted and an added block of the same kind with no paired block between them are one rewritten block:
    pair them (in order, most pairs, then most similar) so the page shows one word diff, not a deletion and an insertion."""
    out, run = [], []
    for p in pairs + [None]:
        if p is not None and (p[0] is None or p[1] is None):
            run.append(p)
            continue
        D, I = [a for a, b in run if a], [b for a, b in run if b]
        if D and I:
            n, m = len(D), len(I)
            S = [[(1 + difflib.SequenceMatcher(None, (D[i]["text"] or D[i]["raw"]).split(), (I[j]["text"] or I[j]["raw"]).split(),
                                                  autojunk=False).ratio()) if D[i]["kind"] == I[j]["kind"] else None
                  for j in range(m)] for i in range(n)]
            F = [[0.0] * (m + 1) for _ in range(n + 1)]
            for i in range(n - 1, -1, -1):
                for j in range(m - 1, -1, -1):
                    F[i][j] = max(F[i + 1][j], F[i][j + 1], S[i][j] + F[i + 1][j + 1] if S[i][j] is not None else -1)
            i = j = 0
            while i < n or j < m:
                if i < n and j < m and S[i][j] is not None and F[i][j] == S[i][j] + F[i + 1][j + 1]:
                    out.append((D[i], I[j]))
                    i, j = i + 1, j + 1
                elif i < n and (j == m or F[i][j] == F[i + 1][j]):
                    out.append((D[i], None))
                    i += 1
                else:
                    out.append((None, I[j]))
                    j += 1
        else:
            out += run
        run = []
        if p is not None:
            out.append(p)
    return out


def align(A, B):
    out = []
    sm = difflib.SequenceMatcher(None, [x["key"] for x in A], [x["key"] for x in B], autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        out += list(zip(A[i1:i2], B[j1:j2])) if op == "equal" else pair_region(A[i1:i2], B[j1:j2])
    return pair_rewrites(out)


# ---------------------------------------------------------------- source text back from unit text (export)
def to_src(fmt, kind, text, pre="", suf="\n", fns=()):
    """Unit text to source: the inverse of prep() for one block. fns: the current texts of its LaTeX footnotes."""
    if not text.strip():
        return ""
    if kind in ("code", "source"):
        return pre + text + suf
    if kind == "equation":
        t = text.strip()
        if pre.strip():
            t = re.sub(r"^\\\[\s*|\s*\\\]$", "", t)
            t = re.sub(r"^\\begin\{(?:aligned|gathered)\}\s*|\s*\\end\{(?:aligned|gathered)\}$", "", t)
            return pre.rstrip() + "\n" + t + "\n" + suf
        if fmt == "md":
            t = "$$" + re.sub(r"^\\\[|\\\]$", "", t) + "$$"
        return t + suf
    t = re.sub(r"\\\((.*?)\\\)", r"$\1$", text, flags=re.S)
    if fmt == "md":
        t = re.sub(r"\\\[(.*?)\\\]", r"$$\1$$", t, flags=re.S)
    else:
        t = re.sub(r"\[\^(\d+)\]", lambda m: ("\\footnote{%s}" % to_src(fmt, "footnote", fns[int(m.group(1)) - 1], "", "")
                                              if int(m.group(1)) <= len(fns) and fns[int(m.group(1)) - 1].strip() else ""), t)
    return pre + t + suf


# ---------------------------------------------------------------- page
ICON_PATHS = {
    "pencil": '<path d="M21.17 6.81a1 1 0 0 0-3.99-3.99L3.84 16.17a2 2 0 0 0-.5.83l-1.32 4.35a.5.5 0 0 0 .62.62l4.35-1.32a2 2 0 0 0 .83-.5z"/><path d="m15 5 4 4"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "undo": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
    "comment": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "trash": '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
    "eraser": '<path d="m7 21-4.3-4.3c-1-1-1-2.5 0-3.4l9.6-9.6c1-1 2.5-1 3.4 0l5.6 5.6c1 1 1 2.5 0 3.4L13 21"/><path d="M22 21H7"/><path d="m5 11 9 9"/>',
    "saved": '<circle cx="12" cy="12" r="9"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
    "done": '<circle cx="12" cy="12" r="9"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
    "x": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "saving": '<path d="M21 12a9 9 0 1 1-6.22-8.56"/>',
    "offline": '<path d="m2 2 20 20"/><path d="M5.78 5.78A7 7 0 0 0 9 19h8.5a4.5 4.5 0 0 0 1.31-.19"/><path d="M21.53 16.5A4.5 4.5 0 0 0 17.5 10h-1.79A7 7 0 0 0 10 5.07"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
    "moon": '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
    "rvfilter": '<path d="m3 17 2 2 4-4"/><path d="m3 7 2 2 4-4"/><path d="M13 6h8"/><path d="M13 12h8"/><path d="M13 18h8"/>',
    "flag": '<path d="M4 22V4"/><path d="M4 4h13l-2 4 2 4H4"/>',
    "undo2": '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
    "redo2": '<path d="m15 14 5-5-5-5"/><path d="M20 9H9.5a5.5 5.5 0 0 0 0 11H13"/>',
    "circle": '<circle cx="12" cy="12" r="9"/>',
    "reply": '<path d="M9 17 4 12l5-5"/><path d="M20 18v-2a4 4 0 0 0-4-4H4"/>',
    "context": '<path d="m7 15 5 5 5-5"/><path d="m7 9 5-5 5 5"/>',
    "reset": '<path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/>',
}
ICONS = {k: '<svg class="ico" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false" fill="none" '
            f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{v}</svg>'
         for k, v in ICON_PATHS.items()}
KATEX = "https://cdnjs.cloudflare.com/ajax/libs/KaTeX/0.16.9/"
P_CLASS = {"heading": "hd", "list": "pre", "quote": "pre", "code": "code", "source": "code"}


def plain_title(t):
    return re.sub(r"\s+", " ", re.sub(r"\\[A-Za-z]+\*?|[{}$*`#]|\[\^\w+\]", "", t)).strip()


def json_tag(id_, obj):
    return f'<script type="application/json" id="{id_}">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def side_none(msg):
    return f'<p class="none">{html.escape(msg)}</p>'


def render_text_pair(ob, nb, where, lab):
    """Rows and export entry for a pair of text blocks (either may be None)."""
    x = nb or ob
    kind, file, line = x["kind"], x["file"], x["line"]
    cls = P_CLASS.get(kind, "")
    cls = f' class="{cls}"' if cls else ""
    L, R = [], []
    ot, nt = (ob["text"] if ob else ""), (nb["text"] if nb else "")
    body = {"text": nt}
    if ot != nt:
        l, r, uid = word_diff_h(ot, nt, file, line, kind, where, trim=kind == "prose")
        L.append(f"<p{cls}>{l}</p>" if ot else side_none(f"Not in the {lab[0]} text."))
        R.append(f"<p{cls}>{r}</p>")
        body = {"unit": uid}
    fo, fn = (ob["fns"] if ob else []), (nb["fns"] if nb else [])
    fns = []
    for k in range(max(len(fo), len(fn))):
        a, b = (fo[k] if k < len(fo) else ""), (fn[k] if k < len(fn) else "")
        if a == b:
            fns.append({"text": b})
            continue
        l, r, uid = word_diff_h(a, b, file, line, "footnote", where)
        L.append(f'<p class="fnote"><span class="fnl">Footnote {k + 1}</span> {l}</p>' if a else side_none("(no footnote)"))
        R.append(f'<p class="fnote"><span class="fnl">Footnote {k + 1}</span> {r}</p>')
        fns.append({"unit": uid})
    entry = {"t": "units", "file": file, "fmt": FMT, "kind": kind, "pre": x["pre"], "suf": x["suf"], "body": body,
             "fns": fns, "sep": x["sep"]}
    return {"where": where, "left": "".join(L), "right": "".join(R), "kind": kind}, entry


def render_float_pair(ob, nb, where, lab):
    x = nb or ob
    kind, file, line = x["kind"], x["file"], x["line"]
    imgs = lambda b: [u for _, u in b["imgs"]] if b else None
    code = lambda b: re.sub(r"\s+", "", "".join(code_part(l) for l in b["body"].split("\n")) if FMT == "tex" else b["body"])
    blk = ob is None or nb is None or code(ob) != code(nb) or imgs(ob) != imgs(nb)
    draw = (lambda b, o, s: grid_html(b["grid"], o["grid"] if o else None, s)) if kind == "table" else (lambda b, o, s: figure_html(b))
    left = draw(ob, nb, "old") if ob else side_none(f"Not in the {lab[0]} text.")
    right = draw(nb, ob, "new") if nb else side_none(f"Not in the {lab[1]} text.")
    co, cn = (ob["cap"] if ob else ""), (nb["cap"] if nb else "")
    if not blk and co == cn:
        return None, {"t": "same", "file": file, "raw": nb["raw"] + nb["sep"]}
    hid = None
    if blk:
        hid = make_id(file, "block", ob["raw"] if ob else "", nb["raw"] if nb else "")
        HUNKS.append({"id": hid, "file": file, "line": line, "where": where, "kind": kind,
                      "old": f"(whole {kind} as in the left column)", "new": f"(whole {kind} as in the right column)", "context": ""})
        left, right = f'<div class="blk-src">{left}</div>', f'<div class="blk-new">{right}</div><div class="blk-orig"></div>'
    cap = None
    if co != cn:
        l, r, cap = word_diff_h(co, cn, file, line, "caption", where + ", caption", trim=False)
        left += f'<p class="tnote">{l}</p>' if l else ""
        right += f'<p class="tnote">{r}</p>'
    elif cn:
        left += f'<p class="tnote">{pretty(html.escape(co, quote=False))}</p>'
        right += f'<p class="tnote">{pretty(html.escape(cn, quote=False))}</p>'
    entry = {"t": "blk", "file": file, "fmt": FMT, "h": hid, "cap": cap, "old": ob["raw"] + ob["sep"] if ob else "",
             "new": nb["raw"] + nb["sep"] if nb else ""}
    return {"where": where, "left": left, "right": right, "kind": kind, "blk": hid, "line": line}, entry


def build(a):
    fo, old_files = read_doc(a.old)
    fn, new_files = read_doc(a.new)
    set_format(fn)
    A = [b for f, t, d in old_files for b in split_blocks(t, f, fo, d)]
    B = [b for f, t, d in new_files for b in split_blocks(t, f, fn, d)]
    for b in A:
        prep(b, fo)
    for b in B:
        prep(b, fn)
    lab = (a.old_label, a.new_label)
    heads = [b.get("level", 9) for b in B if b["kind"] == "heading"]
    group = min((lv for lv in set(heads) if heads.count(lv) >= 2), default=min(heads, default=9))
    top = min((b["level"] for b in B if b["kind"] == "heading" and not b.get("star")), default=0)
    sections, entries, floats, counters, nch = [{"title": "Beginning", "num": "", "items": []}], [], [], {}, 0
    where = "Beginning"
    for ob, nb in align(A, B):
        x = nb or ob
        if nb and nb["kind"] == "heading":
            lv, title = nb.get("level", 9), plain_title(nb["text"])
            num = ""
            if FMT == "tex" and not nb.get("star") and lv <= 4:  # LaTeX numbers sections, subsections, subsubsections
                counters[lv] = counters.get(lv, 0) + 1
                counters.update({k: 0 for k in counters if k > lv})
                num = ".".join(str(counters.get(k, 0)) for k in range(top, lv + 1))
            where = f"{num} {title}".strip()
            if lv <= group:
                sections.append({"title": title, "num": num, "items": []})
        if ob and nb and ob["raw"] == nb["raw"] or x["kind"] == "comment":
            if nb:
                entries.append({"t": "same", "file": nb["file"], "raw": nb["raw"] + nb["sep"]})
            continue
        if x["kind"] in ("table", "figure"):
            ch, e = render_float_pair(ob, nb, where, lab)
        elif ob and nb and ob["key"] == nb["key"]:  # only comments or line breaks changed
            ch, e = None, {"t": "same", "file": nb["file"], "raw": nb["raw"] + nb["sep"]}
        else:
            ch, e = render_text_pair(ob, nb, where, lab)
        entries.append(e)
        if ch:
            nch += 1
            ch["id"] = f"c-{nch}"
            sections[-1]["items"].append(ch)
            if ch["kind"] in ("table", "figure"):
                floats.append(ch)
    # merge runs of unchanged source per file
    merged = []
    for e in entries:
        if e["t"] == "same" and merged and merged[-1]["t"] == "same" and merged[-1]["file"] == e["file"]:
            merged[-1]["raw"] += e["raw"]
        else:
            merged.append(e)
    write_page(a, [s for s in sections if s["items"]], floats, merged, fo, fn)


def change_html(c, lab):
    lh, rh = (html.escape(x) for x in lab)
    w = html.escape(c["where"])
    if c.get("blk"):
        k = c["kind"]
        return (f'<div class="cols change blk" id="{c["id"]}" data-h="{c["blk"]}"><div class="where">{w}'
                f'<button type="button" class="hk-x blk-x" aria-label="Discard all changes in this {k}" '
                f'data-tip="Discard all changes in this {k} (the caption has its own controls)">{ICONS["x"]}</button>'
                f'<button type="button" class="hk-undo" aria-label="Rejected; click to undo" data-tip="Rejected; click to undo">{ICONS["undo"]}</button></div>'
                f'<div class="side old" data-label="{lh}">{c["left"]}</div><div class="side new" data-label="{rh}">{c["right"]}</div></div>')
    return (f'<div class="cols change" id="{c["id"]}"><div class="where">{w}</div>'
            f'<div class="side old" data-label="{lh}">{c["left"]}</div><div class="side new" data-label="{rh}">{c["right"]}</div></div>')


def write_page(a, sections, floats, entries, fo, fn):
    lab = (a.old_label, a.new_label)
    out = Path(a.out).expanduser().resolve()
    title = a.title or f"{Path(a.new).name}: {a.old_label} \u2192 {a.new_label}"
    parts, menu_items, n_text = [], [], 0
    flt = lambda c: c["kind"] in ("table", "figure")
    for n, s in enumerate(sections, 1):
        items = [c for c in s["items"] if not flt(c)]
        if not items:
            continue
        n_text += len(items)
        num = f'<span class="secnum">{html.escape(s["num"])}</span>' if s["num"] else ""
        menu_items.append(f'<a href="#sec-{n}" data-jump="sec-{n}">{num}{html.escape(s["title"])}<span class="cnt">{len(items)}</span></a>')
        parts.append(f'<div class="topichead" id="sec-{n}"><h3>{num}{html.escape(s["title"])}</h3></div>'
                     f'<div class="diff"><div class="cols colhead"><div>{html.escape(lab[0])}</div><div>{html.escape(lab[1])}</div></div>'
                     + "".join(change_html(c, lab) for c in items) + "</div>")
    if not sections:
        parts.append(f'<p class="empty">No differences between the {html.escape(lab[0])} and the {html.escape(lab[1])} text.</p>')

    def float_label(c, n, kind):
        t = re.search(r'<td class="lab"[^>]*>(.*?)</td>', c["right"] + c["left"], re.S)
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>|\\[\(\)\[\]]", "", t.group(1)))).strip() if t else ""
        t = re.sub(r"\\[A-Za-z]+\*?|[{}]", "", t).strip()
        return (t[:70] + ("\u2026" if len(t) > 70 else "")) if t else f"{kind.title()} {n}: {c['where']}"

    def menu(page, label, cnt, items, all_label=None):
        mall = f'<a href="#{page}" data-jump="{page}" class="mall">{all_label}</a>' if all_label else ""
        return (f'<details class="menu" data-page="{page}"><summary aria-label="{label} menu">{label}'
                f'<span class="cnt">{cnt}</span><span class="car" aria-hidden="true">\u25be</span></summary>'
                f'<div class="mlist">{mall}{"".join(items)}</div></details>')
    menus = [menu("text", "Text", n_text, menu_items, "All changes")]
    panels = []
    for kind, label, page in (("table", "Tables", "tables"), ("figure", "Figures", "figs")):
        fl = [c for c in floats if c["kind"] == kind]
        if fl:
            links = [f'<a href="#{c["id"]}" data-jump="{c["id"]}">{html.escape(float_label(c, i, kind))}</a>' for i, c in enumerate(fl, 1)]
            menus.append(menu(page, label, len(fl), links, f"All {label.lower()}"))
            panels.append(f'<section class="panel-tab" id="{page}" data-tab="{page}"><div class="diff"><div class="cols colhead"><div>{html.escape(lab[0])}</div>'
                          f'<div>{html.escape(lab[1])}</div></div>' + "".join(change_html(c, lab) for c in fl) + "</div></section>")
    menus.append('<details class="menu direct" data-page="prio"><summary aria-label="High priority comments">High priority'
                 '<span class="cnt" id="prion">0</span></summary></details>')
    css = (HERE / "page.css").read_text()
    js = (HERE / "page.js").read_text().replace("/*ICONS*/", json.dumps({k: ICONS[k] for k in (
        "pencil", "check", "undo", "comment", "trash", "eraser", "saved", "saving", "offline", "done", "x", "flag", "circle", "reply", "context")}))
    key = hashlib.sha1(f"{out}|{Path(a.old).expanduser().resolve()}".encode()).hexdigest()[:12]
    page = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
            f"<title>{html.escape(title)}</title>",
            '<link rel="preconnect" href="https://fonts.googleapis.com">',
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&display=swap">',
            f'<link rel="stylesheet" href="{KATEX}katex.min.css" crossorigin="anonymous">',
            f'<script defer src="{KATEX}katex.min.js" crossorigin="anonymous"></script>',
            f'<script defer src="{KATEX}contrib/auto-render.min.js" crossorigin="anonymous" '
            'onload="window.pdMath&&window.pdMath(document.body)"></script>',
            f"<style>\n{css}</style>", "</head><body>",
            f'<header class="top"><div class="bar"><span class="ptitle">{html.escape(title)}</span>'
            f'<nav class="menus" aria-label="Sections">{"".join(menus)}</nav>'
            '<span class="tools">'
            '<button type="button" class="ibtn" id="undo" aria-label="Undo (Cmd-Z)" data-tip="Undo (Cmd-Z)" aria-disabled="true">'
            f'{ICONS["undo2"]}</button><button type="button" class="ibtn" id="redo" aria-label="Redo (Cmd-Y)" '
            f'data-tip="Redo (Cmd-Y or Cmd-Shift-Z)" aria-disabled="true">{ICONS["redo2"]}</button>'
            '<span id="save" aria-live="polite"></span>'
            '<button type="button" class="ibtn" id="rsl" aria-label="Resolved blocks and comments" '
            f'data-tip="Resolved blocks and comments">{ICONS["done"]}<span id="rsn"></span></button>'
            '<button type="button" class="ibtn" id="rvf" aria-pressed="false" aria-label="Show only blocks not yet reviewed" '
            f'data-tip="Show only blocks not yet reviewed">{ICONS["rvfilter"]}<span id="rvn"></span></button>'
            '<button type="button" class="ibtn" id="ctx" aria-pressed="false" aria-label="Show the full paragraphs" '
            f'data-tip="Showing full paragraphs; click to collapse unchanged context">{ICONS["context"]}</button>'
            '<button type="button" class="ibtn" id="reset" aria-label="Restore every rejected change" '
            f'data-tip="Restore every rejected change">{ICONS["reset"]}</button>'
            '<button class="theme ibtn" id="theme" type="button" aria-label="Light or dark" data-tip="Light or dark">'
            f'<span class="i-moon">{ICONS["moon"]}</span><span class="i-sun">{ICONS["sun"]}</span></button>'
            '</span></div></header><main>',
            f'<section class="panel-tab" id="text" data-tab="text">{"".join(parts)}</section>',
            *panels,
            '<section class="panel-tab" id="prio" data-tab="prio"></section>',
            '<section class="panel-tab" id="resolved" data-tab="resolved"></section>',
            json_tag("hunk-data", HUNKS), json_tag("edit-data", EDITS), json_tag("fx-data", {}),
            json_tag("page-data", {"key": key, "fmt": FMT, "old": lab[0], "new": lab[1], "page": out.name, "user": getattr(a, "user", "") or ""}),
            json_tag("doc-data", {"fmt": fn, "old_fmt": fo, "old": str(Path(a.old).expanduser().resolve()),
                                  "new": str(Path(a.new).expanduser().resolve()), "dir": Path(a.new).expanduser().is_dir(),
                                  "entries": entries}),
            f'<p class="foot">Built by build_paper_diff.py from {html.escape(str(a.old))} and {html.escape(str(a.new))}.</p></main>',
            f"<script>\n{js}</script></body></html>"]
    out.write_text("\n".join(page))
    # the two files the page reads on load, created empty so the first load has nothing missing (never overwritten)
    for suffix, empty in ((".edits.json", {"v": 2, "page": out.name, "updated": None, "units": {}, "comments": {}, "archived": []}),
                          (".agent.json", {"patches": []})):
        f = out.with_name(out.stem + suffix)
        if not f.exists():
            f.write_text(json.dumps(empty, indent=1) + "\n")
    print(f"wrote {out}: {n_text} changes in {len(sections)} sections, {len(EDITS)} edit units, {len(HUNKS)} hunks")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", required=True, help="base version: .md, .txt, .tex file or folder of .tex files")
    ap.add_argument("--new", required=True, help="proposed version, same kinds")
    ap.add_argument("--out", required=True, help="page to write (PAGE.html); edits are saved beside it")
    ap.add_argument("--title")
    ap.add_argument("--old-label", default="Base")
    ap.add_argument("--new-label", default="Proposed")
    ap.add_argument("--user", default="You", help="your name on your comments and replies")
    build(ap.parse_args())


if __name__ == "__main__":
    main()
