/* Viewer: one slide at a time on a fixed 1280 x 720 stage, scaled to the window with a CSS transform.
   Public API (stable, for other tools such as an editing layer): window.deck
     deck.present()   start the slideshow from the current slide: full screen where the browser allows it,
                      no control bar (it shows while the pointer moves), click or tap advances
     deck.exit()      leave the slideshow (Esc and leaving full screen do the same)
     deck.presenting  true during a slideshow
     deck.next(), deck.prev(), deck.go(i), deck.replay(); deck.index (0-based), deck.count
     deck.seek(seconds)  pause and draw the requested time on the current slide, clamped to its duration
     deck.duration, deck.time  end and current time of the slide in seconds (0 for a still slide)
     Reduced motion, ?static and print select the final state.
   Events on window: 'deck:present', 'deck:exit', 'deck:slide' (detail: { index }). */
(function () {
  'use strict';
  const W = 1280, H = 720;
  const slides = [...document.querySelectorAll('section.slide')];
  const root = document.documentElement, deckEl = document.getElementById('deck');
  const pos = document.querySelector('#controls .pos'), notes = document.getElementById('notes-panel');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let clock;
  let index = 0, presenting = false, awake = 0;

  const params = new URLSearchParams(location.search);
  const dark = params.get('theme') ? params.get('theme') === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  root.dataset.theme = dark ? 'dark' : 'light';
  if (params.has('static')) root.classList.add('static');
  const still = () => motion.matches || params.has('static') || matchMedia('print').matches;

  function fit() {
    const bar = presenting ? 0 : 56;
    root.style.setProperty('--scale', Math.min(innerWidth / W, (innerHeight - bar) / H).toFixed(4));
  }
  addEventListener('resize', fit); fit();

  slides.forEach((s, i) => { s.dataset.n = i + 1; });
  const emit = (name, detail) => dispatchEvent(new CustomEvent(name, { detail }));

  function show(n, from) {
    if (clock) clock.pause();
    index = Math.max(0, Math.min(slides.length - 1, Math.trunc(Number(n)) || 0));
    slides.forEach((s, i) => s.classList.toggle('active', i === index));
    pos.textContent = (index + 1) + ' / ' + slides.length;
    history.replaceState(null, '', location.pathname + location.search + '#' + (index + 1));
    clock = Scenes.mountSlide(slides[index]);
    if (still() || from === 'back') clock.finish(); else clock.play();
    if (root.classList.contains('presenter')) paintNotes();
    emit('deck:slide', { index });
  }
  function paintNotes() {
    const n = slides[index].querySelector('aside.notes');
    notes.innerHTML = '<b>Notes, slide ' + (index + 1) + '</b><br>' + (n ? n.innerHTML : '<i>No notes on this slide.</i>');
  }
  // Explicit scene stops take a click. Ordinary charts and text build automatically.
  const next = () => {
    if (!still() && clock.stepped && clock.step()) return;
    if (index < slides.length - 1) show(index + 1);
  };
  const prev = () => {
    if (!still() && clock.stepped && clock.back()) return;
    if (index > 0) show(index - 1, 'back');
  };
  const replay = () => { clock.reset(); if (still()) clock.finish(); else clock.play(); };
  const seek = seconds => clock.seek(still() ? clock.duration : Number(seconds) || 0);
  const theme = () => { root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'; };

  // ---- slideshow ----
  function present() {
    if (presenting) return;
    presenting = true;
    root.classList.add('presenting');
    const fs = root.requestFullscreen || root.webkitRequestFullscreen;
    if (fs && !(document.fullscreenElement || document.webkitFullscreenElement)) {
      try { const p = fs.call(root); if (p && p.catch) p.catch(() => {}); } catch (e) { /* full window instead */ }
    }
    fit(); show(index);
    emit('deck:present', { index });
  }
  function exit() {
    if (!presenting) return;
    presenting = false;
    root.classList.remove('presenting', 'pointer-awake');
    const fsEl = document.fullscreenElement || document.webkitFullscreenElement;
    const leave = document.exitFullscreen || document.webkitExitFullscreen;
    if (fsEl && leave) { try { const p = leave.call(document); if (p && p.catch) p.catch(() => {}); } catch (e) { /* already out */ } }
    fit();
    emit('deck:exit', { index });
  }
  const onFs = () => { if (presenting && !(document.fullscreenElement || document.webkitFullscreenElement)) exit(); fit(); };
  document.addEventListener('fullscreenchange', onFs);
  document.addEventListener('webkitfullscreenchange', onFs);
  addEventListener('mousemove', () => {
    if (!presenting) return;
    root.classList.add('pointer-awake'); clearTimeout(awake);
    awake = setTimeout(() => root.classList.remove('pointer-awake'), 2500);
  });
  // In a slideshow a click or tap on the stage advances; the left fifth of the window goes back.
  document.getElementById('viewport').addEventListener('click', e => {
    if (!presenting || e.defaultPrevented || e.button !== 0) return;
    if (e.target.closest('a, button, input, textarea, select, .hv, [contenteditable=true]')) return;
    if (getSelection && String(getSelection())) return;
    (e.clientX < innerWidth / 5 ? prev : next)();
  });

  window.deck = {
    present, exit, next, prev, replay, seek,
    get duration() { return clock.duration; },
    get time() { return clock.time; },
    go: i => show(i),
    get presenting() { return presenting; },
    get index() { return index; },
    get count() { return slides.length; }
  };

  document.addEventListener('keydown', e => {
    if (e.metaKey || e.ctrlKey || e.altKey || /^(input|textarea|select)$/i.test((e.target || {}).tagName || '') || (e.target && e.target.isContentEditable)) return;
    const k = e.key;
    if (k === 'ArrowRight' || k === 'PageDown' || k === ' ') { e.preventDefault(); next(); }
    else if (k === 'ArrowLeft' || k === 'PageUp') { e.preventDefault(); prev(); }
    else if (k === 'Home') show(0); else if (k === 'End') show(slides.length - 1);
    else if (k === 'Escape') { if (presenting) exit(); }
    else if (k === 'r' || k === 'R') replay();
    else if (k === 'e' || k === 'E') clock.finish();
    else if (k === 't' || k === 'T') theme();
    else if (k === 'n' || k === 'N') { root.classList.toggle('presenter'); paintNotes(); }
    else if (k === 'f' || k === 'F' || k === 'p' || k === 'P') { presenting ? exit() : present(); }
  });
  document.getElementById('controls').addEventListener('click', e => {
    const a = e.target.closest('button'); if (!a) return;
    ({ prev, next, replay, theme, present, exit })[a.dataset.act]();
  });
  let x0 = null, y0 = null;
  addEventListener('touchstart', e => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
  addEventListener('touchend', e => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0; x0 = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) (dx < 0 ? next : prev)();
  });
  addEventListener('hashchange', () => { const n = parseInt(location.hash.slice(1), 10); if (n && n - 1 !== index) show(n - 1); });
  motion.addEventListener('change', () => show(index));
  addEventListener('beforeprint', () => {
    clock.finish();
    slides.forEach((s, i) => { if (i !== index) Scenes.mountSlide(s).finish(); });
  });
  document.addEventListener('mouseover', e => {
    const h = e.target.closest && e.target.closest('.hv'); if (!h) return;
    const t = h.querySelector('.tip'); t.style.left = '0'; t.style.right = 'auto';
    const r = t.getBoundingClientRect(), s = parseFloat(getComputedStyle(root).getPropertyValue('--scale')) || 1;
    const stage = deckEl.getBoundingClientRect();
    if (r.right > stage.right - 8 * s) { t.style.left = 'auto'; t.style.right = '0'; }
  });

  show(Math.max(0, (parseInt(location.hash.slice(1), 10) || 1) - 1));
})();
