(function () {
  var num = function (v) { return (v == null || v === '') ? NaN : +v; };
  var f0 = d3.format(',.0f'), f1 = d3.format(',.1f');
  var show = function (v, unit) { return isFinite(v) ? (Math.abs(v) >= 100 ? f0(v) : f1(v)) + (unit || '') : 'not known'; };
  var S = window.bwState = window.bwState || {}; S.find = ''; S.village = null;
  var C = {};
  function rows(id) { var d = dash.data(id); return d.status === 'ok' ? d.data : null; }
  function villages() {
    var a = rows('villages'); if (!a) return null;
    if (C.v && C.vn === a.length) return C.v;
    C.vn = a.length; C.v = a.map(function (d) { return { code: String(d.code), name: d.village || '', tehsil: d.tehsil || '', block: d.block || '', d: d }; });
    return C.v;
  }
  function bodies() {
    var a = rows('bodies'); if (!a) return null;
    if (C.b && C.bn === a.length) return C.b;
    C.bn = a.length; C.b = a.map(function (d) { return { id: d.id, label: d.label || d.id, village: d.village || '', tehsil: d.tehsil || '', code: d.village_code == null ? '' : String(d.village_code), status: d.status || '', a75: num(d.wet_1975_76), a94: num(d.wet_1994_96), a13: num(d.wet_2013_19), foot: num(d.footprint_ha) }; });
    return C.b;
  }
  function yearly(code) {
    var a = rows('village_year'); if (!a) return null;
    if (!C.y || C.yn !== a.length) { C.yn = a.length; C.y = d3.group(a, function (d) { return String(d.code); }); }
    return (C.y.get(code) || []).map(function (d) { return { year: +d.year, forest: num(d.forest_pct), shrub: num(d.shrub_pct), crop: num(d.crop_pct), water: num(d.water_ha) }; }).sort(function (a, b) { return a.year - b.year; });
  }
  function hits() {
    var toks = S.find.toLowerCase().split(/[\s,]+/).filter(Boolean); if (!toks.length) return null;
    var ok = function (s) { s = s.toLowerCase(); return toks.every(function (t) { return s.indexOf(t) >= 0; }); };
    var rank = function (n) { return n.toLowerCase().indexOf(toks[0]) === 0 ? 0 : 1; };
    var V = (villages() || []).filter(function (v) { return ok(v.name + ' ' + v.tehsil + ' ' + v.block); }).sort(function (a, b) { return rank(a.name) - rank(b.name) || a.name.localeCompare(b.name); });
    var B = (bodies() || []).filter(function (b) { return ok(b.label + ' ' + b.village + ' ' + b.tehsil); }).sort(function (a, b) { return b.foot - a.foot; });
    return { v: V.slice(0, 12), b: B.slice(0, 10), more: Math.max(0, V.length - 12) + Math.max(0, B.length - 10) };
  }
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; }
  function openBody(id) { if (window.bwPick) window.bwPick(id); var t = document.querySelector('#body-detail'); if (t && t.scrollIntoView) t.scrollIntoView({ block: 'center' }); }

  dash.draw('sres', function (box) {
    box.replaceChildren();
    if (!S.find) return;
    if (!villages() || !bodies()) { box.appendChild(el('p', 'bw-sub', '—')); return; }
    var h = hits();
    if (!h.v.length && !h.b.length) { box.appendChild(el('p', 'bw-sub', 'No village or water body matches that.')); return; }
    h.v.forEach(function (v) {
      var b = el('button', 'bw-chip' + (v.code === S.village ? ' bw-chip-on' : ''), v.name + ' · village · ' + v.tehsil); b.type = 'button';
      b.addEventListener('click', function () { S.village = v.code; dash.draw('sres'); dash.draw('vprof'); try { history.replaceState(null, '', location.pathname + location.search + '#v=' + v.code); } catch (e) {} }); box.appendChild(b);
    });
    h.b.forEach(function (w) {
      var b = el('button', 'bw-chip', w.label + ' · water body · ' + w.tehsil); b.type = 'button';
      b.addEventListener('click', function () { if (w.code) S.village = w.code; dash.draw('sres'); dash.draw('vprof'); openBody(w.id); }); box.appendChild(b);
    });
    if (h.more) box.appendChild(el('span', 'bw-sub', h.more + ' more. Add the tehsil to narrow it.'));
  });

  function lineChart(host, data, keys, label, unit) {
    var w = Math.max(260, host.clientWidth || 420), h = 200, m = { t: 14, r: 62, b: 24, l: 40 };
    var pts = data.filter(function (d) { return keys.some(function (k) { return isFinite(d[k[0]]); }); });
    var top = d3.max(pts, function (d) { return d3.max(keys, function (k) { return isFinite(d[k[0]]) ? d[k[0]] : 0; }); }) || 1;
    var x = d3.scaleLinear().domain([1990, 2021]).range([m.l, w - m.r]), y = d3.scaleLinear().domain([0, top * 1.1]).nice().range([h - m.b, m.t]);
    var svg = d3.select(host).append('svg').attr('viewBox', '0 0 ' + w + ' ' + h).attr('role', 'img').attr('aria-label', label);
    svg.append('g').attr('class', 'bw-grid').selectAll('line').data(y.ticks(4)).join('line').attr('x1', m.l).attr('x2', w - m.r).attr('y1', y).attr('y2', y);
    svg.append('g').attr('class', 'bw-axis').attr('transform', 'translate(0,' + (h - m.b) + ')').call(d3.axisBottom(x).ticks(5).tickFormat(d3.format('d')));
    svg.append('g').attr('class', 'bw-axis').attr('transform', 'translate(' + m.l + ',0)').call(d3.axisLeft(y).ticks(4)).call(function (g) { g.select('.domain').remove(); });
    svg.append('text').attr('x', m.l).attr('y', 10).text(unit);
    keys.forEach(function (k, i) {
      var s = pts.filter(function (d) { return isFinite(d[k[0]]); }); if (!s.length) return;
      svg.append('path').datum(s).attr('d', d3.line().x(function (d) { return x(d.year); }).y(function (d) { return y(d[k[0]]); })).style('fill', 'none').style('stroke', dash.colors[i % dash.colors.length]).style('stroke-width', 2);
      var last = s[s.length - 1]; svg.append('text').attr('x', x(last.year) + 5).attr('y', y(last[k[0]]) + 4).text(k[1]);
    });
    var tipBox = el('div', 'bw-tip'); tipBox.hidden = true; host.appendChild(tipBox);
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', w - m.l - m.r).attr('height', h - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', function (e) {
        if (!pts.length) return; var p = d3.pointer(e, host), yr = x.invert(d3.pointer(e, svg.node())[0]);
        var d = pts.reduce(function (a, c) { return Math.abs(c.year - yr) < Math.abs(a.year - yr) ? c : a; });
        tipBox.replaceChildren(el('div', null, String(d.year))); tipBox.firstChild.style.fontWeight = '600';
        keys.forEach(function (k) { tipBox.appendChild(el('div', null, k[1] + ': ' + show(d[k[0]]) + ' ' + unit)); });
        tipBox.hidden = false; tipBox.style.left = Math.max(0, Math.min((host.clientWidth || w) - 170, p[0] + 12)) + 'px'; tipBox.style.top = Math.max(0, p[1] - 10) + 'px';
      }).on('pointerleave', function () { tipBox.hidden = true; });
  }

  dash.draw('vprof', function (box) {
    box.replaceChildren();
    var V = villages(), B = bodies();
    if (!S.village) return;
    if (!V || !B) { box.appendChild(el('p', 'bw-sub', '—')); return; }
    var v = V.filter(function (x) { return x.code === S.village; })[0];
    if (!v) { box.appendChild(el('p', 'bw-sub', 'This water body lies outside the mapped village outlines.')); return; }
    var d = v.d, card = el('div', 'bw-card bw-prof');
    card.appendChild(el('h3', 'bw-name', v.name));
    card.appendChild(el('p', 'bw-meta', ['Village', v.tehsil ? v.tehsil + ' tehsil' : '', v.block ? v.block + ' block' : '', d.gp ? d.gp + ' panchayat' : '', 'Census code ' + v.code].filter(Boolean).join(' · ')));
    var area = num(d.rec_area_ha), pct = function (x) { return isFinite(x) && area > 0 ? ' (' + f1(100 * x / area) + '%)' : ''; };
    var facts = [['Population, 2011', isFinite(num(d.pop)) ? f0(num(d.pop)) : 'not known'], ['Scheduled Tribe share, 2011', show(num(d.st_share_pct), '%')], ['Area in land records', show(area, ' ha')],
      ['Forest in records', show(num(d.rec_forest_ha), ' ha') + pct(num(d.rec_forest_ha))], ['Pasture in records', show(num(d.rec_pasture_ha), ' ha') + pct(num(d.rec_pasture_ha))], ['Culturable waste', show(num(d.rec_cultwaste_ha), ' ha') + pct(num(d.rec_cultwaste_ha))],
      ['Barren land', show(num(d.rec_barren_ha), ' ha') + pct(num(d.rec_barren_ha))], ['Non-farm use', show(num(d.rec_nonag_ha), ' ha') + pct(num(d.rec_nonag_ha))], ['Net sown', show(num(d.rec_netsown_ha), ' ha') + pct(num(d.rec_netsown_ha))]];
    var grid = el('div', 'bw-facts');
    facts.forEach(function (f) { var c = el('div', 'bw-fact'); c.appendChild(el('div', 'bw-card-l', f[0])); c.appendChild(el('div', 'bw-fact-v', f[1])); grid.appendChild(c); });
    card.appendChild(grid);
    card.appendChild(el('p', 'bw-sub', 'Land records are from the Census 2011 Village Directory.'));
    box.appendChild(card);
    var ys = yearly(v.code), two = el('div', 'bw-two'), c1 = el('div'), c2 = el('div');
    c1.appendChild(el('h3', 'bw-h3', 'Land cover from satellite, % of village')); var h1 = el('div', 'bw-chart bw-chart-s'); c1.appendChild(h1);
    c2.appendChild(el('h3', 'bw-h3', 'Water spread in the village, hectares')); var h2 = el('div', 'bw-chart bw-chart-s'); c2.appendChild(h2);
    two.appendChild(c1); two.appendChild(c2); box.appendChild(two);
    if (ys && ys.length) { lineChart(h1, ys, [['crop', 'Cropland'], ['forest', 'Forest'], ['shrub', 'Shrub']], 'Land cover of ' + v.name + ' by year', '%'); lineChart(h2, ys, [['water', 'Water']], 'Water spread in ' + v.name + ' by year', 'ha'); }
    else { h1.appendChild(el('p', 'bw-sub', 'No yearly reading.')); h2.appendChild(el('p', 'bw-sub', 'No yearly reading.')); }
    box.appendChild(el('h3', 'bw-h3', 'Water bodies in ' + v.name));
    var mine = B.filter(function (w) { return w.code === v.code; }).sort(function (a, b) { return b.foot - a.foot; });
    if (!mine.length) { box.appendChild(el('p', 'bw-sub', 'No water body of 1 hectare or more is mapped inside this village.')); return; }
    var wrap = el('div', 'bw-wide'), t = el('table', 'bw-table'), th = el('tr');
    ['Water body', 'Status', '1975-76, ha', '1994/96, ha', '2013/19, ha'].forEach(function (s, i) { th.appendChild(el('th', i > 1 ? 'bw-num' : '', s)); });
    var head = el('thead'); head.appendChild(th); t.appendChild(head); var tb = el('tbody');
    mine.forEach(function (w) {
      var tr = el('tr', 'bw-pick'); tr.tabIndex = 0;
      [[w.label, ''], [w.status, ''], [isFinite(w.a75) ? show(w.a75) : '', 'bw-num'], [isFinite(w.a94) ? show(w.a94) : '', 'bw-num'], [isFinite(w.a13) ? show(w.a13) : '', 'bw-num']].forEach(function (c) { tr.appendChild(el('td', c[1], c[0])); });
      tr.addEventListener('click', function () { openBody(w.id); }); tr.addEventListener('keydown', function (e) { if (e.key === 'Enter') openBody(w.id); });
      tb.appendChild(tr);
    });
    t.appendChild(tb); wrap.appendChild(t); box.appendChild(wrap);
    box.appendChild(el('p', 'bw-sub', 'Click a row to see that water body year by year.'));
  });

  window.bwOpenVillage = function (code) { S.village = code; dash.draw('vprof'); };
  document.querySelectorAll('#bw-find').forEach(function (n) { n.addEventListener('input', function (e) { S.find = e.target.value.trim(); dash.draw('sres'); }); });
})();
