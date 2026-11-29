/* Scene engine: a scene is a function of time, drawn into one SVG.
   Scenes.define(id, { duration, stops, cues, viewBox, markup(h), update(svg, t, h) })
     duration  seconds for the whole scene
     stops     times (s) where playback holds until the next click or arrow key: one idea per step.
               No stops: the scene plays to its end by itself (a click during it jumps to the end).
     cues      [[time, 'sentence shown under the scene'], ...] read in order, last one reached stays
     markup    returns the SVG inner markup; every movable piece is wrapped with h.part(name, inner)
     update    given t, set each part's opacity, position or path: pure in t, so any t can be drawn
   One clock: everything in the SVG (the moving dot, the chart beside it, its marker and cursor) is drawn by the
   same update(t), so a chart can never run ahead of or behind the scene it explains.
   h is the helper set below. Final state = update at t = duration: reduced motion and print show it.
   Data computed by the deck's build script is in window.DeckData (Deck.data() in deck_kit.py). */
(function () {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const ease = x => { x = clamp(x); return x * x * (3 - 2 * x); };
  const FADE = .6;
  const vis = (t, a, b) => ease((t - a) / FADE) * (b === undefined ? 1 : 1 - ease((t - b) / FADE));
  // A marker that pops in at time a: grows past full size and settles (scale factor, 0 before a).
  const pop = (t, a, d = .45) => { const x = clamp((t - a) / d); if (x <= 0) return 0; const c = 1.9; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  const lerp = (a, b, f) => a + (b - a) * f;
  const part = (name, inner, cls = 'hidden-part') => `<g data-part="${name}" class="${cls}">${inner}</g>`;
  const q = (svg, name) => svg.querySelector(`[data-part="${name}"]`);
  const show = (svg, name, v) => { const n = q(svg, name); if (n) n.style.opacity = String(clamp(v)); };
  const move = (svg, name, x, y = 0, k = 1) => { const n = q(svg, name); if (n) n.setAttribute('transform', `translate(${x.toFixed(1)} ${y.toFixed(1)})` + (k === 1 ? '' : ` scale(${k.toFixed(3)})`)); };
  // Morph: two point lists of equal length, blended by f in [0,1]. Same point count is the whole trick.
  const blend = (A, B, f) => A.map((p, i) => [lerp(p[0], B[i][0], f), lerp(p[1], B[i][1], f)]);
  const path = (pts, close = false) => pts.length ? 'M ' + pts.map(p => p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join(' L ') + (close ? ' Z' : '') : '';
  // Smooth curve through the points (monotone cubic: no overshoot between points). x must increase.
  function smooth(pts) {
    const n = pts.length; if (n < 3) return path(pts);
    const dx = [], s = [], m = [];
    for (let i = 0; i < n - 1; i++) { dx[i] = pts[i + 1][0] - pts[i][0]; s[i] = (pts[i + 1][1] - pts[i][1]) / (dx[i] || 1e-9); }
    m[0] = s[0]; m[n - 1] = s[n - 2];
    for (let i = 1; i < n - 1; i++) m[i] = s[i - 1] * s[i] <= 0 ? 0 : 3 * (dx[i - 1] + dx[i]) / ((2 * dx[i] + dx[i - 1]) / s[i - 1] + (dx[i] + 2 * dx[i - 1]) / s[i]);
    let d = `M ${pts[0][0].toFixed(1)} ${pts[0][1].toFixed(1)}`;
    for (let i = 0; i < n - 1; i++) {
      const h = dx[i] / 3, a = pts[i], b = pts[i + 1];
      d += ` C ${(a[0] + h).toFixed(1)} ${(a[1] + m[i] * h).toFixed(1)} ${(b[0] - h).toFixed(1)} ${(b[1] - m[i + 1] * h).toFixed(1)} ${b[0].toFixed(1)} ${b[1].toFixed(1)}`;
    }
    return d;
  }
  // Linear scale from data [d0, d1] to pixels [r0, r1]; scale.log for a log axis.
  const scale = (d0, d1, r0, r1) => v => r0 + (v - d0) / (d1 - d0) * (r1 - r0);
  scale.log = (d0, d1, r0, r1) => v => r0 + (Math.log(v) - Math.log(d0)) / (Math.log(d1) - Math.log(d0)) * (r1 - r0);
  // The part of a series (x increasing) up to x, ending exactly at x: a line that grows with the clock.
  function upto(pts, x) {
    if (!pts.length || x < pts[0][0]) return [];
    const out = [];
    for (let i = 0; i < pts.length; i++) {
      if (pts[i][0] <= x) { out.push(pts[i]); continue; }
      const a = pts[i - 1], b = pts[i], f = (x - a[0]) / (b[0] - a[0]);
      out.push([x, lerp(a[1], b[1], f)]); break;
    }
    return out;
  }
  // Value of a series at x (linear between points, held at the ends).
  function at(pts, x) {
    if (x <= pts[0][0]) return pts[0][1];
    for (let i = 1; i < pts.length; i++) if (pts[i][0] >= x) { const a = pts[i - 1], b = pts[i]; return lerp(a[1], b[1], (x - a[0]) / (b[0] - a[0])); }
    return pts[pts.length - 1][1];
  }
  // Axis markup for one chart panel: horizontal gridlines, ticks, baseline and titles. Returns an SVG string.
  //   box [left, top, right, bottom] in px; xs, ys scales; xticks/yticks [[value, label], ...];
  //   xtitle (gets data-axis="x"), ytitle (written horizontally above the axis, data-axis="y").
  function axes(o) {
    const [L, T, R, B] = o.box; let s = '';
    (o.yticks || []).forEach(([v, lab]) => { const y = o.ys(v).toFixed(1); s += `<line class="grid" x1="${L}" x2="${R}" y1="${y}" y2="${y}"/><text class="tick" x="${L - 10}" y="${(+y + 5.5).toFixed(1)}" text-anchor="end">${lab}</text>`; });
    (o.xticks || []).forEach(([v, lab]) => {
      const x = o.xs(v).toFixed(1);
      const marks = `<line class="axis" x1="${x}" x2="${x}" y1="${B}" y2="${B + 6}"/>`
        + (lab === '' ? '' : `<text class="tick" x="${x}" y="${B + 25}" text-anchor="middle">${lab}</text>`);
      s += o.xAt ? `<g data-at="${o.xAt(v)}">${marks}</g>` : marks;
    });
    s += `<line class="axis" x1="${L}" x2="${R}" y1="${B}" y2="${B}"/>`;
    if (o.xtitle) s += `<text class="axis-title" data-axis="x" x="${(L + R) / 2}" y="${B + 52}" text-anchor="middle">${o.xtitle}</text>`;
    if (o.ytitle) s += `<text class="axis-title" data-axis="y" x="${L - 10}" y="${T - 14}" text-anchor="start">${o.ytitle}</text>`;
    return s;
  }
  const fmt = (v, d = 0) => v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const signed = (v, d = 0, pre = '') => (v < 0 ? '−' : '+') + pre + fmt(Math.abs(v), d);
  // Prepare one path once. Straight segments and steps use a binary search on their
  // vertices. For a cubic curve, sample the SVG path itself at the moving x coordinate.
  function pathSampler(pathNode) {
    const d = pathNode.getAttribute('d');
    if (/^[MLHV\s,0-9.+-]+$/.test(d)) {
      const points = [];
      let x = 0, y = 0;
      for (const [, op, args] of d.matchAll(/([MLHV])([^MLHV]*)/g)) {
        const values = args.trim().split(/[\s,]+/).map(Number);
        for (let i = 0; i < values.length;) {
          if (op === 'H') x = values[i++];
          else if (op === 'V') y = values[i++];
          else { x = values[i++]; y = values[i++]; }
          points.push([x, y]);
        }
      }
      return { first: points[0][0], last: points[points.length - 1][0], y(x) {
        let lo = 0, hi = points.length;
        while (lo < hi) {
          const m = (lo + hi) >>> 1;
          if (points[m][0] <= x) lo = m + 1; else hi = m;
        }
        const a = points[Math.max(0, lo - 1)], b = points[Math.min(lo, points.length - 1)];
        return b[0] === a[0] ? a[1] : lerp(a[1], b[1], clamp((x - a[0]) / (b[0] - a[0])));
      }};
    }
    const length = pathNode.getTotalLength();
    return { first: pathNode.getPointAtLength(0).x, last: pathNode.getPointAtLength(length).x, y(x) {
      let lo = 0, hi = length;
      for (let i = 0; i < 20; i++) {
        const m = (lo + hi) / 2;
        if (pathNode.getPointAtLength(m).x < x) lo = m; else hi = m;
      }
      return pathNode.getPointAtLength((lo + hi) / 2).y;
    }};
  }

  let clipId = 0;
  const traceRenderers = new WeakMap();
  // Compile a data-trace group into draw(fraction). The dot uses the clipped line's x,
  // including when several irregularly sampled traces share an explicit data-x0/x1.
  function traceRenderer(group) {
    if (traceRenderers.has(group)) return traceRenderers.get(group);
    const pathNode = group.querySelector('[data-head]'), svg = group.ownerSVGElement;
    const sample = pathSampler(pathNode), bounds = svg.viewBox.baseVal;
    const left = Number(group.dataset.x0 ?? sample.first), right = Number(group.dataset.x1 ?? sample.last);
    const clip = document.createElementNS(NS, 'clipPath'), rect = document.createElementNS(NS, 'rect');
    clip.id = 'deck-trace-' + ++clipId;
    clip.setAttribute('clipPathUnits', 'userSpaceOnUse');
    rect.setAttribute('x', bounds.x - 16);
    rect.setAttribute('y', bounds.y - 16);
    rect.setAttribute('height', bounds.height + 32);
    clip.append(rect);
    let defsNode = svg.querySelector(':scope > defs');
    if (!defsNode) { defsNode = document.createElementNS(NS, 'defs'); svg.prepend(defsNode); }
    defsNode.append(clip);
    const dot = document.createElementNS(NS, 'circle');
    dot.setAttribute('class', 'moving-head ' + (group.getAttribute('class') || ''));
    dot.setAttribute('fill', pathNode.getAttribute('stroke') || 'var(--ink)');
    dot.setAttribute('stroke', 'var(--bg)');
    dot.setAttribute('stroke-width', 2);
    dot.setAttribute('r', 5);
    dot.setAttribute('pointer-events', 'none');
    // Keep the head in the path's coordinate system and under later labels or insets.
    group.after(dot);
    const draw = fraction => {
      const f = clamp(fraction), x = lerp(left, right, f);
      if (f === 1) group.removeAttribute('clip-path');
      else group.setAttribute('clip-path', 'url(#' + clip.id + ')');
      rect.setAttribute('width', f === 0 ? 0 : Math.max(0, x - bounds.x + 16));
      const visible = f > 0 && f < 1 && x >= sample.first && x <= sample.last;
      dot.style.opacity = visible ? '1' : '0';
      if (visible) { dot.setAttribute('cx', x); dot.setAttribute('cy', sample.y(x)); }
    };
    traceRenderers.set(group, draw);
    return draw;
  }

  // A batch of timed ticks, event labels or HTML observations. Prepare once, then
  // call draw(seconds) beside a custom scene's motion. The last fade ends at duration.
  function timedMarks(root) {
    const fades = [...root.querySelectorAll('[data-at]')].map(node => [node, Number(node.dataset.at)]);
    const duration = fades.reduce((end, [, onset]) => Math.max(end, onset + .26), 0);
    return {duration, draw(t) {
      for (const [node, onset] of fades) node.style.opacity = String(ease((t - onset) / .26));
    }};
  }

  const helpers = { clamp, ease, vis, pop, lerp, part, q, show, move, blend, path, smooth, scale, upto, at, axes,
                    fmt, signed, NS, traceRenderer, timedMarks };
  const defs = {};
  const reduced = () => window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function prepareScene(host) {
    const id = host.dataset.scene, spec = defs[id];
    if (!spec) throw new RangeError('Unknown scene: ' + id);
    const box = host.querySelector('.stagebox'), cue = host.querySelector('.cue');
    box.innerHTML = `<svg viewBox="${spec.viewBox || '0 0 1150 440'}" role="img" aria-label="${spec.label || id}" style="width:100%;height:100%;overflow:visible">${spec.markup(helpers)}</svg>`;
    const svg = box.firstChild, D = spec.duration;
    let lastCue = -2;
    const draw = t => {
      spec.update(svg, t, helpers);
      let k = -1; (spec.cues || []).forEach((c, i) => { if (t >= c[0]) k = i; });
      if (k !== lastCue) { lastCue = k; cue.textContent = k < 0 ? '' : spec.cues[k][1]; }
      host.dataset.finished = t >= D ? 'true' : 'false';
      host.dataset.time = t.toFixed(2);
    };
    return {duration: D, stops: spec.stops || [], draw};
  }

  function playback(D, stops, render) {
    let t = 0, running = false, raf = 0, t0 = 0, hold = D;
    stops = stops.slice().sort((a, b) => a - b);
    const nextStop = x => stops.find(v => v > x + 1e-6) ?? D;
    const draw = () => render(t);
    const tick = now => {
      if (!running) return;
      t = Math.min(hold, (now - t0) / 1000);
      draw();
      if (t >= hold) { running = false; return; }
      raf = requestAnimationFrame(tick);
    };
    const api = {
      play() { if (running || D <= 0) return; if (reduced()) return api.finish(); if (t >= D) t = 0; hold = nextStop(t); running = true; t0 = performance.now() - t * 1000; raf = requestAnimationFrame(tick); },
      pause() { running = false; cancelAnimationFrame(raf); },
      reset() { api.pause(); t = 0; draw(); },
      finish() { api.pause(); t = D; draw(); },
      seek(x) { api.pause(); t = clamp(x, 0, D); draw(); },
      // One click per step: a click during a segment jumps to its stop; a click at a stop starts the next segment.
      step() { if (t >= D) return false; if (running) { api.pause(); t = hold; draw(); return true; } t = Math.min(t + 1e-4, D); api.play(); return true; },
      back() { const prev = stops.filter(v => v < t - 1e-3).pop(); if (prev === undefined && t <= 1e-3) return false; api.pause(); t = prev === undefined ? 0 : prev; hold = t; draw(); return true; },
      get duration() { return D; },
      get time() { return t; },
      get finished() { return t >= D; }
    };
    draw();
    return api;
  }

  function mount(host) {
    const scene = prepareScene(host);
    const marks = timedMarks(host);
    return playback(scene.duration, scene.stops, t => { scene.draw(t); marks.draw(t); });
  }

  // One clock for a whole slide, including any DOM observations and CSS builds.
  // A fresh list of animations on entry also picks up text added by an editing layer.
  function mountSlide(slide) {
    const host = slide.querySelector('[data-scene]'), scene = host && prepareScene(host);
    const figure = slide.querySelector('[data-figure]');
    const holds = figure && figure.dataset.stops ? figure.dataset.stops.split(',').map(Number) : [];
    const marks = timedMarks(slide);
    const traces = [...slide.querySelectorAll('[data-trace]')]
      .filter(group => !host || !host.contains(group)).map(traceRenderer);
    const animations = slide.getAnimations({subtree: true}).filter(a =>
      a.effect.target !== slide && Number.isFinite(a.effect.getComputedTiming().endTime));
    animations.forEach(a => a.pause());
    const duration = Math.max(0, Number(figure?.dataset.duration || 0), scene?.duration || 0,
      traces.length ? 2.95 : 0, marks.duration, ...animations.map(a => a.effect.getComputedTiming().endTime / 1000));
    const clock = playback(duration, scene ? scene.stops : holds, t => {
      if (scene) scene.draw(Math.min(scene.duration, t));
      marks.draw(t);
      for (const draw of traces) draw((t - .35) / 2.60);
      for (const anim of animations) anim.currentTime = t * 1000;
      if (figure) { figure.dataset.time = t.toFixed(3); figure.dataset.finished = String(t >= duration); }
    });
    clock.stepped = Boolean(scene || holds.length);
    return clock;
  }

  window.Scenes = { define: (id, spec) => { defs[id] = spec; }, mount, mountSlide, helpers };
})();
