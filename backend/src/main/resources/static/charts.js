/* Small SVG chart helpers (no external libraries, so the dashboard works offline). */
(function () {
  const PALETTE = ['#1e4a8c', '#0f9d8a', '#e0a100', '#c2410c', '#7c3aed', '#0e7490', '#be185d', '#4d7c0f'];
  const GREEN = '#137a3d', RED = '#b42318', GRID = '#e3e8ef', MUTED = '#667085';

  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const inr0 = (v) => (v < 0 ? '-' : '') + '\u20B9' + Math.round(Math.abs(v)).toLocaleString('en-IN');

  /** Doughnut chart. items = [{label, value}] with positive values. */
  function doughnut(el, items, opts) {
    opts = opts || {};
    const total = items.reduce((s, i) => s + i.value, 0);
    if (!items.length || total <= 0) { el.innerHTML = '<p class="note">No data to show.</p>'; return; }
    const r = 70, c = 2 * Math.PI * r;
    let offset = 0, rings = '', legend = '';
    items.forEach((it, i) => {
      const frac = it.value / total, len = frac * c, color = PALETTE[i % PALETTE.length];
      rings += '<circle r="' + r + '" cx="100" cy="100" fill="none" stroke="' + color + '" stroke-width="34" ' +
        'stroke-dasharray="' + len + ' ' + (c - len) + '" stroke-dashoffset="' + (-offset) + '" transform="rotate(-90 100 100)">' +
        '<title>' + esc(it.label) + ': ' + (frac * 100).toFixed(1) + '% (' + inr0(it.value) + ')</title></circle>';
      offset += len;
      legend += '<span><i style="background:' + color + '"></i>' + esc(it.label) + ' ' + (frac * 100).toFixed(1) + '%</span>';
    });
    el.innerHTML =
      '<svg viewBox="0 0 200 200" width="100%" style="max-height:230px" role="img" aria-label="' + esc(opts.label || 'Allocation chart') + '">' + rings +
      '<text x="100" y="96" text-anchor="middle" font-size="11" fill="' + MUTED + '">Total</text>' +
      '<text x="100" y="115" text-anchor="middle" font-size="14" font-weight="650" fill="#1b2433">' + inr0(total) + '</text></svg>' +
      '<div class="legend">' + legend + '</div>';
  }

  /** Horizontal bars. items = [{label, value}]. opts.signed colours positives green, negatives red. */
  function bars(el, items, opts) {
    opts = opts || {};
    if (!items.length) { el.innerHTML = '<p class="note">No data to show.</p>'; return; }
    const fmt = opts.format || inr0;
    const longest = Math.max.apply(null, items.map((i) => String(i.label).length));
    const labelW = Math.max(100, longest * 7.2 + 14), valueW = 96, rowH = 30, W = labelW + valueW + 250, plotW = W - labelW - valueW;
    const hasNeg = items.some((i) => i.value < 0);
    const max = Math.max.apply(null, items.map((i) => Math.abs(i.value)).concat([1e-9]));
    const zeroX = labelW + (hasNeg ? plotW / 2 : 0);
    const scale = (hasNeg ? plotW / 2 : plotW) / max;
    let body = '';
    items.forEach((it, i) => {
      const y = i * rowH + 6, w = Math.abs(it.value) * scale;
      const x = it.value >= 0 ? zeroX : zeroX - w;
      const color = opts.signed ? (it.value >= 0 ? GREEN : RED) : PALETTE[0];
      body += '<text x="' + (labelW - 8) + '" y="' + (y + 15) + '" text-anchor="end" font-size="12.5" fill="#1b2433">' + esc(it.label) + '</text>' +
        '<rect x="' + x + '" y="' + y + '" width="' + Math.max(w, 1) + '" height="20" rx="3" fill="' + color + '"><title>' + esc(it.label) + ': ' + fmt(it.value) + '</title></rect>' +
        '<text x="' + (labelW + plotW + 8) + '" y="' + (y + 15) + '" font-size="12.5" fill="' + (opts.signed ? color : '#1b2433') + '">' + fmt(it.value) + '</text>';
    });
    const H = items.length * rowH + 10;
    el.innerHTML = '<svg viewBox="0 0 ' + W + ' ' + H + '" width="100%" role="img" aria-label="' + esc(opts.label || 'Bar chart') + '">' +
      '<line x1="' + zeroX + '" x2="' + zeroX + '" y1="0" y2="' + H + '" stroke="' + GRID + '"/>' + body + '</svg>';
  }

  /** Line chart. cfg = {dates, series:[{name, values, color}], format(v), baseline}. */
  function lines(el, cfg) {
    const n = cfg.dates.length;
    if (n < 2) { el.innerHTML = '<p class="note">Not enough data.</p>'; return; }
    const W = 640, H = 270, m = { l: 54, r: 14, t: 14, b: 30 };
    const pw = W - m.l - m.r, ph = H - m.t - m.b;
    const all = [].concat.apply([], cfg.series.map((s) => s.values));
    let lo = Math.min.apply(null, all), hi = Math.max.apply(null, all);
    if (cfg.baseline != null) { lo = Math.min(lo, cfg.baseline); hi = Math.max(hi, cfg.baseline); }
    const pad = (hi - lo) * 0.06 || 0.01; lo -= pad; hi += pad;
    const X = (i) => m.l + (i / (n - 1)) * pw, Y = (v) => m.t + (1 - (v - lo) / (hi - lo)) * ph;
    const fmt = cfg.format || ((v) => v.toFixed(2));

    // "nice" tick spacing (1, 2, 5 x 10^n) so the axis shows round numbers
    const raw = (hi - lo) / 4, mag = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / mag;
    const step = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * mag;
    let grid = '';
    for (let k = Math.ceil(lo / step); k <= Math.floor(hi / step); k++) {
      const v = k * step, y = Y(v);
      grid += '<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + y + '" y2="' + y + '" stroke="' + GRID + '"/>' +
        '<text x="' + (m.l - 8) + '" y="' + (y + 4) + '" text-anchor="end" font-size="11.5" fill="' + MUTED + '">' + fmt(v) + '</text>';
    }
    if (cfg.baseline != null) {
      grid += '<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + Y(cfg.baseline) + '" y2="' + Y(cfg.baseline) + '" stroke="#98a2b3" stroke-dasharray="4 4"/>';
    }
    const xl = [0, Math.floor((n - 1) / 2), n - 1].map((i, k) =>
      '<text x="' + X(i) + '" y="' + (H - 8) + '" text-anchor="' + (k === 0 ? 'start' : k === 2 ? 'end' : 'middle') + '" font-size="11.5" fill="' + MUTED + '">' + esc(cfg.dates[i]) + '</text>').join('');
    const paths = cfg.series.map((s) => {
      let d = '';
      s.values.forEach((v, i) => { d += (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(v).toFixed(1); });
      return '<path d="' + d + '" fill="none" stroke="' + s.color + '" stroke-width="2" stroke-linejoin="round"/>';
    }).join('');
    const legend = cfg.series.map((s) => '<span><i style="background:' + s.color + '"></i>' + esc(s.name) + '</span>').join('');

    el.innerHTML = '<div class="chart-wrap"><svg viewBox="0 0 ' + W + ' ' + H + '" width="100%" role="img" aria-label="' + esc(cfg.label || 'Line chart') + '">' +
      grid + paths + xl + '<line class="cross" y1="' + m.t + '" y2="' + (H - m.b) + '" stroke="#98a2b3" style="display:none"/></svg>' +
      '<div class="chart-tip"></div></div><div class="legend">' + legend + '</div>';

    const svg = el.querySelector('svg'), tip = el.querySelector('.chart-tip'), cross = el.querySelector('.cross');
    svg.addEventListener('mousemove', (ev) => {
      const rect = svg.getBoundingClientRect();
      const i = Math.round((((ev.clientX - rect.left) / rect.width) * W - m.l) / pw * (n - 1));
      if (i < 0 || i >= n) { tip.style.display = 'none'; cross.style.display = 'none'; return; }
      cross.setAttribute('x1', X(i)); cross.setAttribute('x2', X(i)); cross.style.display = '';
      tip.innerHTML = '<b>' + esc(cfg.dates[i]) + '</b><br>' + cfg.series.map((s) => esc(s.name) + ': ' + fmt(s.values[i])).join('<br>');
      tip.style.display = 'block'; tip.style.transform = 'translate(-50%, 0)';
      tip.style.left = (X(i) / W * rect.width) + 'px'; tip.style.top = '8px';
    });
    svg.addEventListener('mouseleave', () => { tip.style.display = 'none'; cross.style.display = 'none'; });
  }

  window.Charts = { doughnut: doughnut, bars: bars, lines: lines, PALETTE: PALETTE, esc: esc };
})();
