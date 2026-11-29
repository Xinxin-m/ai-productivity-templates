// Literature review site: side menu, theme, paper cards, filter, search and math.
// Reads window.SITE from site-data.js (loaded before this file). No build step, works from file://.
(() => {
  'use strict';
  const SITE = window.SITE || {nav: [], papers: []};
  const root = document.documentElement;
  const $ = (sel, el = document) => el.querySelector(sel);
  const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];

  // Theme: the stored choice wins; otherwise the head script followed the system setting.
  const themeBtn = $('#theme-toggle');
  if (themeBtn) themeBtn.addEventListener('click', () => {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem('litrev-theme', root.dataset.theme); } catch (e) {}
  });

  // Side menu: built from SITE.nav so a new page is one entry in site-data.js.
  const side = $('#sidebar');
  const navBtn = $('#nav-toggle');
  const here = location.pathname.split('/').pop() || 'index.html';
  if (side) {
    const nav = document.createElement('nav');
    for (const group of SITE.nav) {
      const box = document.createElement('div');
      box.className = 'nav-group';
      const label = document.createElement('p');
      label.textContent = group.group;
      box.append(label);
      for (const page of group.pages) {
        const a = document.createElement('a');
        a.href = page.href;
        a.textContent = page.title;
        if (page.href === here) a.setAttribute('aria-current', 'page');
        box.append(a);
      }
      nav.append(box);
    }
    side.append(nav);
    const closeMenu = () => { side.classList.remove('open'); if (navBtn) navBtn.setAttribute('aria-expanded', 'false'); };
    if (navBtn) navBtn.addEventListener('click', () => navBtn.setAttribute('aria-expanded', String(side.classList.toggle('open'))));
    $$('a', side).forEach(a => a.addEventListener('click', closeMenu));
    document.addEventListener('keydown', e => { if (e.key === 'Escape') closeMenu(); });
  }

  // Math: KaTeX auto-render on \( \) and \[ \]. Offline, the TeX source stays readable.
  if (typeof window.renderMathInElement === 'function') {
    window.renderMathInElement(document.body, {
      delimiters: [{left: '\\[', right: '\\]', display: true}, {left: '\\(', right: '\\)', display: false}],
      throwOnError: false,
    });
  }
  // A display equation wider than the column scrolls sideways; say so under it.
  function updateMathCues() {
    $$('.math-scroll').forEach(box => {
      let cue = box.nextElementSibling;
      if (!(cue && cue.classList.contains('math-cue'))) cue = null;
      const wide = box.clientWidth > 0 && box.scrollWidth > box.clientWidth + 4;
      if (wide && !cue) {
        cue = document.createElement('span');
        cue.className = 'math-cue';
        cue.textContent = 'Scroll sideways for the full equation →';
        box.after(cue);
      } else if (!wide && cue) cue.remove();
    });
  }
  window.addEventListener('load', updateMathCues);
  window.addEventListener('resize', updateMathCues);

  // Paper cards: one button opens the details region it controls.
  function setPaper(btn, open) {
    const region = document.getElementById(btn.getAttribute('aria-controls'));
    if (!region) return;
    region.hidden = !open;
    btn.setAttribute('aria-expanded', String(open));
    btn.firstChild.textContent = open ? 'Close Paper Details ' : 'Read Paper Details ';
    btn.querySelector('span').textContent = open ? '−' : '+';
    if (open) requestAnimationFrame(updateMathCues);
  }
  $$('.paper-toggle').forEach(b => b.addEventListener('click', () => setPaper(b, b.getAttribute('aria-expanded') !== 'true')));
  $$('.expand-all').forEach(b => b.addEventListener('click', () =>
    $$('.paper:not([hidden]) .paper-toggle').forEach(t => setPaper(t, b.dataset.action === 'expand'))));

  // Filter: matches title, authors and finding text of each card.
  $$('.paper-filter').forEach(input => {
    const papers = $$('.paper');
    const count = $('.filter-count');
    const update = () => {
      const q = input.value.trim().toLowerCase();
      let n = 0;
      papers.forEach(p => {
        const text = (p.dataset.search || p.querySelector('.paper-overview').textContent).toLowerCase();
        const hit = !q || text.includes(q);
        p.hidden = !hit;
        if (hit) n++;
      });
      if (count) count.textContent = n + ' of ' + papers.length + ' shown';
    };
    input.addEventListener('input', update);
    update();
  });

  // A link to page.html#paper-id opens that paper's details.
  function openFromHash() {
    const el = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (el && el.classList.contains('paper')) {
      const btn = $('.paper-toggle', el);
      if (btn) setPaper(btn, true);
      el.scrollIntoView({block: 'start'});
    }
  }
  window.addEventListener('hashchange', openFromHash);
  openFromHash();

  // Search: pages from SITE.nav plus papers from SITE.papers.
  const dialog = $('#site-search');
  const openBtn = $('#search-toggle');
  const input = $('#site-search-input');
  const results = $('#site-search-results');
  const index = [];
  for (const g of SITE.nav) for (const p of g.pages) index.push({title: p.title, url: p.href, kind: g.group, summary: p.summary || ''});
  for (const p of SITE.papers || []) index.push({title: p.title, url: p.href, kind: 'Paper', summary: [p.authors, p.year].filter(Boolean).join(', ')});
  function render() {
    const q = input.value.trim().toLowerCase();
    const hits = (q ? index.filter(x => (x.title + ' ' + x.summary).toLowerCase().includes(q)) : index.filter(x => x.kind !== 'Paper')).slice(0, 40);
    results.replaceChildren();
    if (!hits.length) { results.textContent = 'No matching pages or papers.'; return; }
    for (const x of hits) {
      const a = document.createElement('a');
      a.href = x.url;
      const strong = document.createElement('strong');
      strong.textContent = x.title;
      const meta = document.createElement('span');
      meta.textContent = x.kind + (x.summary ? ' · ' + x.summary : '');
      a.append(strong, meta);
      a.addEventListener('click', () => dialog.close());
      results.append(a);
    }
  }
  function openSearch() { render(); dialog.showModal(); openBtn.setAttribute('aria-expanded', 'true'); input.focus(); }
  if (dialog && openBtn) {
    openBtn.addEventListener('click', openSearch);
    $('#search-close').addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => openBtn.setAttribute('aria-expanded', 'false'));
    dialog.addEventListener('click', e => {
      const r = dialog.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close();
    });
    input.addEventListener('input', render);
    document.addEventListener('keydown', e => {
      const typing = e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement;
      if (e.key === '/' && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); openSearch(); }
    });
  }
})();
