/* make-editable: edit rendered text in place, comment on or delete a block from its side controls,
   highlight (H) and comment (C) on a selection, write comments in live Markdown (md-input.js),
   switch light and dark, start a deck's slideshow, and show definitions of defined terms on hover, focus or tap. */
(() => {
  'use strict';
  if (window.__makeEditable) return;
  const doc = document, html = doc.documentElement;
  const config = JSON.parse(doc.currentScript?.dataset.config || '{}');
  const ME = window.__makeEditable = {terms: 0, markMs: 0};

  const BLOCK = 'p,li,h1,h2,h3,h4,h5,h6,td,th,dt,dd,figcaption,caption,blockquote';
  const NO_EDIT = 'a[href^="#"],nav,button,input,textarea,select,option,summary,label,svg,math,canvas,video,audio,iframe,pre,script,style,[contenteditable]:not([data-me-editing])';
  const NO_MARK = 'h1,h2,h3,h4,h5,h6,script,style,noscript,template,textarea,input,select,option,button,a,code,pre,kbd,samp,svg,math,canvas,iframe,video,audio,dfn,me-term,[contenteditable],#me-host';
  const NO_TEXT = 'script,style,noscript,template,textarea';
  const ICON = {
    edit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13.5 6.5 4 4"/></svg>',
    comment: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 5h14v10H10l-4 4v-4H5z"/></svg>',
    moon: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>',
    trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M6 6l1 14h10l1-14"/><path d="M10 11v6M14 11v6"/></svg>',
    play: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>',
    sun: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
  };

  const norm = s => s.replace(/\s+/g, ' ').trim();
  const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const escRe = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const ready = fn => doc.readyState === 'loading' ? doc.addEventListener('DOMContentLoaded', fn, {once: true}) : fn();
  const loaded = fn => doc.readyState === 'complete' ? fn() : addEventListener('load', fn, {once: true});
  const SLICE_MS = 30;
  const idle = fn => (window.requestIdleCallback ? requestIdleCallback(fn, {timeout: 400}) : setTimeout(fn, 30));
  const store = {
    get(key, fallback) { try { const v = localStorage.getItem('make-editable:' + key); return v === null ? fallback : JSON.parse(v); } catch { return fallback; } },
    set(key, value) { try { localStorage.setItem('make-editable:' + key, JSON.stringify(value)); } catch { /* storage disabled: the choice lasts for this visit */ } },
  };
  function textOf(el) {
    if (!el.querySelector(NO_TEXT)) return norm(el.textContent);
    let s = '';
    const w = doc.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n; (n = w.nextNode());) if (!n.parentElement.closest(NO_TEXT)) s += n.data;
    return norm(s);
  }

  // ---------- controls (shadow root, so report CSS and scripts never see them) ----------
  let host, ui, $ = {};
  function buildUI() {
    host = doc.createElement('div');
    host.id = 'me-host';
    const shadow = host.attachShadow({mode: 'open'});
    const style = doc.createElement('style'), mdStyle = doc.createElement('style');
    style.textContent = doc.getElementById('me-style')?.textContent || '';
    mdStyle.dataset.mdInput = '';
    mdStyle.textContent = MdInput.css;
    ui = doc.createElement('div');
    ui.className = 'me-ui';
    ui.innerHTML = `
      <div class="bar" role="toolbar" aria-label="Editing" hidden>
        <span class="status" role="status"></span>
        <button class="undo" title="Undo the delete (Ctrl/Cmd+Z)" hidden>Undo</button>
        <button class="reload" hidden>Reload</button>
        <button class="edit" aria-pressed="true" title="Click any text to edit it. Enter or Esc finishes." hidden>${ICON.edit}Edit</button>
        <button class="slideshow" title="Present from this slide. Esc returns to editing." hidden>${ICON.play}Slideshow</button>
        <button class="comments" aria-expanded="false" title="Comments">${ICON.comment}<span class="count">0</span></button>
        <button class="theme"></button>
      </div>
      <div class="sel" role="toolbar" aria-label="Selected text" hidden>
        <button data-k="c" title="Comment (C)"><kbd>C</kbd>Comment</button><button data-k="h" title="Highlight (H)"><kbd>H</kbd><span>Highlight</span></button>
      </div>
      <aside class="panel" aria-label="Comments" hidden>
        <header><div class="tabs"></div><button class="export" hidden title="Download comments and highlights as JSON">Export</button><button class="close" aria-label="Close comments">&#x2715;</button></header>
        <div class="list"></div>
      </aside>
      <div class="tip" role="tooltip" hidden><b></b><span></span></div>
      <div class="gbox" hidden></div>
      <div class="gut" role="toolbar" hidden><button class="g-c"></button><button class="g-d"></button></div>`;
    shadow.append(style, mdStyle, ui);
    visualViewport?.addEventListener('resize', fitViewport);
    visualViewport?.addEventListener('scroll', fitViewport);
    for (const name of ['bar', 'status', 'undo', 'reload', 'edit', 'slideshow', 'comments', 'count', 'theme', 'sel', 'panel', 'tabs', 'list', 'export', 'close', 'tip', 'gbox', 'gut', 'g-c', 'g-d']) $[name] = ui.querySelector('.' + name);
    html.append(host);
    for (const type of ['keydown', 'keyup', 'keypress', 'click', 'pointerdown', 'pointerup', 'mousedown', 'mouseup', 'touchstart', 'touchend', 'wheel']) {
      host.addEventListener(type, e => e.stopPropagation(), {passive: true});
    }

    $.edit.onclick = () => setEditing(!editOn);
    $.comments.onclick = () => togglePanel(!panelOpen);
    $.close.onclick = () => togglePanel(false);
    $.theme.onclick = toggleTheme;
    $.reload.onclick = () => location.reload();
    $.undo.onclick = undoDelete;
    $.slideshow.onclick = startSlideshow;
    gutterControls();
    $.export.onclick = exportState;
    $.tabs.onclick = e => { const b = e.target.closest('button'); if (b && !composing()) { tab = b.dataset.t; renderPanel(); } };
    $.sel.addEventListener('mousedown', e => e.preventDefault());
    $.sel.onclick = e => { const b = e.target.closest('button'); if (b) selectionCommand(b.dataset.k); };
  }

  // Keep the controls on the visible part of the page and at normal size when a phone zooms or the page overflows.
  const view = () => visualViewport || {offsetLeft: 0, offsetTop: 0, width: innerWidth, height: innerHeight, scale: 1};
  function fitViewport() {
    const v = view();
    for (const [k, value] of Object.entries({inset: 'auto', left: v.offsetLeft + 'px', top: v.offsetTop + 'px', width: v.width * v.scale + 'px',
      height: v.height * v.scale + 'px', transform: `scale(${1 / v.scale})`, 'transform-origin': '0 0'})) host.style.setProperty(k, value, 'important');
  }
  function place(el, rect, below) {
    const v = view(), W = v.width * v.scale, H = v.height * v.scale, {width, height} = el.getBoundingClientRect();
    const x = (rect.left - v.offsetLeft) * v.scale, top = (rect.top - v.offsetTop) * v.scale, bottom = (rect.bottom - v.offsetTop) * v.scale;
    const w = width * v.scale, h = height * v.scale;
    const down = below(top, bottom, h, H);
    el.style.left = Math.max(8, Math.min(W - w - 8, x)) + 'px';
    el.style.top = Math.max(8, Math.min(H - h - 8, down ? bottom + 8 : top - h - 8)) + 'px';
  }

  let statusTimer = 0;
  function say(text, error = false, undo = false) {
    clearTimeout(statusTimer);
    $.status.textContent = text;
    $.status.classList.toggle('error', error);
    $.undo.hidden = !undo;
    if (text && !error) statusTimer = setTimeout(() => say(''), undo ? 10000 : 4000);
  }

  // ---------- server or plain file ----------
  let mode = 'file', fileStamp = null, saveSeq = 0, saving = 0;
  let state = {version: 1, seq: 0, comments: [], highlights: []};
  const localKey = 'state:' + location.pathname;

  async function api(path, body) {
    const init = body === undefined ? {cache: 'no-store'} : {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)};
    const r = await fetch('/__me/' + path, init);
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || `${r.status} ${r.statusText}`);
    return data;
  }

  async function connect() {
    if (location.protocol.startsWith('http')) {
      try {
        const d = await api('state');
        mode = 'serve';
        fileStamp = d.mtime;
        setState(d.state);
        setInterval(poll, 3000);
        $.edit.hidden = false;
        setEditing(true);
        return;
      } catch { /* served by another static server: work like a plain file */ }
    }
    $.export.hidden = false;
    setState(store.get(localKey, state));
  }

  async function poll() {
    if (doc.visibilityState !== 'visible') return;
    const seq = saveSeq;
    try {
      const d = await api('state');
      if (JSON.stringify(d.state) !== JSON.stringify(state)) setState(d.state);
      if (seq === saveSeq && !saving && d.mtime !== fileStamp) $.reload.hidden = false;
      if ($.status.textContent.startsWith('Server stopped')) say('');
    } catch {
      say('Server stopped: changes are not saved', true);
    }
  }

  // Mirrors apply_op in make_editable.py for plain-file mode.
  function applyOp(s, o) {
    const now = new Date().toISOString().replace(/\.\d+Z$/, '+00:00');
    if (o.op === 'comment' || o.op === 'highlight') {
      s.seq += 1;
      const item = {id: (o.op === 'comment' ? 'C' : 'H') + s.seq, created: now, quote: o.quote, prefix: o.prefix, suffix: o.suffix};
      if (o.op === 'comment') s.comments.push({...item, ...(o.scope && {scope: o.scope}), author: o.author, text: o.text, resolved: false, replies: []});
      else s.highlights.push(item);
    } else if (o.op === 'delete') {
      s.comments = s.comments.filter(c => c.id !== o.id);
      s.highlights = s.highlights.filter(h => h.id !== o.id);
    } else {
      const c = s.comments.find(x => x.id === o.id);
      if (o.op === 'reply') {
        c.replies.push({author: o.author, created: now, text: o.text});
        if (/^done\b/i.test(o.text)) c.resolved = true;
      } else if (o.op === 'resolve') c.resolved = o.resolved;
    }
    return s;
  }

  async function op(o) {
    if (mode === 'serve') {
      try { setState((await api('op', o)).state); return true; } catch (e) { say(e.message, true); return false; }
    }
    const next = applyOp(structuredClone(state), o);
    store.set(localKey, next);
    setState(next);
    return true;
  }

  function exportState() {
    const name = decodeURIComponent(location.pathname.split('/').pop() || 'report.html').replace(/\.[^.]*$/, '');
    const a = doc.createElement('a');
    a.href = URL.createObjectURL(new Blob([JSON.stringify(state, null, 1) + '\n'], {type: 'application/json'}));
    a.download = name + '.comments.json';
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  // ---------- text index: anchors are a quote plus 32 characters of context on each side ----------
  // Text in different blocks (table cells, list items) is joined by one space, so a row reads "Fill rate 12%".
  const SEPARATE = 'p,li,h1,h2,h3,h4,h5,h6,td,th,caption,dt,dd,figcaption,blockquote,pre,div,section,article,header,footer,aside,main,nav,figure';
  let ix = null;
  function index() {
    if (ix) return ix;
    const nodes = [], starts = [], lead = [], at = new Map(), parts = [];
    let length = 0, spaceBefore = true, block = null;
    const w = doc.createTreeWalker(doc.body, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: n => n.nodeType === 1 ? (n.matches(NO_TEXT) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_SKIP) : NodeFilter.FILTER_ACCEPT,
    });
    for (let n; (n = w.nextNode());) {
      const chunk = n.data.replace(/\s+/g, ' ');
      const own = n.parentElement.closest(SEPARATE);
      if (own !== block && !spaceBefore && chunk.trim()) { parts.push(' '); length += 1; spaceBefore = true; }
      const drop = spaceBefore && chunk[0] === ' ' ? 1 : 0;
      if (chunk.length === drop) continue;
      block = own;
      at.set(n, nodes.length);
      nodes.push(n); starts.push(length); lead.push(drop);
      parts.push(drop ? chunk.slice(1) : chunk);
      length += chunk.length - drop;
      spaceBefore = chunk[chunk.length - 1] === ' ';
    }
    return (ix = {full: parts.join(''), nodes, starts, lead, at});
  }
  const posIn = (i, offset) => ix.starts[i] + Math.max(0, ix.nodes[i].data.slice(0, offset).replace(/\s+/g, ' ').length - ix.lead[i]);
  function pointAt(pos) {
    let lo = 0, hi = ix.nodes.length - 1;
    while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (ix.starts[mid] <= pos) lo = mid; else hi = mid - 1; }
    const n = ix.nodes[lo], d = n.data, target = pos - ix.starts[lo] + ix.lead[lo];
    let i = 0;
    for (let k = 0; i < d.length && k < target; k++) {
      if (/\s/.test(d[i])) while (i < d.length && /\s/.test(d[i])) i++;
      else i++;
    }
    return [n, i];
  }
  function locate(a) {
    const full = index().full;
    for (const [needle, shift] of [[a.prefix + a.quote + a.suffix, a.prefix.length], [a.quote + a.suffix, 0], [a.prefix + a.quote, a.prefix.length], [a.quote, 0]]) {
      const i = full.indexOf(needle);
      if (i >= 0) return i + shift;
    }
    return -1;
  }
  function rangeAt(start, end) {
    index();
    const [n1, o1] = pointAt(start), [n2, o2] = pointAt(end - 1);
    const r = doc.createRange();
    r.setStart(n1, o1);
    r.setEnd(n2, Math.min(n2.length, o2 + 1));
    return r;
  }
  function selectionAnchor() {
    const sel = getSelection();
    return sel && !sel.isCollapsed && sel.rangeCount ? anchorOf(sel.getRangeAt(0)) : null;
  }
  function anchorOf(r) {
    if (!doc.body.contains(r.commonAncestorContainer)) return null;
    index();
    let start = -1, end = -1;
    const scope = r.commonAncestorContainer;
    for (let i = 0; i < ix.nodes.length; i++) {
      const n = ix.nodes[i];
      if (!(scope === n || scope.contains(n)) || !r.intersectsNode(n)) { if (start >= 0) break; continue; }
      if (start < 0) start = n === r.startContainer ? posIn(i, r.startOffset) : ix.starts[i];
      end = n === r.endContainer ? posIn(i, r.endOffset) : posIn(i, n.length);
    }
    if (start < 0) return null;
    while (start < end && ix.full[start] === ' ') start++;
    while (end > start && ix.full[end - 1] === ' ') end--;
    if (end <= start) return null;
    end = Math.min(end, start + 2000);
    return {quote: ix.full.slice(start, end), prefix: ix.full.slice(Math.max(0, start - 32), start), suffix: ix.full.slice(end, end + 32), start, end};
  }

  // ---------- highlights and comment marks (CSS Custom Highlight API: no DOM changes) ----------
  const spans = new Map();  // id -> [start, end] in the text index
  function refreshMarks() {
    ix = null;
    spans.clear();
    for (const a of [...state.highlights, ...state.comments]) {
      const at = locate(a);
      if (at >= 0) spans.set(a.id, [at, at + a.quote.length]);
    }
    if (!window.Highlight || !CSS.highlights) return;
    const ranges = list => list.filter(a => spans.has(a.id)).map(a => rangeAt(...spans.get(a.id)));
    CSS.highlights.set('me-highlight', new Highlight(...ranges(state.highlights)));
    CSS.highlights.set('me-comment', new Highlight(...ranges(state.comments.filter(c => !c.resolved))));
  }
  function flash(a) {
    const at = spans.get(a.id);
    if (!at) return;
    const r = rangeAt(...at);
    (r.startContainer.parentElement || doc.body).scrollIntoView({block: 'center', behavior: 'smooth'});
    if (!window.Highlight) return;
    CSS.highlights.set('me-focus', new Highlight(r));
    setTimeout(() => CSS.highlights.delete('me-focus'), 1600);
  }
  function selectionCommand(key) {
    const a = selectionAnchor();
    if (!a) return false;
    getSelection().removeAllRanges();
    $.sel.hidden = true;
    if (key === 'h') {
      const hit = state.highlights.find(h => spans.has(h.id) && spans.get(h.id)[0] < a.end && spans.get(h.id)[1] > a.start);
      op(hit ? {op: 'delete', id: hit.id} : {op: 'highlight', quote: a.quote, prefix: a.prefix, suffix: a.suffix});
    } else compose(a);
    return true;
  }
  function placeSelectionTools() {
    const sel = getSelection();
    const r = sel && !sel.isCollapsed && sel.rangeCount && sel.getRangeAt(0);
    if (!r || !doc.body.contains(r.commonAncestorContainer) || composing()) { $.sel.hidden = true; return; }
    const rect = r.getBoundingClientRect();
    $.sel.hidden = false;
    const covered = state.highlights.length && (() => { const a = selectionAnchor(); return a && state.highlights.some(h => spans.has(h.id) && spans.get(h.id)[0] < a.end && spans.get(h.id)[1] > a.start); })();
    $.sel.querySelector('[data-k=h] span').textContent = covered ? 'Remove highlight' : 'Highlight';
    place($.sel, rect, (top, bottom, h) => matchMedia('(pointer: coarse)').matches || top - h - 8 < 8);
  }

  // ---------- comments panel ----------
  let panelOpen = false, tab = 'open', composer = null, deferred = false;
  const composing = () => !!composer?.isConnected && !!composer.querySelector('.md-input')?.textContent.trim();
  const color = who => who === 'You' ? 'var(--you)' : who === 'Claude' ? 'var(--ai)' : 'var(--other)';
  const when = iso => new Date(iso).toLocaleString([], {month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'});

  function setState(next) {
    state = next;
    refreshMarks();
    $.count.textContent = state.comments.filter(c => !c.resolved).length;
    renderPanel();
  }
  function togglePanel(open) {
    panelOpen = open;
    $.panel.hidden = !open;
    $.comments.setAttribute('aria-expanded', String(open));
    if (open) renderPanel(true);
  }
  function renderPanel(force) {
    if (!panelOpen) return;
    if (composer?.isConnected && !force) { deferred = true; return; }
    deferred = false;
    const open = state.comments.filter(c => !c.resolved), closed = state.comments.filter(c => c.resolved);
    $.tabs.innerHTML = [['open', 'Open', open.length], ['resolved', 'Resolved', closed.length], ['highlights', 'Highlights', state.highlights.length]]
      .map(([t, label, n]) => `<button data-t="${t}" aria-pressed="${tab === t}">${label} ${n}</button>`).join('');
    const items = (tab === 'open' ? open : tab === 'resolved' ? closed : state.highlights)
      .slice().sort((a, b) => (spans.get(a.id)?.[0] ?? Infinity) - (spans.get(b.id)?.[0] ?? Infinity));
    $.list.replaceChildren(...items.map(tab === 'highlights' ? highlightCard : commentCard));
    if (!items.length) $.list.innerHTML = `<p class="empty">${tab === 'highlights' ? 'No highlights. Select text and press H.' : tab === 'open' ? 'No open comments. Select text and press C.' : 'No resolved comments.'}</p>`;
  }
  function quoteHTML(a) {
    return `<span class="q" title="Show in the document">${esc(a.quote)}</span>` + (spans.has(a.id) ? '' : '<span class="lost">This text is no longer in the document.</span>');
  }
  function commentCard(c) {
    const el = doc.createElement('article');
    el.className = 'card' + (c.resolved ? ' resolved' : '');
    el.dataset.id = c.id;
    el.style.setProperty('--ac', color(c.author));
    el.innerHTML = head(c.author, c.id, c.created, 'comment') + quoteHTML(c) + `<div class="text md-text">${MdInput.render(c.text)}</div>` +
      c.replies.map(r => `<div class="reply" style="--ac:${color(r.author)}"><span class="who" style="color:${color(r.author)}">${esc(r.author)}</span> <span class="when">${when(r.created)}</span><div class="text md-text">${MdInput.render(r.text)}</div></div>`).join('') +
      `<div class="acts"><button data-a="reply">Reply</button><button data-a="resolve">${c.resolved ? 'Reopen' : 'Resolve'}</button></div>`;
    el.onclick = e => {
      if (e.target.closest('.q')) return show(c);
      const b = e.target.closest('[data-a]');
      if (!b) return;
      if (b.dataset.a === 'reply') reply(el, c);
      if (b.dataset.a === 'resolve') op({op: 'resolve', id: c.id, resolved: !c.resolved});
      if (b.dataset.a === 'delete') confirmThen(b, () => op({op: 'delete', id: c.id}));
    };
    return el;
  }
  function highlightCard(h) {
    const el = doc.createElement('article');
    el.className = 'card';
    el.style.setProperty('--ac', '#e0b000');
    el.innerHTML = head('Highlight', h.id, h.created, 'highlight') + quoteHTML(h);
    el.onclick = e => {
      if (e.target.closest('.q')) return show(h);
      const b = e.target.closest('[data-a=delete]');
      if (b) confirmThen(b, () => op({op: 'delete', id: h.id}));
    };
    return el;
  }
  function head(who, id, created, what) {
    const style = who === 'Highlight' ? '' : ` style="color:${color(who)}"`;
    return `<div class="head"><span class="who"${style}>${esc(who)}</span><span class="when">${id} · ${when(created)}</span>` +
      `<button class="del" data-a="delete" title="Delete this ${what}" aria-label="Delete this ${what}">${ICON.trash}</button></div>`;
  }
  function confirmThen(button, action) {
    if (button.classList.contains('armed')) return action();
    const idle = button.innerHTML;
    button.classList.add('armed');
    button.innerHTML = ICON.trash + 'Click again to delete';
    setTimeout(() => { if (button.isConnected) { button.classList.remove('armed'); button.innerHTML = idle; } }, 4000);
  }
  function show(a) {
    if (matchMedia('(max-width: 600px)').matches) togglePanel(false);
    flash(a);
  }
  // Comments are Markdown: md-input.js renders lists, bold, italic, code and links as they are typed.
  function editor(placeholder, onSave, onClose = () => {}) {
    const box = doc.createElement('div');
    box.className = 'composer';
    const input = MdInput.mount(box, {placeholder, label: placeholder});
    box.insertAdjacentHTML('beforeend', '<div class="acts"><button class="save">Save</button><button class="cancel">Cancel</button><span class="when">Ctrl/Cmd+Enter saves, Esc cancels</span></div>');
    const close = () => { box.remove(); composer = null; onClose(); if (deferred) renderPanel(); };
    const save = async () => { const text = input.value().trim(); if (text && await onSave(text)) close(); else input.focus(); };
    box.querySelector('.save').onclick = save;
    box.querySelector('.cancel').onclick = close;
    input.el.addEventListener('keydown', e => {
      if (e.isComposing) return;
      if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); save(); }
      if (e.key === 'Escape') { e.preventDefault(); close(); }
    });
    composer = box;
    return [box, input];
  }
  function compose(a, scope) {
    tab = 'open';
    togglePanel(true);
    const card = doc.createElement('article');
    card.className = 'card';
    card.style.setProperty('--ac', color('You'));
    card.innerHTML = `<div class="head"><span class="who" style="color:${color('You')}">You</span><span class="when">New comment</span></div><span class="q">${esc(a.quote)}</span>`;
    const [box, input] = editor('Write a comment', text => op({op: 'comment', author: 'You', text, quote: a.quote, prefix: a.prefix, suffix: a.suffix, ...(scope && {scope})}), () => card.remove());
    card.append(box);
    $.list.querySelector('.empty')?.remove();
    $.list.prepend(card);
    $.list.scrollTop = 0;
    input.focus();
  }
  function reply(el, c) {
    if (el.querySelector('.composer')) return;
    const [box, input] = editor('Write a reply', text => op({op: 'reply', id: c.id, author: 'You', text}));
    el.append(box);
    input.focus();
  }
  function openThread(c) {
    tab = c.resolved ? 'resolved' : 'open';
    togglePanel(true);
    $.list.querySelector(`[data-id="${c.id}"]`)?.scrollIntoView({block: 'nearest'});
  }

  // ---------- editing rendered text (served mode only) ----------
  let editOn = false, editing = null, chain = Promise.resolve();
  function setEditing(on) {
    editOn = on;
    if (!on) finishEdit();
    html.toggleAttribute('data-me-edit', on);
    $.edit.setAttribute('aria-pressed', String(on));
    showGutter();
  }
  function editTarget(t) {
    if (t.closest(NO_EDIT) || !doc.body.contains(t)) return null;
    let el = t.closest(BLOCK);
    if (!el) {
      for (el = t; el && el !== doc.body; el = el.parentElement) {
        const d = getComputedStyle(el).display;
        if (d !== 'contents' && !d.startsWith('inline')) break;
      }
    }
    return el && el !== doc.body && el.textContent.trim() ? el : null;
  }
  function sameBlocks(el, text) {
    return [...doc.body.getElementsByTagName(el.localName)].filter(x => x === el || textOf(x) === text);
  }
  function caretAt(x, y) {
    if (doc.caretPositionFromPoint) { const p = doc.caretPositionFromPoint(x, y); return p && [p.offsetNode, p.offset]; }
    const r = doc.caretRangeFromPoint?.(x, y);
    return r && [r.startContainer, r.startOffset];
  }
  function startEdit(el, x, y) {
    finishEdit();
    const text = textOf(el), same = sameBlocks(el, text);
    editing = {el, base: {tag: el.localName, text, count: same.length, index: same.indexOf(el)}, dirty: false, timer: 0};
    el.querySelectorAll('me-term').forEach(s => s.removeAttribute('tabindex'));
    el.setAttribute('data-me-editing', '');
    el.contentEditable = 'true';
    el.focus({preventScroll: true});
    const at = x === undefined ? [el, el.childNodes.length] : caretAt(x, y);
    if (at && el.contains(at[0])) getSelection().collapse(at[0], at[1]);
    showGutter();
  }
  function finishEdit() {
    if (!editing) return;
    const ed = editing;
    editing = null;
    save(ed);
    ed.el.removeAttribute('contenteditable');
    ed.el.removeAttribute('data-me-editing');
    ed.el.querySelectorAll('me-term').forEach(s => s.tabIndex = 0);
    showGutter();
  }
  function cleanHTML(el) {
    const copy = el.cloneNode(true);
    copy.querySelectorAll('me-term').forEach(s => s.replaceWith(...s.childNodes));
    return copy.innerHTML;
  }
  function save(ed) {
    clearTimeout(ed.timer);
    if (!ed.dirty) return;
    ed.dirty = false;
    const body = cleanHTML(ed.el), text = textOf(ed.el);
    saving++;
    say('Saving…');
    chain = chain.then(async () => {
      try {
        const d = await api('save', {...ed.base, html: body});
        fileStamp = d.mtime;
        const same = sameBlocks(ed.el, text);
        ed.base = {tag: ed.base.tag, text, count: same.length, index: same.indexOf(ed.el)};
        say('Saved ' + new Date().toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'}));
      } catch (e) {
        say('Not saved: ' + e.message, true);
      } finally {
        saving--;
        saveSeq++;
      }
    });
  }

  // ---------- side controls: comment on or delete the block under the pointer or being edited ----------
  // A block is a paragraph, list item, heading, quote, a table row, or the whole table (from its caption or first row).
  // Tables drawn with divs count too: a row is one of three or more same-class siblings whose children sit side by side.
  const GUT_BLOCK = 'p,li,h1,h2,h3,h4,h5,h6,dt,dd,blockquote,figcaption,pre';
  const GUT_SKIP = '#me-host,nav,input,textarea,select,script,style,iframe,video,audio';
  let hovered = null, gut = null, gutFrom = null, gutHeld = false, gutTimer = 0, gutFrame = 0, outlined = null, inFile = new WeakSet();
  const undos = [];
  const hasText = el => [...el.childNodes].some(n => n.nodeType === 3 && n.data.trim());

  function divRow(t, stop) {
    for (let el = t; el && el !== stop && el !== doc.body; el = el.parentElement) {
      const cls = el.classList[0], parent = el.parentElement;
      if (!cls || el.children.length < 2) continue;
      const peers = [...parent.children].filter(c => c.classList[0] === cls);
      if (peers.length < 3) continue;
      const a = el.children[0].getBoundingClientRect(), b = el.children[1].getBoundingClientRect();
      if (b.left >= a.right - 1 && b.top < a.bottom && a.top < b.bottom) return [el, peers[0] === el];
    }
    return null;
  }
  function blockAt(t) {
    if (!(t instanceof Element) || !doc.body.contains(t) || t.closest(GUT_SKIP)) return null;
    const cell = t.closest('caption,tr');
    if (cell) {
      const table = cell.closest('table');
      return cell.localName === 'caption' || cell === table.rows[0] ? {el: table, kind: 'table'} : {el: cell, kind: 'row'};
    }
    const block = t.closest(GUT_BLOCK), row = divRow(t, block);
    if (row) return row[1] ? {el: row[0].parentElement, kind: 'table'} : {el: row[0], kind: 'row'};
    if (block) return {el: block, kind: /^h\d$/.test(block.localName) ? 'heading' : block.localName === 'li' ? 'list item' : 'paragraph'};
    if (t.closest('svg,math,canvas')) return null;
    let el = t;
    while (el !== doc.body && getComputedStyle(el).display.startsWith('inline')) el = el.parentElement;
    return el !== doc.body && hasText(el) ? {el, kind: 'block'} : null;
  }
  const gutterOn = () => !presenting && (mode === 'file' || editOn);

  function gutterControls() {
    $.gut.addEventListener('pointerenter', () => { gutHeld = true; clearTimeout(gutTimer); });
    $.gut.addEventListener('pointerleave', () => { gutHeld = false; hoverBlock(null); });
    $.gut.addEventListener('focusin', () => { gutHeld = true; clearTimeout(gutTimer); });
    $.gut.addEventListener('focusout', e => { if (!$.gut.contains(e.relatedTarget)) { gutHeld = false; hoverBlock(null); } });
    for (const b of [$['g-c'], $['g-d']]) {
      b.addEventListener('pointerenter', () => outline(b));
      b.addEventListener('focus', () => outline(b));
      b.addEventListener('pointerleave', () => outline(null));
      b.addEventListener('blur', () => outline(null));
    }
    $['g-c'].onclick = () => {
      const r = doc.createRange();
      r.selectNodeContents(gut.el);
      const a = anchorOf(r);
      if (a) compose(a, gut.kind === 'table' || gut.kind === 'row' ? gut.kind : 'block');
    };
    $['g-d'].onclick = e => removeBlock(gut, e.detail === 0);
    // Tab from text being edited comes here; Shift+Tab or Esc goes back to it.
    $.gut.addEventListener('keydown', e => {
      if (!(e.key === 'Escape' || (e.key === 'Tab' && e.shiftKey && e.target === $['g-c']))) return;
      e.preventDefault();
      if (gutFrom?.isConnected && editOn) startEdit(gutFrom);
      else e.target.blur();
    });
  }
  // The pointer may cross a gap on its way to the controls, so they stay a moment after it leaves the block.
  function hoverBlock(block) {
    clearTimeout(gutTimer);
    if (block || gutHeld) { hovered = block || hovered; return showGutter(); }
    gutTimer = setTimeout(() => { hovered = null; showGutter(); }, 350);
  }
  function showGutter() {
    if (gutHeld && gut?.el.isConnected) return placeGutter();
    gut = gutterOn() ? (hovered?.el.isConnected && hovered) || (editing && blockAt(editing.el)) : null;
    $.gut.hidden = !gut;
    if (!gut) return outline(null);
    $['g-c'].innerHTML = ICON.comment;
    $['g-c'].title = $['g-c'].ariaLabel = `Comment on this ${gut.kind}`;
    $['g-d'].innerHTML = ICON.trash;
    $['g-d'].title = $['g-d'].ariaLabel = `Delete this ${gut.kind}`;
    $['g-d'].hidden = !(mode === 'serve' && inFile.has(gut.el));
    $.gut.ariaLabel = gut.kind;
    placeGutter();
  }
  // The part of a block not scrolled out of a scrolling box (a wide table in a scroller).
  function visibleRect(el) {
    const b = el.getBoundingClientRect();
    let {left, top, right, bottom} = b;
    for (let a = el.parentElement; a && a !== doc.body; a = a.parentElement) {
      const st = getComputedStyle(a);
      if (st.overflowX === 'visible' && st.overflowY === 'visible') continue;
      const c = a.getBoundingClientRect();
      left = Math.max(left, c.left); right = Math.min(right, c.right);
      top = Math.max(top, c.top); bottom = Math.min(bottom, c.bottom);
    }
    return right > left && bottom > top ? {left, top, right, bottom, width: right - left, height: bottom - top} : b;
  }
  // Beside the block on the right, else on the left, else above its right end; never over the page layout.
  function placeGutter() {
    if (!gut?.el.isConnected) return;
    const v = view(), W = v.width * v.scale, r = visibleRect(gut.el);
    const sx = x => (x - v.offsetLeft) * v.scale, sy = y => (y - v.offsetTop) * v.scale;
    $.gut.classList.remove('across');
    let w = $.gut.offsetWidth, h = $.gut.offsetHeight;
    let x = sx(r.right) + 6, y = Math.max(sy(r.top) + 2, Math.min(8, sy(r.bottom) - h));
    if (x + w > W - 4) x = sx(r.left) - w - 6;
    if (x < 4) {
      $.gut.classList.add('across');
      w = $.gut.offsetWidth;
      h = $.gut.offsetHeight;
      x = Math.min(W - w - 4, sx(r.right) - w);
      y = sy(r.top) - h - 2 >= 4 ? sy(r.top) - h - 2 : sy(r.bottom) + 2;
    }
    $.gut.style.left = x + 'px';
    $.gut.style.top = y + 'px';
    if (outlined) outline(outlined);
  }
  // Show what a control acts on: the whole table, one row or one paragraph.
  function outline(button) {
    outlined = gut && button;
    $.gbox.hidden = !outlined;
    if (!outlined) return;
    const v = view(), r = visibleRect(gut.el);
    $.gbox.classList.toggle('del', button === $['g-d']);
    Object.assign($.gbox.style, {left: (r.left - v.offsetLeft) * v.scale - 3 + 'px', top: (r.top - v.offsetTop) * v.scale - 3 + 'px',
      width: r.width * v.scale + 6 + 'px', height: r.height * v.scale + 6 + 'px'});
  }

  // Everything blockAt can return, found without layout: blocks, rows, tables, text holders, same-class sibling groups.
  function candidates(root) {
    const out = new Set();
    for (const el of root.getElementsByTagName('*')) {
      if (el.matches(GUT_BLOCK + ',tr,table') || hasText(el)) out.add(el);
      if (el.children.length < 3) continue;
      const groups = new Map();
      for (const c of el.children) if (c.classList[0]) (groups.get(c.classList[0]) || groups.set(c.classList[0], []).get(c.classList[0])).push(c);
      for (const peers of groups.values()) if (peers.length >= 3) for (const c of [el, ...peers]) out.add(c);
    }
    return out;
  }
  // Blocks a script drew are not in the file, so they can be commented on but not deleted.
  async function findFileBlocks() {
    const t0 = performance.now();
    const source = await (await fetch(location.href, {cache: 'no-store'})).text();
    const parsed = new DOMParser().parseFromString(source, 'text/html');
    const key = el => el.localName + '\n' + textOf(el);
    const keys = new Set([...candidates(parsed.body)].map(key));
    for (const el of candidates(doc.body)) if (keys.has(key(el))) inFile.add(el);
    ME.fileMs = Math.round(performance.now() - t0);
    showGutter();
  }

  function removeBlock({el, kind}, byKeyboard) {
    if (!el.isConnected || mode !== 'serve') return;
    if (editing && (el.contains(editing.el) || editing.el.contains(el))) finishEdit();
    const text = textOf(el), same = sameBlocks(el, text);
    const base = {tag: el.localName, text, count: same.length, index: same.indexOf(el)};
    const spot = [el.parentNode, el.nextSibling];
    el.remove();
    hovered = null;
    gutHeld = false;
    showGutter();
    refreshMarks();
    saving++;
    say('Deleting…');
    chain = chain.then(async () => {
      try {
        const d = await api('remove', base);
        fileStamp = d.mtime;
        undos.push({el, spot, kind, cut: d.cut});
        say(`Deleted the ${kind}`, false, true);
        if (byKeyboard) $.undo.focus();
      } catch (e) {
        putBack(el, spot);
        say('Not deleted: ' + e.message, true);
      } finally {
        saving--;
        saveSeq++;
      }
    });
  }
  function putBack(el, [parent, next]) {
    parent.insertBefore(el, next?.parentNode === parent ? next : null);
    refreshMarks();
  }
  function undoDelete() {
    const u = undos.pop();
    if (!u) return false;
    putBack(u.el, u.spot);
    saving++;
    say('Restoring…');
    chain = chain.then(async () => {
      try {
        fileStamp = (await api('restore', u.cut)).mtime;
        say(`Restored the ${u.kind}`);
      } catch (e) {
        u.el.remove();
        refreshMarks();
        say('Not restored: ' + e.message, true);
      } finally {
        saving--;
        saveSeq++;
      }
    });
    return true;
  }

  // ---------- slideshow (slide decks only) ----------
  // A deck from the slides skill exposes window.deck; an older deck gets the browser's full screen.
  let presenting = false, editBefore = false;
  function startSlideshow() {
    if (window.deck?.present) window.deck.present();
    else doc.documentElement.requestFullscreen().catch(e => { leaveSlideshow(); say('Full screen was refused: ' + e.message, true); });
    enterSlideshow();
  }
  function enterSlideshow() {
    if (presenting) return;
    finishEdit();
    togglePanel(false);
    editBefore = editOn;
    if (editOn) setEditing(false);
    presenting = true;
    ui.classList.add('presenting');
    showGutter();
  }
  function leaveSlideshow() {
    if (!presenting) return;
    presenting = false;
    ui.classList.remove('presenting');
    if (editBefore) setEditing(true);
  }
  function initSlideshow() {
    const deck = !!window.deck?.present || doc.querySelectorAll('section.slide').length > 1;
    const own = doc.querySelector('[data-act=present],button[aria-label*=slideshow i],button[title*=slideshow i]');
    $.slideshow.hidden = !deck || !!own;
    addEventListener('deck:present', enterSlideshow);
    addEventListener('deck:exit', leaveSlideshow);
    doc.addEventListener('fullscreenchange', () => { if (!doc.fullscreenElement && !window.deck?.present) leaveSlideshow(); });
  }

  // ---------- light and dark ----------
  let theme = {kind: 'invert'};
  function detectTheme() {
    const attr = [], cls = [], media = [];
    const walk = rules => {
      for (const r of rules) {
        if (r.media && /prefers-color-scheme/i.test(r.media.mediaText)) media.push([r, r.media.mediaText]);
        if (r.selectorText) {
          const vars = [...r.style].some(p => p.startsWith('--'));
          for (const sel of r.selectorText.split(',')) {
            const s = sel.trim();
            const a = s.match(/^(html|body|:root)?\[\s*(data-[\w-]*(?:theme|mode|scheme)[\w-]*)\s*[~|^$*]?=\s*["']?dark/i);
            if (a) attr.push([a[2], a[1]?.toLowerCase() === 'body']);
            const c = s.match(/^(html|body|:root)?\.((?:[\w-]*-)?dark(?:-[\w-]+)?)(?![\w-])(\s+\S)?/i);
            if (c && (vars || c[1] || c[3])) cls.push([c[2], c[1]?.toLowerCase() === 'body']);
          }
        }
        if (r.cssRules) walk(r.cssRules);
      }
    };
    for (const sheet of doc.styleSheets) {
      if (sheet.ownerNode?.id === 'me-style') continue;
      try { walk(sheet.cssRules); } catch { /* cross-origin sheet: unreadable, skip it */ }
    }
    if (attr.length) return {kind: 'attr', name: attr[0][0], el: attr[0][1] ? doc.body : html};
    if (cls.length) return {kind: 'class', name: cls[0][0], el: cls[0][1] ? doc.body : html};
    if (media.length) return {kind: 'media', rules: media};
    return {kind: 'invert'};
  }
  function luminance(el) {
    for (let n = el; n; n = n.parentElement) {
      const m = getComputedStyle(n).backgroundColor.match(/[\d.]+/g);
      if (m && (m.length < 4 || +m[3] > 0.5)) return (0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]) / 255;
    }
    return 1;
  }
  const isDark = () => (luminance(doc.body) < 0.45) !== html.hasAttribute('data-me-invert');
  function applyTheme(dark) {
    if (theme.kind === 'attr') theme.el.setAttribute(theme.name, dark ? 'dark' : 'light');
    else if (theme.kind === 'class') theme.el.classList.toggle(theme.name, dark);
    else if (theme.kind === 'media') {
      for (const [rule, text] of theme.rules) {
        const wantsDark = /prefers-color-scheme\s*:\s*dark/i.test(text);
        rule.media.mediaText = wantsDark === dark ? text.replace(/\(\s*prefers-color-scheme\s*:\s*(dark|light)\s*\)/gi, '(min-width: 0px)') : 'not all';
      }
    }
    if (theme.kind !== 'invert') html.style.colorScheme = dark ? 'dark' : 'light';
    else if (isDark() !== dark) {
      html.toggleAttribute('data-me-invert');
      if (html.hasAttribute('data-me-invert') && getComputedStyle(html).backgroundColor === 'rgba(0, 0, 0, 0)') html.style.backgroundColor = getComputedStyle(doc.body).backgroundColor === 'rgba(0, 0, 0, 0)' ? '#fff' : getComputedStyle(doc.body).backgroundColor;
    }
    syncTheme();
  }
  function syncTheme() {
    const dark = isDark();
    ui.classList.toggle('dark', dark);
    $.theme.innerHTML = dark ? ICON.sun : ICON.moon;
    $.theme.title = $.theme.ariaLabel = dark ? 'Switch to light' : 'Switch to dark';
  }
  function toggleTheme() {
    const dark = !isDark();
    applyTheme(dark);
    store.set('theme', dark ? 'dark' : 'light');
  }
  function initTheme() {
    theme = detectTheme();
    const own = doc.querySelector('button:is([id*=theme i],[class*=theme i],[aria-label*=theme i],[title*=theme i],[aria-label*="dark mode" i],[title*="dark mode" i])');
    $.theme.hidden = !!own;
    const saved = own ? null : store.get('theme', null);
    if (saved) applyTheme(saved === 'dark');
    else syncTheme();
    const watch = new MutationObserver(syncTheme);
    for (const el of [html, doc.body]) watch.observe(el, {attributes: true, attributeFilter: ['class', 'data-theme', 'data-mode', 'data-color-scheme', theme.name || 'class']});
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', syncTheme);
  }

  // ---------- definition hovers ----------
  const GLOSSARY_HEAD = /^(?:(?:\d+(?:\.\d+)*|[A-Z])[.)]?\s+|appendix\s+\w+[.:]?\s+)?(?:(?:[\p{L}\d-]+\s+){0,3}(?:definitions?|glossary)|key terms|terminology|terms(?: used)?|abbreviations(?: and acronyms)?|acronyms)\s*:?$/iu;
  const NOT_TERM = /^(?:this|that|these|those|it|its|our|your|my|their|there|here|what|why|how|when|where|who|which)\b/i;
  const LABELS = new Set(['note', 'notes', 'source', 'sources', 'example', 'examples', 'warning', 'caution', 'tip', 'tips', 'summary', 'result', 'results',
    'answer', 'question', 'method', 'methods', 'data', 'figure', 'table', 'status', 'update', 'updates', 'takeaway', 'takeaways', 'key finding',
    'key findings', 'finding', 'findings', 'why', 'how', 'what', 'next steps', 'caveat', 'caveats', 'important', 'total', 'date', 'author', 'authors', 'version']);
  const HEADS = 'h1,h2,h3,h4,h5,h6';
  const level = h => +h.localName[1];
  let defs = [];

  function sectionOf(head) {
    if (head.localName === 'caption') return [head.closest('table')];
    if (head.localName === 'summary') return [head.parentElement];
    const p = head.parentElement;
    if (p !== doc.body && !p.matches('main') && p.firstElementChild === head && [...p.querySelectorAll(HEADS)].every(h => h === head || level(h) > level(head))) return [p];
    const parts = [head];
    for (let n = head.nextElementSibling; n; n = n.nextElementSibling) {
      const h = n.matches(HEADS) ? n : n.querySelector(HEADS);
      if (h && level(h) <= level(head)) break;
      parts.push(n);
    }
    return parts;
  }
  function pairFromLine(el) {
    const lead = el.firstElementChild;
    const before = lead && [...el.childNodes].slice(0, [...el.childNodes].indexOf(lead)).map(n => n.textContent).join('');
    const text = textOf(el);
    if (lead && lead.matches('strong,b,dfn,em,i') && !before.trim()) {
      const term = textOf(lead);
      return [term, text.slice(text.indexOf(term) + term.length)];
    }
    const m = text.match(/^(.{1,60}?)\s*(?::|\s[\u2013\u2014-]\s)\s*(.+)$/);
    return m ? [m[1], m[2]] : null;
  }
  function sentencesOf(el) {
    return textOf(el).split(/(?<=[.!?])\s+(?=\p{Lu})/u)
      .map(s => [s.match(/^(?:(?:the|an?)\s+)?(\S+(?:\s+\S+){0,5}?)\s+(?:is|are|means|refers to)\s+\S+\s+\S/i)?.[1], s])
      .filter(([term]) => term);
  }
  function collectDefinitions() {
    const found = [];
    const add = (term, def, sites, scope, minWords = 2) => {
      term = norm(term).replace(/\s*[:\u2013\u2014-]+$/, '');
      def = norm(def).replace(/^(?:[:\u2013\u2014-]|(?:is|are) defined as)\s*/i, '');
      const words = term.split(' ').length, bare = term.replace(/^(?:the|a|an)\s+/i, '').toLowerCase();
      if (term.length < 2 || term.length > 60 || words > 6 || !/\p{L}/u.test(term) || LABELS.has(bare) || NOT_TERM.test(term) || def.split(' ').length < minWords) return;
      found.push({term, def, sites, scope});
    };
    const sections = [];
    for (const head of doc.body.querySelectorAll(HEADS + ',summary,caption')) {
      if (head.closest('#me-host') || !GLOSSARY_HEAD.test(textOf(head))) continue;
      const parts = sectionOf(head);
      if (sections.some(s => s.some(p => parts.some(q => p.contains(q))))) continue;
      sections.push(parts);
      const inside = sel => parts.flatMap(p => [...(p.matches(sel) ? [p] : []), ...p.querySelectorAll(sel)]);
      for (const table of inside('table')) {
        const header = [...table.rows].find(r => [...r.cells].every(c => c.localName === 'th'));
        const names = header ? [...header.cells].map(c => textOf(c).toLowerCase()) : [];
        const ti = Math.max(0, names.findIndex(n => /term|name|metric|abbreviation|word/.test(n)));
        const di = names.findIndex(n => /definition|meaning|description|explanation/.test(n));
        for (const row of table.rows) {
          if (row === header || row.cells.length < 2) continue;
          add(textOf(row.cells[ti]), textOf(row.cells[di >= 0 ? di : ti === 0 ? 1 : 0]), parts, 'outside');
        }
      }
      for (const dt of inside('dt')) {
        let def = '';
        for (let n = dt.nextElementSibling; n && n.localName === 'dd'; n = n.nextElementSibling) def += ' ' + textOf(n);
        add(textOf(dt), def, parts, 'outside');
      }
      for (const el of inside('li,p')) {
        if (el.closest('table,dl')) continue;
        const pair = pairFromLine(el);
        if (pair) add(pair[0], pair[1], parts, 'outside');
        else for (const [term, sentence] of sentencesOf(el)) add(term, sentence, parts, 'outside');
      }
    }
    const inSection = el => sections.some(s => s.some(p => p.contains(el)));
    for (const dfn of doc.body.querySelectorAll('dfn')) {
      if (inSection(dfn)) continue;
      const dt = dfn.closest('dt');
      if (dt) {
        const dds = [];
        for (let n = dt.nextElementSibling; n && n.localName === 'dd'; n = n.nextElementSibling) dds.push(n);
        add(dfn.title || textOf(dfn), dds.map(textOf).join(' '), [dt, ...dds], 'after');
      } else {
        const block = dfn.closest('p,li,dd,td,th,blockquote,figcaption,div') || dfn.parentElement;
        add(dfn.title || textOf(dfn), textOf(block), [block], 'after');
      }
    }
    for (const abbr of doc.body.querySelectorAll('abbr[title]')) if (!inSection(abbr)) add(textOf(abbr), abbr.title, [abbr], 'after', 1);
    for (const dt of doc.body.querySelectorAll('dt')) {
      if (inSection(dt) || dt.querySelector('dfn')) continue;
      const dds = [];
      for (let n = dt.nextElementSibling; n && n.localName === 'dd'; n = n.nextElementSibling) dds.push(n);
      add(textOf(dt), dds.map(textOf).join(' '), [dt, ...dds], 'after');
    }
    for (const b of doc.body.querySelectorAll('strong,b')) {
      if (inSection(b) || b.closest('dt,th,h1,h2,h3,h4,h5,h6')) continue;
      const block = b.closest('p,li,dd,td,blockquote,figcaption,div');
      if (!block) continue;
      const term = textOf(b), text = textOf(block);
      const after = text.slice(text.indexOf(term) + term.length);
      const first = text.startsWith(term);
      const defined = /^\s*(?:is|are) defined as\b/i.test(after);
      if ((first && (term.endsWith(':') || /^\s*:/.test(after))) || defined) add(term, after, [block], 'after', 3);
    }
    const order = (a, b) => a.sites[0] === b.sites[0] ? 0 : a.sites[0].compareDocumentPosition(b.sites[0]) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1;
    const byKey = new Map();
    for (const d of found.sort(order)) {
      const key = d.term.toLowerCase();
      if (byKey.has(key)) byKey.get(key).sites.push(...d.sites);
      else byKey.set(key, {...d, sites: [...d.sites]});
    }
    for (const [term, def] of Object.entries(config.glossary || {})) {
      const key = norm(term).toLowerCase();
      if (byKey.has(key)) byKey.get(key).def = def;
      else byKey.set(key, {term: norm(term), def, sites: [], scope: 'all'});
    }
    return [...byKey.values()].map((d, i) => ({...d, id: i, exact: /\p{Lu}/u.test(d.term.slice(1))}));
  }

  function markDefinitions() {
    const t0 = performance.now();
    defs = collectDefinitions();
    let busy = performance.now() - t0;
    ME.definitions = defs.map(({term, def}) => ({term, def}));
    if (!defs.length) return (ME.done = true);
    const byKey = new Map(defs.map(d => [d.term.toLowerCase(), d]));
    const alternatives = defs.map(d => d.term).sort((a, b) => b.length - a.length).map(t => t.split(' ').map(escRe).join('\\s+'));
    const re = new RegExp(`(?<![\\p{L}\\p{N}_])(?:${alternatives.join('|')})(?:es|s)?(?![\\p{L}\\p{N}_])`, 'giu');
    const lookup = m => {
      const text = m.replace(/\s+/g, ' ');
      for (const cut of [0, 1, 2]) {
        const d = byKey.get(text.slice(0, text.length - cut).toLowerCase());
        if (d && (!cut || /^(s|es)$/i.test(text.slice(-cut)))) return d.exact && text.slice(0, text.length - cut) !== d.term ? null : d;
      }
      return null;
    };
    const allowed = (d, n) => !d.sites.some(s => s.contains(n)) && (d.scope !== 'after' || d.sites[0].compareDocumentPosition(n) & Node.DOCUMENT_POSITION_FOLLOWING);
    const work = [];
    const w = doc.createTreeWalker(doc.body, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: n => n.nodeType === 1 ? (n.matches(NO_MARK) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_SKIP) : NodeFilter.FILTER_ACCEPT,
    });
    let scanned = false, done = 0, count = 0;
    const scan = () => {
      const t0 = performance.now();
      for (let n; performance.now() - t0 < SLICE_MS;) {
        if (!(n = w.nextNode())) return (scanned = true);
        re.lastIndex = 0;
        if (n.data.length < 2 || !re.test(n.data)) continue;
        re.lastIndex = 0;
        const hits = [];
        for (let m; (m = re.exec(n.data));) {
          const d = lookup(m[0]);
          if (d && allowed(d, n)) hits.push([m.index, m[0], d]);
        }
        if (hits.length) work.push([n, n.data, hits]);
      }
    };
    const wrap = () => {
      const t0 = performance.now();
      for (; done < work.length && performance.now() - t0 < SLICE_MS; done++) {
        const [n, data, hits] = work[done];
        if (!n.isConnected || n.data !== data) continue;
        const frag = doc.createDocumentFragment();
        let last = 0;
        for (const [at, text, d] of hits) {
          if (at > last) frag.append(data.slice(last, at));
          const s = doc.createElement('me-term');
          s.tabIndex = 0;
          s.dataset.meTerm = d.id;
          s.textContent = text;
          frag.append(s);
          last = at + text.length;
          count++;
        }
        if (last < data.length) frag.append(data.slice(last));
        n.replaceWith(frag);
      }
    };
    const loop = () => {
      const t1 = performance.now();
      (scanned ? wrap : scan)();
      busy += performance.now() - t1;
      if (!scanned || done < work.length) return idle(loop);
      ME.markMs = Math.round(busy);
      ME.terms = count;
      ME.done = true;
      refreshMarks();
    };
    loop();
  }

  let tipFor = null;
  function showTip(span) {
    const d = defs[span.dataset.meTerm];
    if (!d) return;
    tipFor = span;
    $.tip.querySelector('b').textContent = d.term;
    $.tip.querySelector('span').textContent = d.def;
    span.setAttribute('aria-description', d.def);
    $.tip.hidden = false;
    place($.tip, span.getBoundingClientRect(), (top, bottom, h, H) => bottom + 8 + h <= H - 8 || top - 8 - h < 8);
  }
  function hideTip(span) {
    if (span && span !== tipFor) return;
    tipFor = null;
    $.tip.hidden = true;
  }

  // Document listeners start once the controls exist (scroll restoration can fire scroll events earlier).
  function listen() {
    doc.addEventListener('click', e => {
      const t = e.target;
      if (!(t instanceof Element) || t === host || e.button !== 0) return;
      const sel = getSelection();
      if (sel.isCollapsed) {
        const at = caretAt(e.clientX, e.clientY);
        const hit = at && state.comments.find(c => !c.resolved && spans.has(c.id) && rangeAt(...spans.get(c.id)).isPointInRange(at[0], at[1]));
        if (hit) openThread(hit);
      }
      if (mode !== 'serve' || !editOn || e.defaultPrevented || editing?.el.contains(t)) return;
      const link = t.closest('a[href]');
      if (link && (e.metaKey || e.ctrlKey || e.shiftKey)) return;
      if (!sel.isCollapsed || (e.pointerType === 'touch' && t.closest('me-term'))) return;
      const el = editTarget(t);
      if (!el) return;
      if (link) e.preventDefault();
      startEdit(el, e.clientX, e.clientY);
    });
    doc.addEventListener('input', e => {
      if (!editing || e.target !== editing.el) return;
      ix = null;
      editing.dirty = true;
      clearTimeout(editing.timer);
      const ed = editing;
      ed.timer = setTimeout(() => save(ed), 1500);
    });
    // Keys typed into text being edited never reach the page's own shortcuts (slide decks use Space, arrows, letters).
    for (const type of ['keydown', 'keyup', 'keypress']) addEventListener(type, e => {
      if (!editing || !editing.el.contains(e.target)) return;
      e.stopPropagation();
      if (type !== 'keydown') return;
      if ((e.key === 'Enter' && !e.shiftKey) || e.key === 'Escape') { e.preventDefault(); editing.el.blur(); }
      if (e.key.toLowerCase() === 's' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); save(editing); }
      if (e.key === 'Tab' && !e.shiftKey && !e.metaKey && !e.ctrlKey && !e.altKey && gut && !$.gut.hidden) { e.preventDefault(); gutFrom = editing.el; gutHeld = true; $['g-c'].focus(); }
    }, true);
    doc.addEventListener('paste', e => {
      if (!editing || !editing.el.contains(e.target)) return;
      e.preventDefault();
      doc.execCommand('insertText', false, e.clipboardData.getData('text/plain'));
    });
    doc.addEventListener('focusout', e => {
      if (editing && e.target === editing.el && !editing.el.contains(e.relatedTarget)) { finishEdit(); refreshMarks(); }
    });

    // ---------- keyboard shortcuts and selection tools ----------
    addEventListener('keydown', e => {
      const t = e.composedPath()[0];
      const typing = t.isContentEditable || t.closest?.('input,textarea,select');
      if ((e.metaKey || e.ctrlKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 'z' && !typing && undos.length) {
        e.preventDefault();
        e.stopImmediatePropagation();
        return undoDelete();
      }
      if (e.defaultPrevented || e.repeat || e.isComposing || e.metaKey || e.ctrlKey || e.altKey || e.shiftKey) return;
      if (e.key === 'Escape') { hideTip(); if (panelOpen && !composer?.isConnected && t.closest?.('.me-ui')) togglePanel(false); return; }
      const key = e.key.toLowerCase();
      if ((key !== 'c' && key !== 'h') || typing) return;
      if (selectionCommand(key)) { e.preventDefault(); e.stopImmediatePropagation(); }
    }, true);
    let selFrame = 0;
    doc.addEventListener('selectionchange', () => { cancelAnimationFrame(selFrame); selFrame = requestAnimationFrame(placeSelectionTools); });
    addEventListener('scroll', () => { if (!$.sel.hidden) placeSelectionTools(); if (tipFor) showTip(tipFor); if (gut) placeGutter(); }, {passive: true, capture: true});
    addEventListener('resize', () => { if (gut) placeGutter(); });
    doc.addEventListener('pointermove', e => {
      if (e.pointerType === 'touch' || gutHeld) return;
      cancelAnimationFrame(gutFrame);
      gutFrame = requestAnimationFrame(() => hoverBlock(blockAt(e.target)));
    }, {passive: true});
    html.addEventListener('pointerleave', () => hoverBlock(null));
    doc.addEventListener('pointerover', e => { const s = e.target.closest?.('me-term'); if (s) showTip(s); });
    doc.addEventListener('pointerout', e => { const s = e.target.closest?.('me-term'); if (s && e.pointerType !== 'touch' && !s.contains(e.relatedTarget)) hideTip(s); });
    doc.addEventListener('focusin', e => { if (e.target.localName === 'me-term') showTip(e.target); });
    doc.addEventListener('focusout', e => { if (e.target.localName === 'me-term') hideTip(e.target); });
    doc.addEventListener('pointerdown', e => { if (tipFor && !e.target.closest?.('me-term')) hideTip(); });
  }

  ready(async () => {
    buildUI();
    fitViewport();
    listen();
    initTheme();
    initSlideshow();
    await connect();
    $.bar.hidden = false;
    if (config.definitions) loaded(() => idle(markDefinitions));
    if (mode === 'serve') loaded(() => idle(() => findFileBlocks().catch(e => say('Delete is off: ' + e.message, true))));
  });
})();
