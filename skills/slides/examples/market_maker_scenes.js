/* The first hedge, in execution order. Horizontal spacing separates fills in a
   single simulated second. The clock sets the position line, its dot and labels. */
(() => {
  'use strict';
  const event = DeckData.firstHedge;
  const marks = event.positions;
  const x = marks.map((_, i) => 124 + i * 221);
  const floor = Math.floor(Math.min(...marks) / 400) * 400;
  const y = Scenes.helpers.scale(0, floor, 61, 266);
  const tickValues = [];
  for (let value = 0; value >= floor; value -= 400) tickValues.push(value);
  const steps = [[x[0], y(marks[0])]];
  for (let i = 1; i < x.length; i++) {
    const atFill = (x[i - 1] + x[i]) / 2;
    steps.push([atFill, y(marks[i - 1])], [atFill, y(marks[i])], [x[i], y(marks[i])]);
  }
  const interval = 1.35;
  const duration = interval * (marks.length - 1) + .28;
  const stops = x.slice(1, -1).map((_, i) => interval * (i + 1) + .26);
  function label(px, py, words, color, size=20, weight=400, anchor='middle') {
    return `<text x="${px}" y="${py}" text-anchor="${anchor}" style="font-size:${size}px;fill:var(--${color});font-weight:${weight}">${words}</text>`;
  }
  const fmt = value => value.toLocaleString('en-US').replace('-', '−');
  Scenes.define('first-hedge', {
    duration, stops, viewBox: '0 0 1120 396',
    label: 'Inventory before the order, after each resting fill, and after the hedge',
    cues: event.cues.map((sentence, i) => [i * interval, sentence]),
    markup(h) {
      let svg = label(0, 24, 'Position (XYZ)', 'ink', 20, 600, 'start');
      for (const value of tickValues) {
        const yy = y(value), trigger = value === -event.limit;
        svg += `<line x1="82" x2="1089" y1="${yy}" y2="${yy}" stroke="var(--${trigger ? 'axis' : 'line'})" stroke-dasharray="${trigger ? '5 5' : 'none'}"/>`;
        svg += label(69, yy+6, fmt(value), 'ink-soft', 20, 400, 'end');
      }
      svg += label(1090, y(-event.limit)-10, 'Hedge trigger', 'muted', 19, 500, 'end');
      svg += '<path data-part="line" fill="none" stroke="var(--position)" stroke-width="3" stroke-linejoin="round"/>';
      svg += '<circle data-part="head" r="5.4" fill="var(--position)" stroke="var(--bg)" stroke-width="2"/>';
      marks.forEach((position, i) => {
        const px = x[i], py = y(position);
        let labels = `<circle cx="${px}" cy="${py}" r="5" fill="var(--position)" stroke="var(--bg)" stroke-width="2"/>`;
        labels += label(px,py-13,fmt(position),'ink',26,600);
        labels += label(px,305,event.names[i],'ink',21,600);
        if (i) labels += label(px,333,event.deltas[i-1],i === marks.length - 1 ? 'hedge' : 'sell',20,550);
        svg += h.part('event-' + i, labels);
      });
      svg += '<text x="560" y="383" text-anchor="middle" class="axis-title" data-axis="x">Execution sequence (one simulated second)</text>';
      return svg;
    },
    update(svg, time, h) {
      const progress = h.clamp(time / (duration - .28));
      const px = h.lerp(x[0], x[x.length-1], progress);
      const segment = h.upto(steps, px);
      const tip = segment[segment.length-1];
      h.q(svg,'line').setAttribute('d',h.path(segment));
      h.move(svg,'head',tip[0],tip[1]);
      h.show(svg,'head',h.clamp((duration-time)/.2));
      marks.forEach((_,i) => h.show(svg,'event-'+i,i === 0 ? 1 : h.ease((time-i*interval)/.24)));
    }
  });
})();
