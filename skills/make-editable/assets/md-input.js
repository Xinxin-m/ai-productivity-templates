/* md-input: a small Markdown comment box with no dependencies, shared by make-editable and the editors.
   What you type renders as you type: "- " or "* " starts a bullet, "1. " a numbered item, Return continues the list,
   Return on an empty item ends it, Tab and Shift+Tab indent and outdent, Backspace at the start of an item turns it
   back into text, and **bold**, *italic*, `code` and [text](url) render inline. value() returns Markdown text.
   MdInput.render(md) turns stored Markdown into safe HTML for display. */
window.MdInput = window.MdInput || (() => {
  'use strict';
  const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const safeUrl = u => !/^[a-z][a-z\d+.-]*:/i.test(u) || /^(https?|mailto):/i.test(u);
  const ALNUM = /[\p{L}\p{N}]/u;

  // ---------- Markdown to HTML ----------
  const ITEM = /^( *)([-*+]|\d{1,9}[.)])(?: +(.*))?$/;
  const BLOCK_START = /^ {0,3}(#{1,6} |>|```|~~~)/;
  function emphasis(s, i) {
    const c = s[i], n = s[i + 1] === c ? 2 : 1, d = c.repeat(n);
    if (!s[i + n] || /\s/.test(s[i + n]) || (c === '_' && ALNUM.test(s[i - 1] || ''))) return null;
    for (let j = i + n + 1; j < s.length; j++) {
      if (s[j] === '\\') { j++; continue; }
      if (s.startsWith(d, j) && s[j + n] !== c && s[j - 1] !== c && !/\s/.test(s[j - 1]) && !(c === '_' && ALNUM.test(s[j + n] || ''))) {
        const tag = n === 2 ? 'strong' : 'em';
        return [`<${tag}>${inline(s.slice(i + n, j))}</${tag}>`, j + n];
      }
    }
    return null;
  }
  function inline(s) {
    let out = '';
    for (let i = 0, m; i < s.length;) {
      const c = s[i], rest = s.slice(i);
      if (c === '\\' && /[!-/:-@[-`{-~]/.test(s[i + 1] || '')) { out += esc(s[i + 1]); i += 2; continue; }
      if (c === '\n') { out += '<br>'; i++; continue; }
      if (c === '`' && (m = rest.match(/^(`+)([^]*?[^`])\1(?!`)/))) { out += `<code>${esc(m[2].replace(/^ ([^]*) $/, '$1'))}</code>`; i += m[0].length; continue; }
      if (c === '[' && (m = rest.match(/^\[((?:\\.|[^\\\]\n])+)\]\(([^()\s]+)\)/)) && safeUrl(m[2])) {
        out += `<a href="${esc(m[2])}" target="_blank" rel="noopener noreferrer">${inline(m[1])}</a>`; i += m[0].length; continue;
      }
      if ((c === '*' || c === '_') && (m = emphasis(s, i))) { out += m[0]; i = m[1]; continue; }
      out += esc(c); i++;
    }
    return out;
  }
  function listHtml(lines, i) {
    const first = lines[i].match(ITEM), ordered = /\d/.test(first[2]), start = parseInt(first[2], 10);
    const items = [];
    let body = null, width = 0, blank = false;
    for (; i < lines.length; i++) {
      const line = lines[i], m = line.match(ITEM), indent = line.match(/^ */)[0].length;
      if (m && (!body || indent < width)) {
        if (/\d/.test(m[2]) !== ordered) break;
        body = [m[3] || ''];
        items.push(body);
        const gap = m[3] ? line.slice(indent + m[2].length).match(/^ +/)[0].length : 1;
        width = indent + m[2].length + (gap > 4 ? 1 : gap);
        blank = false;
      } else if (!line.trim()) { blank = true; body.push(''); }
      else if (indent >= width) { body.push(line.slice(width)); blank = false; }
      else if (!blank && !ITEM.test(line) && !BLOCK_START.test(line)) body.push(line.trim());
      else break;
    }
    const html = items.map(b => {
      while (b.length && !b[b.length - 1].trim()) b.pop();
      let k = 0;
      const text = [];
      for (; k < b.length && !ITEM.test(b[k]) && !BLOCK_START.test(b[k]); k++) if (b[k].trim()) text.push(b[k].trim());
      return `<li>${inline(text.join('\n'))}${blocksHtml(b.slice(k))}</li>`;
    }).join('');
    const tag = ordered ? 'ol' : 'ul';
    return [`<${tag}${ordered && start !== 1 ? ` start="${start}"` : ''}>${html}</${tag}>`, i];
  }
  function blocksHtml(lines) {
    let out = '', para = [], m;
    const flush = () => { if (para.length) out += `<p>${inline(para.join('\n'))}</p>`; para = []; };
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      if (!line.trim()) { flush(); continue; }
      if ((m = line.match(/^ {0,3}(`{3,}|~{3,})/))) {
        flush();
        const body = [];
        for (i++; i < lines.length && !lines[i].trimStart().startsWith(m[1]); i++) body.push(lines[i]);
        out += `<pre><code>${esc(body.join('\n'))}</code></pre>`;
      } else if ((m = line.match(/^ {0,3}(#{1,6}) +(.*?)(?: +#+)? *$/))) {
        flush();
        out += `<h${m[1].length}>${inline(m[2])}</h${m[1].length}>`;
      } else if (/^ {0,3}>/.test(line)) {
        flush();
        const body = [];
        for (; i < lines.length && /^ {0,3}>/.test(lines[i]); i++) body.push(lines[i].replace(/^ {0,3}> ?/, ''));
        i--;
        out += `<blockquote>${blocksHtml(body)}</blockquote>`;
      } else if ((m = line.match(ITEM)) && (m[3] || !para.length)) {
        flush();
        const [html, next] = listHtml(lines, i);
        out += html;
        i = next - 1;
      } else para.push(line.trim());
    }
    flush();
    return out;
  }
  const render = md => blocksHtml(String(md || '').replace(/\r\n?/g, '\n').replace(/\t/g, '    ').split('\n'));

  // ---------- editor DOM to Markdown ----------
  const BLOCKS = new Set(['p', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'li', 'pre', 'blockquote']);
  const isList = n => n?.nodeType === 1 && (n.localName === 'ul' || n.localName === 'ol');
  const isBlock = n => n?.nodeType === 1 && BLOCKS.has(n.localName);
  const escText = t => t.replace(/_/g, (u, k) => ALNUM.test(t[k - 1] || '') && ALNUM.test(t[k + 1] || '') ? u : '\\_')
    .replace(/[\\*`]/g, '\\$&').replace(/\](?=\()/g, '\\]').replace(/<(?=[a-z/!?])/gi, '\\<');
  const escStart = t => t.split('\n').map(l => l.replace(/^(\s*)(?:([-+>]|#{1,6})|(\d+)([.)]))(?=\s|$)/,
    (_, sp, mark, num, dot) => num ? `${sp}${num}\\${dot}` : `${sp}\\${mark}`)).join('\n');
  const wrap = (d, s) => { const m = s.match(/^(\s*)([^]*?)(\s*)$/); return m[2] ? m[1] + d + m[2] + d + m[3] : s; };
  function codeSpan(t) {
    const fence = '`'.repeat(Math.max(0, ...(t.match(/`+/g) || []).map(x => x.length)) + 1);
    const pad = /^`|`$/.test(t) ? ' ' : '';
    return fence + pad + t + pad + fence;
  }
  function inlineMd(nodes) {
    let s = '';
    for (const n of nodes) {
      if (n.nodeType === 3) { s += escText(n.data.replace(/\u200b/g, '').replace(/\u00a0/g, ' ')); continue; }
      if (n.nodeType !== 1) continue;
      const tag = n.localName;
      if (tag === 'br') s += '\n';
      else if (tag === 'code') s += codeSpan(n.textContent);
      else {
        const inner = inlineMd(n.childNodes);
        if (tag === 'a' && n.getAttribute('href')) s += `[${inner}](${n.getAttribute('href').replace(/[()\s]/g, encodeURIComponent)})`;
        else if (tag === 'strong' || tag === 'b') s += wrap('**', inner);
        else if (tag === 'em' || tag === 'i') s += wrap('*', inner);
        else s += inner;
      }
    }
    return s;
  }
  function partsMd(parent) {
    const parts = [];
    let inl = [];
    const flush = () => { const t = inlineMd(inl).replace(/\n+$/, ''); if (t.trim()) parts.push(escStart(t)); inl = []; };
    for (const n of parent.childNodes) {
      if (!isBlock(n)) { inl.push(n); continue; }
      flush();
      const md = blockMd(n);
      if (md.trim()) parts.push(md);
    }
    flush();
    return parts;
  }
  function listMd(list) {
    const ordered = list.localName === 'ol';
    let n = parseInt(list.getAttribute('start'), 10) || 1;
    const out = [];
    for (const li of list.children) {
      const body = partsMd(li).join('\n');
      if (!body.trim()) continue;
      const marker = ordered ? `${n++}. ` : '- ', pad = ' '.repeat(marker.length);
      out.push(body.split('\n').map((l, k) => k ? (l ? pad + l : '') : (marker + l).trimEnd()).join('\n'));
    }
    return out.join('\n');
  }
  function blockMd(el) {
    const tag = el.localName;
    if (tag === 'ul' || tag === 'ol') return listMd(el);
    if (tag === 'pre') {
      const t = el.textContent.replace(/\n$/, ''), fence = t.includes('```') ? '~~~' : '```';
      return `${fence}\n${t}\n${fence}`;
    }
    if (tag === 'blockquote') return partsMd(el).join('\n\n').split('\n').map(l => l ? '> ' + l : '>').join('\n');
    if (/^h\d$/.test(tag)) return '#'.repeat(+tag[1]) + ' ' + inlineMd(el.childNodes).replace(/\s+/g, ' ').trim();
    return partsMd(el).join(tag === 'li' ? '\n' : '\n\n');
  }
  const toMarkdown = el => partsMd(el).join('\n\n').replace(/\n{3,}/g, '\n\n').trim();

  // ---------- the editor ----------
  const CSS = `.md-input{white-space:pre-wrap;overflow-wrap:anywhere;outline:none;cursor:text;position:relative}
.md-input.is-empty::before{content:attr(data-placeholder);position:absolute;pointer-events:none;opacity:.55}
.md-text>:first-child{margin-top:0}.md-text>:last-child{margin-bottom:0}
.md-text :is(p,ul,ol,pre,blockquote,h1,h2,h3,h4,h5,h6){margin:0 0 .5em}
.md-text :is(ul,ol){padding-left:1.6em}.md-text li>:is(ul,ol){margin:0}.md-text li{margin:0;display:list-item}
.md-text ul{list-style:disc}.md-text ul ul{list-style:circle}.md-text ul ul ul{list-style:square}.md-text ol{list-style:decimal}
.md-text code{font:.9em/1.4 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:rgba(127,127,127,.16);border-radius:3px;padding:.05em .3em}
.md-text pre{white-space:pre-wrap;background:rgba(127,127,127,.12);padding:.5em .7em;border-radius:4px}.md-text pre code{background:none;padding:0}
.md-text a{color:inherit;text-decoration:underline;text-underline-offset:2px}
.md-text blockquote{margin-left:0;padding-left:.8em;border-left:2px solid rgba(127,127,127,.45)}
.md-text :is(h1,h2,h3,h4,h5,h6){font-size:1.05em;font-weight:650}.md-text strong{font-weight:650}`;
  function addStyle(root) {
    if (root.nodeType !== 9 && root.nodeType !== 11) return;
    const target = root.nodeType === 9 ? root.head : root;
    if (target.querySelector('style[data-md-input]')) return;
    const s = document.createElement('style');
    s.dataset.mdInput = '';
    s.textContent = CSS;
    target.append(s);
  }

  const HOLDERS = new Set(['p', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'pre', 'div']);
  const ROOT_OK = new Set(['p', 'ul', 'ol', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'pre', 'blockquote']);
  const indexOf = n => Array.prototype.indexOf.call(n.parentNode.childNodes, n);
  const inlineNodes = h => { const out = []; for (const n of h.childNodes) { if (isList(n)) break; out.push(n); } return out; };
  const hasInline = h => inlineNodes(h).some(n => n.nodeType === 3 ? n.length > 0 : n.localName !== 'md-caret');

  function mount(host, {value = '', placeholder = '', label = 'Comment', onInput = () => {}} = {}) {
    const el = document.createElement('div');
    el.className = 'md-input md-text';
    el.contentEditable = 'true';
    el.setAttribute('role', 'textbox');
    el.setAttribute('aria-multiline', 'true');
    el.setAttribute('aria-label', label);
    el.dataset.placeholder = placeholder;
    host.append(el);
    addStyle(el.getRootNode());
    let undo = [], redo = [], last = null, lastKind = '', lastAt = 0, composing = false, exitFrom = null, initial = value, initialHtml = '';

    // Selection, also inside a shadow root (Chrome: root.getSelection; Safari and Firefox: getComposedRanges).
    const selection = () => { const r = el.getRootNode(); return r.getSelection ? r.getSelection() : document.getSelection(); };
    function range() {
      const s = selection(), root = el.getRootNode();
      if (!s || !s.rangeCount) return null;
      let r = s.getRangeAt(0);
      if (root.nodeType !== 9 && !root.getSelection && s.getComposedRanges) {
        let rs;
        try { rs = s.getComposedRanges({shadowRoots: [root]}); } catch { rs = s.getComposedRanges(root); }
        if (!rs[0]) return null;
        r = document.createRange();
        r.setStart(rs[0].startContainer, rs[0].startOffset);
        r.setEnd(rs[0].endContainer, rs[0].endOffset);
      }
      return el.contains(r.startContainer) && el.contains(r.endContainer) ? r : null;
    }
    const select = (n, o, n2 = n, o2 = o) => selection().setBaseAndExtent(n, o, n2, o2);
    function caretAtEnd(node) {
      const w = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
      let t = null;
      for (let n; (n = w.nextNode());) t = n;
      if (t) select(t, t.length); else select(holderOf(node.querySelector('br')) || node, 0);
    }
    function holderOf(node) {
      for (let n = node; n && n !== el; n = n.parentNode) if (n.nodeType === 1 && HOLDERS.has(n.localName)) return n;
      return null;
    }
    function textBefore(h, r) {
      const t = document.createRange();
      t.setStart(h, 0);
      t.setEnd(r.startContainer, r.startOffset);
      return t;
    }
    const atStart = (h, r) => { const t = textBefore(h, r); return !t.toString().replace(/\u200b/g, '') && !t.cloneContents().querySelector('br,img'); };

    // Caret as a position in the text, for undo snapshots: characters, line breaks and block starts each count one.
    function offsetOf(node, off) {
      const r = document.createRange();
      r.setStart(el, 0);
      r.setEnd(node, off);
      const f = r.cloneContents();
      let n = 0;
      const w = document.createTreeWalker(f, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
      for (let x; (x = w.nextNode());) n += x.nodeType === 3 ? x.length : x.localName === 'br' || HOLDERS.has(x.localName) ? 1 : 0;
      return n;
    }
    function pointAt(pos) {
      const w = document.createTreeWalker(el, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
      let at = [el, 0];
      for (let x; (x = w.nextNode());) {
        if (x.nodeType === 3) { if (pos <= x.length) return [x, pos]; pos -= x.length; at = [x, x.length]; }
        else if (x.localName === 'br') { if (pos === 0) return [x.parentNode, indexOf(x)]; pos -= 1; at = [x.parentNode, indexOf(x) + 1]; }
        else if (HOLDERS.has(x.localName)) { pos -= 1; if (pos <= 0) return [x, 0]; }
      }
      return at;
    }
    function snapshot() {
      const r = range();
      return {html: el.innerHTML, a: r ? offsetOf(r.startContainer, r.startOffset) : 0, b: r ? offsetOf(r.endContainer, r.endOffset) : 0};
    }
    function restore(s) {
      el.innerHTML = s.html;
      const [n1, o1] = pointAt(s.a), [n2, o2] = pointAt(s.b);
      select(n1, o1, n2, o2);
      changed();
    }
    function record(kind) {
      const now = Date.now(), snap = snapshot();
      if (snap.html !== last.html) {
        if (!(kind === 'type' && lastKind === 'type' && now - lastAt < 1000)) { undo.push(last); if (undo.length > 200) undo.shift(); }
        redo = [];
        lastKind = kind;
        lastAt = now;
      }
      last = snap;
    }
    function step(from, to) {
      if (!from.length) return;
      to.push(snapshot());
      last = from.pop();
      lastKind = '';
      restore(last);
    }

    // Structure: blocks at the top, li inside lists, one list per run, a <br> in every empty block.
    function needsTidy() {
      for (const n of el.childNodes) if (!(n.nodeType === 1 && ROOT_OK.has(n.localName))) return true;
      if (el.querySelector('span,font,div') || !el.firstChild) return true;
      for (const l of el.querySelectorAll('ul,ol')) {
        if (!l.firstElementChild || [...l.childNodes].some(c => c.localName !== 'li')) return true;
        if (l.nextSibling?.localName === l.localName) return true;
      }
      for (const h of el.querySelectorAll('p,li,h1,h2,h3,h4,h5,h6,pre')) if (!hasInline(h)) return true;
      return false;
    }
    function tidy() {
      el.querySelectorAll('span,font').forEach(s => s.replaceWith(...s.childNodes));
      el.querySelectorAll('div').forEach(d => {
        if ([...d.childNodes].some(isBlock)) d.replaceWith(...d.childNodes);
        else { const p = document.createElement('p'); p.append(...d.childNodes); d.replaceWith(p); }
      });
      let run = null;
      for (const n of [...el.childNodes]) {
        if (n.nodeType === 1 && ROOT_OK.has(n.localName)) { run = null; continue; }
        if (n.nodeType === 3 && !n.length) { n.remove(); continue; }
        if (!run) { run = document.createElement('p'); n.before(run); }
        run.append(n);
      }
      for (const l of el.querySelectorAll('ul,ol')) {
        for (const c of [...l.childNodes]) {
          if (c.localName === 'li') continue;
          const prev = c.previousElementSibling;
          if (isList(c) && prev?.localName === 'li') prev.append(c);
          else if (c.nodeType === 3 && !c.data.trim()) c.remove();
          else { const li = document.createElement('li'); c.replaceWith(li); li.append(c); }
        }
      }
      for (const l of [...el.querySelectorAll('ul,ol')].reverse()) {
        while (l.nextSibling?.localName === l.localName) { const next = l.nextSibling; l.append(...next.childNodes); next.remove(); }
        if (!l.firstElementChild) l.remove();
      }
      for (const h of el.querySelectorAll('p,li,h1,h2,h3,h4,h5,h6,pre')) {
        if (hasInline(h)) continue;
        const br = document.createElement('br');
        const after = inlineNodes(h).pop();
        if (after) after.after(br); else h.prepend(br);
      }
      if (!el.firstChild) el.innerHTML = '<p><br></p>';
    }
    function withCaret(fn) {
      const r = range();
      let mark = null;
      if (r) {
        mark = document.createElement('md-caret');
        const c = r.cloneRange();
        c.collapse(true);
        c.insertNode(mark);
      }
      fn(mark);
      tidy();
      if (!mark?.isConnected) return;
      const prev = mark.previousSibling, next = mark.nextSibling, parent = mark.parentNode, at = indexOf(mark);
      mark.remove();
      if (prev?.nodeType === 3) {
        const k = prev.length;
        if (next?.nodeType === 3) { prev.appendData(next.data); next.remove(); }
        select(prev, k);
      } else if (next?.nodeType === 3) select(next, 0);
      else select(parent, at);
    }
    const fill = h => { if (!hasInline(h)) h.prepend(document.createElement('br')); };

    // List operations.
    function toParagraph(li) {
      const list = li.parentNode, items = [...list.children], rest = items.slice(items.indexOf(li) + 1);
      const p = document.createElement('p'), nested = [];
      for (const n of [...li.childNodes]) (isList(n) ? nested.push(n) : p.append(n));
      const tail = [];
      if (rest.length) {
        const more = document.createElement(list.localName);
        if (list.localName === 'ol') more.setAttribute('start', (parseInt(list.getAttribute('start'), 10) || 1) + items.indexOf(li) + 1);
        more.append(...rest);
        tail.push(more);
      }
      list.after(p, ...nested, ...tail);
      li.remove();
      if (!list.children.length) list.remove();
      fill(p);
    }
    function outdent(li) {
      const list = li.parentNode, parent = list.parentNode;
      if (parent?.localName !== 'li') return toParagraph(li);
      const rest = [...list.children].slice([...list.children].indexOf(li) + 1);
      if (rest.length) { const sub = document.createElement(list.localName); sub.append(...rest); li.append(sub); }
      parent.after(li);
      if (!list.children.length) list.remove();
    }
    function indent(li) {
      const prev = li.previousElementSibling, tag = li.parentNode.localName;
      if (!prev) return;
      let sub = prev.lastElementChild;
      if (sub?.localName !== tag) { sub = document.createElement(tag); prev.append(sub); }
      sub.append(li);
    }
    function split(h, r, tag) {
      const tail = document.createRange();
      tail.setStart(r.startContainer, r.startOffset);
      const nested = h.localName === 'li' ? [...h.childNodes].find(isList) : null;
      if (nested) tail.setEndBefore(nested); else tail.setEnd(h, h.childNodes.length);
      const nh = document.createElement(tag);
      nh.append(tail.extractContents());
      for (let n = nested; n;) { const next = n.nextSibling; nh.append(n); n = next; }
      h.after(nh);
      for (const x of [h, nh]) {
        const nodes = inlineNodes(x);
        if (!nodes.some(n => n.nodeType === 3 ? n.data.replace(/\u200b/g, '') : n.localName !== 'br')) nodes.forEach(n => n.remove());
        fill(x);
      }
      return nh;
    }
    const emptyItem = li => !inlineNodes(li).some(n => n.nodeType === 3 ? n.data.replace(/\u200b/g, '').trim() : n.localName !== 'br');

    function enter() {
      let r = range();
      if (!r) return;
      if (!r.collapsed) { r.deleteContents(); r = range(); }
      const h = holderOf(r.startContainer);
      if (!h) return;
      if (h.localName === 'pre') { insertText('\n'); return; }
      if (h.localName === 'li' && emptyItem(h)) return withCaret(() => outdent(h));
      if (h.localName === 'p' && h.parentNode.localName === 'blockquote' && !h.textContent.trim()) {
        return withCaret(() => { const q = h.parentNode; q.after(h); if (!q.children.length) q.remove(); });
      }
      const atEnd = (() => { const t = document.createRange(); t.setStart(r.endContainer, r.endOffset); t.setEnd(h, h.childNodes.length); return !t.toString(); })();
      const nh = split(h, r, /^h\d$/.test(h.localName) && atEnd ? 'p' : h.localName === 'div' ? 'p' : h.localName);
      tidy();
      select(nh, 0);
      exitFrom = null;
    }
    function backspace() {
      const r = range();
      if (!r || !r.collapsed) return false;
      const h = holderOf(r.startContainer);
      if (!h || !atStart(h, r)) return false;
      if (h.localName === 'li') { withCaret(() => outdent(h)); return true; }
      if (/^(h\d|pre)$/.test(h.localName)) {
        withCaret(() => { const p = document.createElement('p'); p.append(...h.childNodes); h.replaceWith(p); });
        return true;
      }
      if (h.parentNode.localName === 'blockquote' && !h.previousElementSibling) {
        withCaret(() => { const q = h.parentNode; q.before(h); if (!q.children.length) q.remove(); });
        return true;
      }
      let prev = h.previousElementSibling;
      if (!prev) return false;
      while (isList(prev) || prev.localName === 'blockquote') prev = prev.lastElementChild;
      if (prev.localName === 'li') while (isList(prev.lastElementChild)) prev = prev.lastElementChild.lastElementChild;
      withCaret(mark => {
        const keep = inlineNodes(prev);
        if (!keep.some(n => n.nodeType === 3 ? n.length : n.localName !== 'br')) keep.forEach(n => n.remove());
        const moved = [...h.childNodes].filter(n => !(n.localName === 'br' && n === h.lastChild && n !== h.firstChild && !mark));
        const nested = prev.localName === 'li' ? [...prev.childNodes].find(isList) : null;
        for (const n of moved) prev.insertBefore(n, nested);
        h.remove();
      });
      return true;
    }
    function tab(shift) {
      const r = range();
      const h = r && holderOf(r.startContainer);
      const li = h?.localName === 'li' ? h : h?.closest('li');
      if (!li || !el.contains(li)) return false;
      withCaret(() => (shift ? outdent(li) : indent(li)));
      return true;
    }
    function insertText(text) {
      const r = range();
      if (!r) return;
      r.deleteContents();
      const t = document.createTextNode(text);
      r.insertNode(t);
      select(t, t.length);
    }

    // Input rules, run after the browser inserted the typed character.
    const INLINE_RULES = [
      [/(^|\s)\*\*([^*\s](?:[^*]*[^*\s])?)\*\*$/, 'strong'],
      [/(^|\s)__([^_\s](?:[^_]*[^_\s])?)__$/, 'strong'],
      [/(^|[\s(])\*([^*\s](?:[^*]*[^*\s])?)\*$/, 'em'],
      [/(^|[\s(])_([^_\s](?:[^_]*[^_\s])?)_$/, 'em'],
      [/(^|[^`\\])`([^`]+)`$/, 'code'],
      [/(^|[^\\])\[([^\]\n]+)\]\(([^()\s]+)\)$/, 'a'],
    ];
    function inputRules(data) {
      const r = range();
      if (!r || !r.collapsed || r.startContainer.nodeType !== 3) return false;
      const node = r.startContainer, off = r.startOffset, h = holderOf(node);
      if (!h) return false;
      const ch = data.slice(-1);
      if (/[ \u00a0]/.test(ch) && h.localName === 'p' && (h.parentNode === el || h.parentNode.localName === 'blockquote')) {
        const m = textBefore(h, r).toString().match(/^([-*+]|(\d{1,9})[.)])[ \u00a0]$/);
        if (m) {
          withCaret(mark => {
            const t = document.createRange();
            t.setStart(h, 0);
            t.setEndBefore(mark);
            t.deleteContents();
            const tag = m[2] ? 'ol' : 'ul', list = document.createElement(tag), li = document.createElement('li');
            if (m[2] && +m[2] !== 1) list.setAttribute('start', +m[2]);
            li.append(...h.childNodes);
            list.append(li);
            h.replaceWith(list);
          });
          return true;
        }
      }
      if (!'*_`)'.includes(ch) || node.parentNode.closest('code')) return false;
      const before = node.data.slice(0, off);
      for (const [re, tag] of INLINE_RULES) {
        const m = before.match(re);
        if (!m || (tag === 'a' && !safeUrl(m[3]))) continue;
        const t = document.createRange();
        t.setStart(node, m.index + m[1].length);
        t.setEnd(node, off);
        t.deleteContents();
        const e = document.createElement(tag);
        e.textContent = m[2];
        if (tag === 'a') e.href = m[3];
        t.insertNode(e);
        select(e.parentNode, indexOf(e) + 1);
        exitFrom = e;
        return true;
      }
      return false;
    }
    // After a rule (and always at the end of code or a link) the next character goes outside the element.
    function typeOutside(data) {
      const r = range();
      if (!r || !r.collapsed) return false;
      const {startContainer: c, startOffset: o} = r;
      let e = c.nodeType === 1 ? c.childNodes[o - 1] : o === 0 ? c.previousSibling : null;
      if (!e && c.nodeType === 3 && o === c.length) e = c.parentNode.closest('code,a,strong,em');
      if (e?.nodeType !== 1 || !el.contains(e) || (e !== exitFrom && !/^(code|a)$/.test(e.localName))) return false;
      if (c.nodeType === 3 && o === c.length && !(e.contains(c) && !c.nextSibling)) return false;
      const next = e.nextSibling;
      if (next?.nodeType === 3) { next.insertData(0, data); select(next, data.length); }
      else { const t = document.createTextNode(data); e.after(t); select(t, t.length); }
      exitFrom = null;
      return true;
    }

    function paste(text) {
      const r = range();
      if (!r) return;
      r.deleteContents();
      const tpl = document.createElement('template');
      tpl.innerHTML = render(text);
      const blocks = [...tpl.content.childNodes];
      if (!blocks.length) return;
      const h = holderOf(r.startContainer);
      if (blocks.length === 1 && blocks[0].localName === 'p') {
        const nodes = [...blocks[0].childNodes], f = document.createDocumentFragment();
        f.append(...nodes);
        r.insertNode(f);
        const lastNode = nodes[nodes.length - 1];
        if (lastNode.nodeType === 3) select(lastNode, lastNode.length); else select(lastNode.parentNode, indexOf(lastNode) + 1);
        return;
      }
      let after;
      if (h?.localName === 'li' && blocks.length === 1 && isList(blocks[0])) {
        const nh = split(h, r, 'li'), items = [...blocks[0].children];
        h.after(...items);
        for (const x of [h, nh]) if (emptyItem(x) && !x.querySelector('ul,ol')) x.remove();
        after = items[items.length - 1];
      } else {
        let top = h || r.startContainer;
        while (top.parentNode && top.parentNode !== el) top = top.parentNode;
        if (top === el) { el.append(...blocks); after = blocks[blocks.length - 1]; }
        else if (top === h && h.parentNode === el) {
          const nh = split(h, r, 'p');
          h.after(...blocks);
          for (const x of [h, nh]) if (!x.textContent.trim()) x.remove();
          after = blocks[blocks.length - 1];
        } else { top.after(...blocks); after = blocks[blocks.length - 1]; }
      }
      tidy();
      caretAtEnd(after.isConnected ? after : el);
    }

    function changed() {
      el.classList.toggle('is-empty', el.children.length === 1 && el.firstElementChild.localName === 'p' && !el.textContent);
      onInput();
    }
    function afterChange(kind) {
      if (needsTidy()) withCaret(() => {});
      record(kind);
      changed();
    }

    const on = (type, fn) => el.addEventListener(type, fn);
    on('keydown', e => {
      if (e.isComposing || e.keyCode === 229) return;
      const mod = e.metaKey || e.ctrlKey, k = e.key.toLowerCase();
      if (mod && !e.altKey && (k === 'z' || (k === 'y' && e.ctrlKey))) { e.preventDefault(); if (k === 'y' || e.shiftKey) step(redo, undo); else step(undo, redo); return; }
      if (k === 'tab' && !mod && !e.altKey && tab(e.shiftKey)) { e.preventDefault(); afterChange('edit'); }
      if (k.startsWith('arrow') || k === 'home' || k === 'end') exitFrom = null;
    });
    on('beforeinput', e => {
      const type = e.inputType;
      if (type === 'historyUndo' || type === 'historyRedo') { e.preventDefault(); if (type === 'historyUndo') step(undo, redo); else step(redo, undo); return; }
      if (e.isComposing || composing) return;
      if (type === 'insertParagraph') { e.preventDefault(); enter(); afterChange('edit'); }
      else if (type === 'deleteContentBackward' && backspace()) { e.preventDefault(); afterChange('edit'); }
      else if (type === 'insertText' && e.data && typeOutside(e.data)) { e.preventDefault(); afterChange('type'); }
    });
    on('input', e => {
      if (e.isComposing || composing) return;
      afterChange(/^(insertText|deleteContentBackward)$/.test(e.inputType) ? 'type' : 'edit');
      if (e.inputType === 'insertText' && e.data && inputRules(e.data)) afterChange('rule');
    });
    on('compositionstart', () => { composing = true; });
    on('compositionend', () => { composing = false; afterChange('type'); });
    on('paste', e => {
      const text = e.clipboardData?.getData('text/plain');
      e.preventDefault();
      if (text) { paste(text); afterChange('edit'); }
    });
    on('drop', e => e.preventDefault());
    on('pointerdown', () => { exitFrom = null; });

    function set(md) {
      initial = md || '';
      el.innerHTML = render(initial);
      tidy();
      initialHtml = el.innerHTML;
      undo = [];
      redo = [];
      lastKind = '';
      last = {html: el.innerHTML, a: 0, b: 0};
      el.classList.toggle('is-empty', !el.textContent && el.children.length === 1);
    }
    set(value);
    return {
      el,
      value: () => el.innerHTML === initialHtml ? initial : toMarkdown(el),
      setValue: md => { set(md); onInput(); },
      focus: () => { el.focus({preventScroll: true}); caretAtEnd(el.lastElementChild || el); el.scrollIntoView?.({block: 'nearest'}); },
      setReadOnly: ro => { el.contentEditable = ro ? 'false' : 'true'; },
    };
  }

  return {mount, render, toMarkdown, css: CSS};
})();
