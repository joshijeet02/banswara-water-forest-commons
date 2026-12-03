(function () {
  var num = function (v) { return (v == null || v === '') ? NaN : +v; };
  var f0 = d3.format(',.0f'), f1 = d3.format(',.1f');
  var ha = function (v) { return !isFinite(v) ? 'no reading' : (Math.abs(v) >= 100 ? f0(v) : f1(v)); };
  var S = window.bwState = { body: 'BW0085', q: '', status: '', x: 'st', y: 'forest_pct', yi: 23, timer: null };
  var cache = {};
  function rows(id) { var d = dash.data(id); return d.status === 'ok' ? d.data : null; }
  function failed(id) { var s = dash.data(id).status; return s === 'error' || s === 'missing'; }
  function msg(el, ids) {
    var bad = ids.some(failed);
    var p = document.createElement('p');
    p.className = bad ? 'bw-err' : 'bw-sub';
    p.textContent = bad ? 'This part could not load its data.' : '—';
    el.replaceChildren(p);
  }
  function tip(el) {
    var t = document.createElement('div'); t.className = 'bw-tip'; t.hidden = true; el.appendChild(t);
    return {
      show: function (lines, x, y) {
        t.replaceChildren();
        lines.forEach(function (l, i) { var d = document.createElement('div'); d.textContent = l; if (i === 0) d.style.fontWeight = '600'; t.appendChild(d); });
        t.hidden = false;
        var w = el.clientWidth, tw = t.offsetWidth || 160;
        t.style.left = Math.max(0, Math.min(w - tw - 4, x + 12)) + 'px';
        t.style.top = Math.max(0, y - 10) + 'px';
      },
      hide: function () { t.hidden = true; }
    };
  }
  function text(name, fn) {
    dash.draw(name, function (el) { var s = null; try { s = fn(); } catch (e) { s = null; } el.textContent = (s == null ? '—' : s); });
  }

  dash.calc('status_counts', {
    inputs: ['bodies'], title: 'Water bodies by status',
    description: 'Number of water bodies in each status class.',
    fn: function (bodies) {
      var m = d3.rollup(bodies, function (v) { return v.length; }, function (d) { return d.status; });
      return Array.from(m, function (e) { return { status: e[0], n: e[1] }; });
    }
  });

  // headline text
  function panel(col) { var r = rows('panel'); return r && r[0] ? f0(num(r[0][col])) : null; }
  text('p-n', function () { return panel('panel_n'); });
  text('p-now', function () { return panel('wet_2013_19'); });
  text('p-then', function () { return panel('wet_1975_76'); });
  function count(status) { var d = dash.data('status_counts'); if (d.status !== 'ok' || !d.data) return null; var r = d.data.filter(function (x) { return x.status === status; })[0]; return r ? f0(r.n) : '0'; }
  text('c-shrunk', function () { return count('shrunk by half or more since 1975-76'); });
  text('c-built', function () { return count('built 1977-1994'); });
  text('c-new', function () { return count('new since mid-1990s'); });
  function rec(period, col) { var r = rows('records'); if (!r) return null; var x = r.filter(function (d) { return d.period === period; })[0]; return x ? String(num(x[col])) : null; }
  text('c-past', function () { return rec('2011', 'pasture_pct'); });
  text('c-past0', function () { return rec('1960-61', 'pasture_pct'); });

  // ---------- water bodies
  var STATUS = ['present since 1970s', 'shrunk by half or more since 1975-76', 'built 1977-1994', 'new since mid-1990s', 'small or unclear before 1989', 'river', 'large reservoir'];
  function statusColor(s) { var i = STATUS.indexOf(s); if (i === 4 || i < 0) return 'var(--cds-chart-muted)'; if (i === 1) return 'var(--cds-chart-status-critical)'; return dash.colors[[0, 0, 1, 2, 0, 3, 4][i] % dash.colors.length]; }
  function bodies() {
    var r = rows('bodies'); if (!r) return null;
    if (cache.bodies && cache.bodiesN === r.length) return cache.bodies;
    cache.bodiesN = r.length;
    cache.bodies = r.map(function (d) {
      return { id: d.id, label: d.label || d.id, village: d.village || '', tehsil: d.tehsil || '', status: d.status || '', basis: d.name_basis || '', gaz: d.gaz_year || '', foot: num(d.footprint_ha), lon: num(d.lon), lat: num(d.lat), a75: num(d.wet_1975_76), a94: num(d.wet_1994_96), a13: num(d.wet_2013_19), lo: num(d.wet_1975_76_low), hi: num(d.wet_1975_76_high), ty: num(d.typical_2010s), su10: num(d.summer_2010s), river: d.river || '', note: d.local_note || '' };
    }).sort(function (a, b) { return b.foot - a.foot; });
    return cache.bodies;
  }
  function pctChange(b) { return (isFinite(b.a75) && isFinite(b.a13) && b.a75 >= 5 && b.foot >= 5) ? 100 * (b.a13 - b.a75) / b.a75 : NaN; }
  function chg(b) { var p = pctChange(b); return !isFinite(p) ? '' : (p > 500 ? 'filled later' : (p > 0 ? '+' : '') + f0(p) + '%'); }
  function chgClass(b) { var p = pctChange(b); return !isFinite(p) ? '' : (p <= -25 ? 'bw-down' : (p >= 25 ? 'bw-up' : '')); }
  function match(b) {
    if (S.status && b.status !== S.status) return false;
    if (S.q) { var q = S.q.toLowerCase(); if ((b.label + ' ' + b.village + ' ' + b.tehsil).toLowerCase().indexOf(q) < 0) return false; }
    return true;
  }
  function pick(id) { S.body = id; ['btable', 'bmap', 'bname', 'bmeta', 'bstory', 'bchart', 'bstats'].forEach(function (n) { dash.draw(n); }); }
  window.bwPick = pick;
  function pickLink(id) { pick(id); try { history.replaceState(null, '', location.pathname + location.search + '#b=' + id); } catch (e) {} }

  dash.draw('btable', function (tb) {
    var B = bodies(); if (!B) { tb.replaceChildren(); return; }
    var list = B.filter(match).slice(0, 120);
    var cur = B.filter(function (b) { return b.id === S.body; })[0];
    if (cur && list.indexOf(cur) < 0 && match(cur)) list.unshift(cur);
    tb.replaceChildren.apply(tb, list.map(function (b) {
      var tr = document.createElement('tr'); tr.className = 'bw-pick' + (b.id === S.body ? ' bw-on' : ''); tr.setAttribute('data-key', b.id); tr.tabIndex = 0;
      [[b.label, ''], [b.tehsil, ''], [isFinite(b.a75) ? ha(b.a75) : '\u2013', 'bw-num'], [isFinite(b.a94) ? ha(b.a94) : '\u2013', 'bw-num'], [isFinite(b.a13) ? ha(b.a13) : '\u2013', 'bw-num'], [chg(b), 'bw-num ' + chgClass(b)]].forEach(function (c) { var td = document.createElement('td'); td.textContent = c[0]; if (c[1]) td.className = c[1]; tr.appendChild(td); });
      tr.addEventListener('click', function () { pickLink(b.id); });
      tr.addEventListener('keydown', function (e) { if (e.key === 'Enter') pickLink(b.id); });
      return tr;
    }));
  });

  dash.draw('bmap', function (el) {
    var B = bodies(); if (!B) { msg(el, ['bodies']); return; }
    el.replaceChildren();
    var w = Math.max(260, el.clientWidth || 400), k = Math.cos(23.5 * Math.PI / 180);
    var bd0 = rows('boundary') || [], all = B.map(function (b) { return [b.lon, b.lat]; }).concat(bd0.map(function (d) { return [+d.lon, +d.lat]; }));
    var lon = d3.extent(all, function (p) { return p[0]; }), lat = d3.extent(all, function (p) { return p[1]; });
    var h = Math.round(w * (lat[1] - lat[0]) / ((lon[1] - lon[0]) * k)) + 20;
    var x = d3.scaleLinear().domain(lon).range([14, w - 14]), y = d3.scaleLinear().domain(lat).range([h - 14, 14]);
    var r = d3.scaleSqrt().domain([1, 13000]).range([2.2, 30]).clamp(true);
    var svg = d3.select(el).append('svg').attr('viewBox', '0 0 ' + w + ' ' + h).attr('role', 'img').attr('aria-label', 'Map of water bodies in Banswara district, sized by area and coloured by status');
    var bd = rows('boundary');
    if (bd && bd.length) {
      var parts = d3.group(bd, function (d) { return d.part; });
      parts.forEach(function (pts) { svg.append('path').attr('d', d3.line().x(function (d) { return x(+d.lon); }).y(function (d) { return y(+d.lat); })(pts) + 'Z').style('fill', 'none').style('stroke', 'var(--cds-chart-axis)').style('stroke-width', 1.2); });
    }
    var T = tip(el);
    svg.selectAll('circle').data(B.slice().sort(function (a, b) { return b.foot - a.foot; })).join('circle')
      .attr('cx', function (b) { return x(b.lon); }).attr('cy', function (b) { return y(b.lat); }).attr('r', function (b) { return r(b.foot); })
      .style('fill', function (b) { return statusColor(b.status); })
      .style('fill-opacity', function (b) { return match(b) ? 0.75 : 0.08; })
      .style('stroke', function (b) { return b.id === S.body ? 'var(--color-fg)' : 'none'; }).style('stroke-width', 2)
      .style('cursor', 'pointer')
      .on('click', function (e, b) { pickLink(b.id); })
      .on('pointermove', function (e, b) { var p = d3.pointer(e, el); T.show([b.label, b.status, 'Wet years 2013/19: ' + ha(b.a13) + ' ha'], p[0], p[1]); })
      .on('pointerleave', T.hide);
    var sel = B.filter(function (b) { return b.id === S.body; })[0];
    if (sel) svg.append('text').attr('x', Math.min(w - 90, x(sel.lon) + r(sel.foot) + 4)).attr('y', y(sel.lat) + 4).text(sel.label).style('fill', 'var(--color-fg)');
  });

  var LEG = [['present since 1970s', 'Present since 1970s'], ['shrunk by half or more since 1975-76', 'Shrunk by half or more'], ['built 1977-1994', 'Appeared 1977 to 1994'], ['new since mid-1990s', 'New since mid-1990s'], ['river', 'River stretch'], ['large reservoir', 'Large reservoir'], ['small or unclear before 1989', 'Small or unclear']];
  dash.draw('blegend', function (el) {
    el.replaceChildren.apply(el, LEG.map(function (l) { var s = document.createElement('span'); s.className = 'bw-leg'; var d = document.createElement('i'); d.style.background = statusColor(l[0]); s.appendChild(d); s.appendChild(document.createTextNode(l[1])); return s; }));
  });
  dash.draw('bstats', function (el) {
    var b = current(); if (!b) { el.replaceChildren(); return; }
    var hid = hidden(b);
    var items = [['Wet years 1975-76', isFinite(b.a75) ? ha(b.a75) + ' ha' : 'no reading', isFinite(b.a75) ? 'likely ' + ha(b.lo) + ' to ' + ha(b.hi) : 'too small or not seen'], ['Wet years 1994 and 1996', isFinite(b.a94) ? ha(b.a94) + ' ha' : (hid ? 'no full reading' : ha(b.a94)), ''], ['Wet years 2013 and 2019', isFinite(b.a13) ? ha(b.a13) + ' ha' : (hid ? 'no full reading' : ha(b.a13)), !isFinite(b.a13) && hid ? '' : chg(b) ? (chg(b) === 'filled later' ? 'filled after 1976' : chg(b) + ' since 1975-76') : '']];
    el.replaceChildren.apply(el, items.map(function (it) { var c = document.createElement('div'); c.className = 'bw-card bw-stat'; [['bw-card-l', it[0]], ['bw-big bw-big-s', it[1]], ['bw-card-l', it[2]]].forEach(function (p) { var d = document.createElement('div'); d.className = p[0]; d.textContent = p[1]; c.appendChild(d); }); return c; }));
  });
  dash.draw('movers', function (el) {
    var B = bodies(); if (!B) { el.replaceChildren(); return; }
    var L = B.filter(function (b) { return b.status !== 'river' && b.status !== 'large reservoir' && isFinite(pctChange(b)); });
    var mk = function (title, list) {
      var box = document.createElement('div'), h = document.createElement('h3'); h.className = 'bw-h3'; h.textContent = title; box.appendChild(h);
      list.forEach(function (b) { var r = document.createElement('button'); r.type = 'button'; r.className = 'bw-mover'; var n = document.createElement('span'); n.textContent = b.label + (b.tehsil ? ', ' + b.tehsil : ''); var v = document.createElement('span'); v.className = 'bw-num ' + chgClass(b); v.textContent = ha(b.a75) + ' to ' + ha(b.a13) + ' ha (' + chg(b) + ')'; r.appendChild(n); r.appendChild(v); r.addEventListener('click', function () { pickLink(b.id); var t = document.querySelector('#body-detail'); if (t) t.scrollIntoView({ block: 'center' }); }); box.appendChild(r); });
      return box;
    };
    var down = L.slice().sort(function (a, b) { return (a.a13 - a.a75) - (b.a13 - b.a75); }).slice(0, 8), up = L.slice().sort(function (a, b) { return (b.a13 - b.a75) - (a.a13 - a.a75); }).slice(0, 8);
    el.replaceChildren(mk('Lost the most water spread', down), mk('Gained the most water spread', up));
  });
  function current() { var B = bodies(); if (!B) return null; return B.filter(function (b) { return b.id === S.body; })[0] || B.filter(function (b) { return b.status !== 'river' && b.status !== 'large reservoir'; })[0] || B[0]; }

  function hidden(b) { var s = series(b.id); if (!s) return false; var tm = s.filter(function (d) { return !d.mss; }); return tm.length > 0 && tm.filter(function (d) { return isFinite(d.v); }).length < tm.length / 2 && tm.some(function (d) { return isFinite(d.on); }); }
  function story(b) {
    var own = !/^(Water body|River stretch)/.test(b.label), nm = own ? b.label : 'This water body', out = [];
    var A = isFinite(b.a75) ? ha(b.a75) + ' hectares' : '', N = isFinite(b.a13) ? ha(b.a13) + ' hectares' : '', p = (isFinite(b.a75) && isFinite(b.a13) && b.a75 >= 1) ? 100 * (b.a13 - b.a75) / b.a75 : NaN;
    var late = isFinite(b.a75) && isFinite(b.a13) && b.a75 < 0.3 * b.a13;
    if (hidden(b)) {
      if (isFinite(b.a75) && b.a75 >= 1) out.push(nm + ' showed ' + A + ' of open water in 1975-76.');
      var rec = d3.max(series(b.id) || [], function (d) { return d.year >= 2010 && isFinite(d.on) ? d.on : NaN; });
      out.push((out.length ? 'For most later years' : 'For most years') + ' the satellite has no full reading here, only a part reading in October and November.');
      if (b.note) out.push(b.note);
      else if (isFinite(b.a75) && b.a75 >= 3 && isFinite(rec) && rec < 0.6 * b.a75) out.push('Those part readings stay well below the 1970s figure. Either it holds less water now, or weeds and lotus cover part of it. A satellite cannot see water under plants.');
      else if (isFinite(rec)) out.push('The largest of those since 2010 is ' + ha(rec) + ' hectares.');
      return out.join(' ');
    }
    if (b.status === 'river' && b.foot >= 2000) {
      out.push('This is the backwater of a reservoir on the ' + (b.river ? b.river + ' ' : '') + 'river.' + (A && N ? ' It spread over ' + A + ' in the wet years of 1975-76 and ' + N + ' in 2013 and 2019.' : ''));
      return out.join(' ');
    }
    if (b.status === 'river') {
      out.push('This is a stretch of the ' + (b.river ? b.river + ' ' : '') + 'river. A satellite sees only the standing pools of a river.');
      if (A && N) out.push('It saw ' + A + ' of water here in the wet years of 1975-76 and ' + N + ' in 2013 and 2019.');
      return out.join(' ');
    }
    if (b.status === 'large reservoir') out.push(nm + ' is a large reservoir.' + (late && N ? ' It filled after 1976 and now spreads over ' + N + ' in a wet year.' : (N ? ' In a wet year it spreads over ' + N + '.' : '')));
    else if (b.status.indexOf('built 1977') === 0) out.push(nm + ' was not here in 1975-76. It was built or filled between 1977 and 1994.' + (N ? ' In a wet year it now spreads over ' + N + '.' : ''));
    else if (b.status.indexOf('new since') === 0) out.push(nm + ' held no water in the mid-1990s. It is new.' + (N ? ' In a wet year it now spreads over ' + N + '.' : ''));
    else if (b.status.indexOf('small or unclear') === 0) out.push('The old satellite could not measure ' + (own ? b.label : 'this water body') + ' well before 1989, so its past is unclear.' + (N ? ' In a wet year it now spreads over ' + N + '.' : ''));
    else if (!isFinite(p)) out.push(N ? nm + ' spreads over ' + N + ' in a wet year. There is no good reading from the 1970s to compare it with.' : nm + ' has no clear reading for recent wet years.');
    else {
      var then = A + ' in the wet years of 1975-76', now = N + ' in 2013 and 2019';
      if (p <= -50) out.push(nm + ' has lost about ' + f0(-p) + '% of its water spread in fifty years. It covered ' + then + ' and ' + now + '. Either it holds less water now, or weeds and lotus cover part of it.' + (b.note ? ' ' + b.note : ''));
      else if (p <= -20) out.push(nm + ' is smaller than it was fifty years ago. It covered ' + then + ' and ' + now + '. The old reading is rough, so the fall is likely but not certain.');
      else if (p < 20) out.push(nm + ' is about the size it was fifty years ago. It covered ' + then + ' and ' + now + '.');
      else out.push(nm + ' is bigger than it was fifty years ago. It covered ' + then + ' and ' + now + '.');
    }
    if (isFinite(b.ty) && b.ty >= 1 && isFinite(b.su10)) {
      if (b.su10 < 0.1 * b.ty) out.push('By April and May it is usually dry.');
      else if (b.su10 < 0.5 * b.ty) out.push('By April and May it usually shrinks to about ' + ha(b.su10) + ' hectares.');
      else out.push('It holds most of its water through the summer.');
    }
    return out.join(' ');
  }
  dash.draw('bstory', function (el) { var b = current(); if (!b || !rows('body_year')) { el.textContent = ''; return; } el.textContent = story(b); });
  text('bname', function () { var b = current(); return b ? b.label : null; });
  text('bmeta', function () {
    var b = current(); if (!b) return null;
    var parts = [b.village ? 'Village ' + b.village : '', b.tehsil ? b.tehsil + ' tehsil' : '', b.status, b.gaz ? 'Listed in the 1974 Gazetteer, completed ' + b.gaz : '', b.basis === 'village location only' ? 'Named here by its village' : ''];
    return parts.filter(Boolean).join(' · ');
  });

  function series(id) {
    var r = rows('body_year'); if (!r) return null;
    if (!cache.by || cache.byN !== r.length) { cache.byN = r.length; cache.by = d3.group(r, function (d) { return d.id; }); }
    return (cache.by.get(id) || []).map(function (d) { return { year: +d.year, mss: String(d.sensor).indexOf('MSS') >= 0, v: num(d.max_water_ha), on: num(d.oct_nov_ha), su: num(d.summer_ha), lo: num(d.low_ha), hi: num(d.high_ha) }; }).sort(function (a, b) { return a.year - b.year; });
  }
  dash.draw('bchart', function (el) {
    var b = current(), s = b ? series(b.id) : null;
    if (!s) { msg(el, ['bodies', 'body_year']); return; }
    el.replaceChildren();
    var w = Math.max(280, el.clientWidth || 480), h = 300, m = { t: 12, r: 14, b: 26, l: 46 };
    var tm = s.filter(function (d) { return !d.mss; }), ms = s.filter(function (d) { return d.mss && isFinite(d.v); });
    var seen = tm.filter(function (d) { return isFinite(d.v); }).length, thin = tm.length > 0 && seen < tm.length / 2 && tm.some(function (d) { return isFinite(d.on); });
    var top = d3.max(s, function (d) { return Math.max(isFinite(d.v) ? d.v : 0, isFinite(d.hi) ? d.hi : 0, thin && isFinite(d.on) ? d.on : 0); }) || 1;
    var x = d3.scaleLinear().domain([1971, 2022]).range([m.l, w - m.r]), y = d3.scaleLinear().domain([0, top * 1.08]).nice().range([h - m.b, m.t]);
    var svg = d3.select(el).append('svg').attr('viewBox', '0 0 ' + w + ' ' + h).attr('role', 'img').attr('aria-label', 'Water spread of ' + b.label + ' by year, in hectares');
    svg.append('g').attr('class', 'bw-grid').selectAll('line').data(y.ticks(5)).join('line').attr('x1', m.l).attr('x2', w - m.r).attr('y1', y).attr('y2', y);
    svg.append('g').attr('class', 'bw-axis').attr('transform', 'translate(0,' + (h - m.b) + ')').call(d3.axisBottom(x).ticks(w < 420 ? 5 : 10).tickFormat(d3.format('d')));
    svg.append('g').attr('class', 'bw-axis').attr('transform', 'translate(' + m.l + ',0)').call(d3.axisLeft(y).ticks(5).tickFormat(function (v) { return f0(v); })).call(function (g) { g.select('.domain').remove(); });
    svg.append('text').attr('x', m.l).attr('y', 10).text('hectares');
    var line = d3.line().defined(function (d) { return isFinite(d.v); }).x(function (d) { return x(d.year); }).y(function (d) { return y(d.v); });
    var sline = d3.line().defined(function (d) { return isFinite(d.su); }).x(function (d) { return x(d.year); }).y(function (d) { return y(d.su); });
    svg.append('path').datum(tm).attr('d', sline).style('fill', 'none').style('stroke', 'var(--cds-chart-muted)').style('stroke-width', 1.5).style('stroke-dasharray', '4 3');
    if (thin) svg.append('path').datum(tm).attr('d', d3.line().defined(function (d) { return isFinite(d.on); }).x(function (d) { return x(d.year); }).y(function (d) { return y(d.on); })).style('fill', 'none').style('stroke', dash.colors[0]).style('stroke-width', 1.2).style('opacity', 0.65);
    svg.append('path').datum(tm).attr('d', line).style('fill', 'none').style('stroke', dash.colors[0]).style('stroke-width', 2);
    svg.append('g').selectAll('line').data(ms.filter(function (d) { return isFinite(d.lo) && isFinite(d.hi); })).join('line').attr('x1', function (d) { return x(d.year); }).attr('x2', function (d) { return x(d.year); }).attr('y1', function (d) { return y(d.lo); }).attr('y2', function (d) { return y(d.hi); }).style('stroke', dash.colors[0]).style('stroke-width', 1.5);
    svg.append('g').selectAll('circle').data(ms).join('circle').attr('cx', function (d) { return x(d.year); }).attr('cy', function (d) { return y(d.v); }).attr('r', 3.5).style('fill', dash.colors[0]);
    var T = tip(el), dot = svg.append('circle').attr('r', 4).style('fill', 'none').style('stroke', 'var(--color-fg)').style('display', 'none');
    var pts = s.filter(function (d) { return isFinite(d.v) || (thin && isFinite(d.on)); });
    if (thin) { var nt = document.createElement('p'); nt.className = 'bw-sub'; nt.textContent = 'Thin line: the part reading from October and November, a low estimate.'; el.appendChild(nt); }
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', w - m.l - m.r).attr('height', h - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', function (e) {
        if (!pts.length) return; var p = d3.pointer(e, el), sx = d3.pointer(e, svg.node())[0], yr = x.invert(sx);
        var d = pts.reduce(function (a, c) { return Math.abs(c.year - yr) < Math.abs(a.year - yr) ? c : a; });
        var yv = isFinite(d.v) ? d.v : d.on; dot.style('display', null).attr('cx', x(d.year)).attr('cy', y(yv));
        var lines = [String(d.year), isFinite(d.v) ? 'Largest spread: ' + ha(d.v) + ' ha' : 'October-November: ' + ha(d.on) + ' ha'];
        if (d.mss) lines.push('Likely range ' + ha(d.lo) + ' to ' + ha(d.hi) + ' ha (60 m sensor)');
        if (isFinite(d.su)) lines.push('April-May: ' + ha(d.su) + ' ha');
        T.show(lines, p[0], p[1]);
      }).on('pointerleave', function () { T.hide(); dot.style('display', 'none'); });
  });

  // ---------- villages in motion
  var IND = {
    forest_pct: { label: 'Forest cover, % of village', get: function (r) { return num(r.forest_pct); } },
    shrub_pct: { label: 'Shrub land, % of village', get: function (r) { return num(r.shrub_pct); } },
    crop_pct: { label: 'Cropland, % of village', get: function (r) { return num(r.crop_pct); } },
    water_pct: { label: 'Water spread, % of village', sqrt: true, get: function (r, m) { return 100 * num(r.water_ha) / m.area; } },
    st: { label: 'Scheduled Tribe share, % (2011)', get: function (r, m) { return m.st; } },
    commons: { label: 'Pasture and culturable waste in records, % (2011)', get: function (r, m) { return m.commons; } },
    recforest: { label: 'Forest in land records, % (2011)', get: function (r, m) { return m.recforest; } }
  };
  function vdata() {
    var a = rows('villages'), b = rows('village_year'); if (!a || !b) return null;
    if (cache.v && cache.vN === b.length) return cache.v;
    var meta = new Map(a.map(function (d) { return [String(d.code), { name: d.village || '', tehsil: d.tehsil || '', pop: num(d.pop), area: num(d.map_area_ha), st: num(d.st_share_pct), commons: num(d.rec_commons_pct), recforest: num(d.rec_forest_pct) }]; }));
    var byYear = d3.group(b, function (d) { return +d.year; });
    cache.vN = b.length;
    cache.v = { meta: meta, byYear: byYear, years: Array.from(byYear.keys()).sort(d3.ascending), tehsils: Array.from(new Set(a.map(function (d) { return d.tehsil || ''; }))).sort(), all: b };
    return cache.v;
  }
  function gyear(V) { var i = Math.max(0, Math.min(V.years.length - 1, S.yi)); return V.years[i]; }
  text('gyear', function () { var V = vdata(); return V ? String(gyear(V)) : null; });
  function extent(V, key) {
    var k = 'ext_' + key; if (cache[k]) return cache[k];
    var hi = d3.max(V.all, function (r) { var m = V.meta.get(String(r.code)); if (!m) return NaN; var v = IND[key].get(r, m); return isFinite(v) ? v : NaN; }) || 1;
    return (cache[k] = [0, IND[key].sqrt ? hi : Math.max(100 * (hi > 99 ? 1 : 0), hi)]);
  }
  dash.draw('gap', function (el) {
    var V = vdata(); if (!V) { msg(el, ['villages', 'village_year']); cache.gsvg = null; return; }
    var w = Math.max(280, el.clientWidth || 600), h = Math.round(Math.max(320, Math.min(540, w * 0.62))), m = { t: 24, r: 16, b: 40, l: 50 };
    var yr = gyear(V), kx = S.x, ky = S.y;
    S.sel = S.sel || new Set(); S.teh = S.teh || new Set();
    var sig = [w, kx, ky, Array.from(S.teh).join(',')].join('|');
    var mk = function (key, range) { var e = extent(V, key); return (IND[key].sqrt ? d3.scaleSqrt() : d3.scaleLinear()).domain(e).range(range); };
    var x = mk(kx, [m.l, w - m.r]), y = mk(ky, [h - m.b, m.t]);
    var r = d3.scaleSqrt().domain([0, 6000]).range([1.5, 15]).clamp(true);
    var color = function (t) { var i = V.tehsils.indexOf(t); return dash.colors[(i < 0 ? 0 : i) % dash.colors.length]; };
    if (!cache.gsvg || cache.gsig !== sig || !el.querySelector('svg')) {
      el.replaceChildren();
      var lg = document.createElement('div'); lg.className = 'bw-legend bw-gleg';
      V.tehsils.forEach(function (t) { var on = !S.teh.size || S.teh.has(t); var b = document.createElement('button'); b.type = 'button'; b.className = 'bw-leg bw-legbtn'; b.style.opacity = on ? 1 : 0.4; b.setAttribute('aria-pressed', S.teh.has(t) ? 'true' : 'false'); var d = document.createElement('i'); d.style.background = color(t); b.appendChild(d); b.appendChild(document.createTextNode(t)); b.addEventListener('click', function () { if (S.teh.has(t)) S.teh.delete(t); else S.teh.add(t); dash.draw('gap'); }); lg.appendChild(b); });
      el.appendChild(lg);
      var svg = d3.select(el).append('svg').attr('viewBox', '0 0 ' + w + ' ' + h).attr('role', 'img').attr('aria-label', 'Bubble chart of villages by year');
      svg.append('g').attr('class', 'bw-grid').selectAll('line').data(y.ticks(5)).join('line').attr('x1', m.l).attr('x2', w - m.r).attr('y1', y).attr('y2', y);
      svg.append('g').attr('class', 'bw-axis').attr('transform', 'translate(0,' + (h - m.b) + ')').call(d3.axisBottom(x).ticks(w < 420 ? 4 : 8));
      svg.append('g').attr('class', 'bw-axis').attr('transform', 'translate(' + m.l + ',0)').call(d3.axisLeft(y).ticks(5)).call(function (g) { g.select('.domain').remove(); });
      svg.append('text').attr('x', w - m.r).attr('y', h - 6).attr('text-anchor', 'end').text(IND[kx].label);
      svg.append('text').attr('x', 4).attr('y', 10).text(IND[ky].label);
      svg.append('g').attr('class', 'bw-dots'); svg.append('g').attr('class', 'bw-sel').style('pointer-events', 'none');
      cache.gsvg = svg; cache.gsig = sig; cache.gtip = tip(el);
    }
    var pts = (V.byYear.get(yr) || []).map(function (rw) { var mm = V.meta.get(String(rw.code)); if (!mm) return null; return { code: String(rw.code), m: mm, x: IND[kx].get(rw, mm), y: IND[ky].get(rw, mm) }; }).filter(function (p) { return p && isFinite(p.x) && isFinite(p.y) && (!S.teh.size || S.teh.has(p.m.tehsil)); });
    pts.sort(function (a, b) { return (b.m.pop || 0) - (a.m.pop || 0); });
    var T = cache.gtip, moving = !!S.timer && !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: no-preference)').matches);
    var sel = cache.gsvg.select('.bw-dots').selectAll('circle').data(pts, function (p) { return p.code; });
    sel.exit().remove();
    var all = sel.enter().append('circle').attr('cx', function (p) { return x(p.x); }).attr('cy', function (p) { return y(p.y); })
      .style('fill-opacity', 0.55).style('stroke', 'var(--color-bg)').style('stroke-width', 0.5).merge(sel)
      .attr('r', function (p) { return r(p.m.pop || 0); }).style('fill', function (p) { return color(p.m.tehsil); })
      .style('cursor', 'pointer').style('fill-opacity', function (p) { return !S.sel.size ? 0.55 : (S.sel.has(p.code) ? 0.95 : 0.1); })
      .style('stroke', function (p) { return S.sel.has(p.code) ? 'var(--color-fg)' : 'var(--color-bg)'; }).style('stroke-width', function (p) { return S.sel.has(p.code) ? 1.5 : 0.5; })
      .style('display', function (p) { return S.only && S.sel.size && !S.sel.has(p.code) ? 'none' : null; })
      .on('click', function (e, p) { if (S.sel.has(p.code)) S.sel.delete(p.code); else S.sel.add(p.code); dash.draw('gap'); dash.draw('gsel'); })
      .on('pointermove', function (e, p) { var q = d3.pointer(e, el); T.show([p.m.name + ', ' + p.m.tehsil, String(yr), IND[kx].label + ': ' + f1(p.x), IND[ky].label + ': ' + f1(p.y), 'Population 2011: ' + (isFinite(p.m.pop) ? f0(p.m.pop) : 'not known')], q[0], q[1]); })
      .on('pointerleave', function () { T.hide(); });
    (moving ? all.transition().duration(450).ease(d3.easeLinear) : all).attr('cx', function (p) { return x(p.x); }).attr('cy', function (p) { return y(p.y); });    var layer = cache.gsvg.select('.bw-sel'); layer.selectAll('*').remove();
    if (S.sel.size) {
      if (!cache.vcode || cache.vcodeN !== V.all.length) { cache.vcodeN = V.all.length; cache.vcode = d3.group(V.all, function (d) { return String(d.code); }); }
      var yi = V.years.indexOf(yr);
      S.sel.forEach(function (code) {
        var mm = V.meta.get(code); if (!mm) return;
        var tr = (cache.vcode.get(code) || []).map(function (rw) { return { year: +rw.year, x: IND[kx].get(rw, mm), y: IND[ky].get(rw, mm) }; }).filter(function (d) { return isFinite(d.x) && isFinite(d.y) && V.years.indexOf(d.year) <= yi; }).sort(function (a, b) { return a.year - b.year; });
        if (!tr.length) return;
        layer.append('path').attr('d', d3.line().x(function (d) { return x(d.x); }).y(function (d) { return y(d.y); })(tr)).style('fill', 'none').style('stroke', color(mm.tehsil)).style('stroke-width', 1.5).style('opacity', 0.8);
        layer.selectAll(null).data(tr.slice(0, -1)).join('circle').attr('cx', function (d) { return x(d.x); }).attr('cy', function (d) { return y(d.y); }).attr('r', 2).style('fill', color(mm.tehsil));
        var last = tr[tr.length - 1], lx = x(last.x) + r(mm.pop || 0) + 4;
        layer.append('text').attr('x', lx > w - 90 ? x(last.x) - r(mm.pop || 0) - 4 : lx).attr('y', y(last.y) + 4).attr('text-anchor', lx > w - 90 ? 'end' : 'start').text(mm.name).style('fill', 'var(--color-fg)').style('font-weight', 600).style('paint-order', 'stroke').style('stroke', 'var(--color-bg)').style('stroke-width', 3);
      });
    }
  });
  dash.draw('gsel', function (box) {
    var V = vdata(); box.replaceChildren(); if (!V) return;
    S.sel = S.sel || new Set();
    var chip = function (text, cls, fn) { var b = document.createElement('button'); b.type = 'button'; b.className = 'bw-chip ' + cls; b.textContent = text; b.addEventListener('click', fn); box.appendChild(b); };
    var q = (S.vq || '').toLowerCase().split(/[\s,]+/).filter(Boolean);
    if (q.length) {
      var hit = []; V.meta.forEach(function (m, code) { if (hit.length < 8 && !S.sel.has(code) && isFinite(m.area) && q.every(function (t) { return (m.name + ' ' + m.tehsil).toLowerCase().indexOf(t) >= 0; })) hit.push([code, m]); });
      hit.forEach(function (h) { chip('+ ' + h[1].name + ' \u00b7 ' + h[1].tehsil, '', function () { S.sel.add(h[0]); dash.draw('gsel'); dash.draw('gap'); }); });
      if (!hit.length) { var p = document.createElement('span'); p.className = 'bw-sub'; p.textContent = 'No village on the chart matches that.'; box.appendChild(p); }
    }
    S.sel.forEach(function (code) { var m = V.meta.get(code); if (m) chip(m.name + '  \u00d7', 'bw-chip-on', function () { S.sel.delete(code); dash.draw('gsel'); dash.draw('gap'); }); });
    if (S.sel.size) chip('Clear all', '', function () { S.sel.clear(); dash.draw('gsel'); dash.draw('gap'); });
  });

  // ---------- district charts
  function district() { var r = rows('district'); if (!r) return null; return r.map(function (d) { return { year: +d.year, tanks: num(d.tanks_ha), rain: num(d.rain_mm), forest: num(d.lc_forest_ha), shrub: num(d.lc_shrubland_ha), crop: num(d.lc_cropland_ha) }; }).sort(function (a, b) { return a.year - b.year; }); }
  dash.draw('dwater', function (el) {
    var D = district(); if (!D) { msg(el, ['district']); return; }
    el.replaceChildren();
    var w = Math.max(280, el.clientWidth || 480), h = 300, m = { t: 14, r: 44, b: 26, l: 46 };
    var d1 = D.filter(function (d) { return d.year >= 1981 && d.year <= 2021; });
    var x = d3.scaleBand().domain(d1.map(function (d) { return d.year; })).range([m.l, w - m.r]).padding(0.25);
    var y = d3.scaleLinear().domain([0, d3.max(d1, function (d) { return d.tanks || 0; }) * 1.1]).nice().range([h - m.b, m.t]);
    var yr = d3.scaleLinear().domain([0, d3.max(d1, function (d) { return d.rain || 0; }) * 1.1]).nice().range([h - m.b, m.t]);
    var svg = d3.select(el).append('svg').attr('viewBox', '0 0 ' + w + ' ' + h).attr('role', 'img').attr('aria-label', 'Tank water spread and rainfall in Banswara by year');
    svg.append('g').attr('class', 'bw-grid').selectAll('line').data(y.ticks(5)).join('line').attr('x1', m.l).attr('x2', w - m.r).attr('y1', y).attr('y2', y);
    svg.append('g').selectAll('rect').data(d1.filter(function (d) { return isFinite(d.rain); })).join('rect').attr('x', function (d) { return x(d.year); }).attr('width', x.bandwidth()).attr('y', function (d) { return yr(d.rain); }).attr('height', function (d) { return yr(0) - yr(d.rain); }).style('fill', 'var(--cds-chart-muted)').style('fill-opacity', 0.45);
    var cx = function (d) { return x(d.year) + x.bandwidth() / 2; };
    svg.append('path').datum(d1).attr('d', d3.line().defined(function (d) { return isFinite(d.tanks); }).x(cx).y(function (d) { return y(d.tanks); })).style('fill', 'none').style('stroke', dash.colors[0]).style('stroke-width', 2);
    var ticks = x.domain().filter(function (v) { return v % (w < 420 ? 10 : 5) === 0; });
    svg.append('g').attr('class', 'bw-axis').attr('transform', 'translate(0,' + (h - m.b) + ')').call(d3.axisBottom(x).tickValues(ticks));
    svg.append('g').attr('class', 'bw-axis').attr('transform', 'translate(' + m.l + ',0)').call(d3.axisLeft(y).ticks(5).tickFormat(function (v) { return f0(v); })).call(function (g) { g.select('.domain').remove(); });
    svg.append('g').attr('class', 'bw-axis').attr('transform', 'translate(' + (w - m.r) + ',0)').call(d3.axisRight(yr).ticks(5).tickFormat(function (v) { return f0(v); })).call(function (g) { g.select('.domain').remove(); });
    svg.append('text').attr('x', m.l).attr('y', 10).text('hectares');
    svg.append('text').attr('x', w - 2).attr('y', 10).attr('text-anchor', 'end').text('mm');
    var T = tip(el);
    svg.append('g').selectAll('rect').data(d1).join('rect').attr('x', function (d) { return x(d.year) - x.step() * 0.12; }).attr('width', x.step()).attr('y', m.t).attr('height', h - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', function (e, d) { var p = d3.pointer(e, el); T.show([String(d.year), 'Tank water spread: ' + (isFinite(d.tanks) ? f0(d.tanks) + ' ha' : 'no reading'), 'Rainfall: ' + (isFinite(d.rain) ? f0(d.rain) + ' mm' : 'no reading')], p[0], p[1]); })
      .on('pointerleave', T.hide);
  });
  dash.draw('dland', function (el) {
    var D = district(); if (!D) { msg(el, ['district']); return; }
    el.replaceChildren();
    var d1 = D.filter(function (d) { return isFinite(d.forest); });
    var w = Math.max(280, el.clientWidth || 480), h = 300, m = { t: 14, r: 64, b: 26, l: 52 };
    var keys = [['crop', 'Cropland'], ['forest', 'Forest'], ['shrub', 'Shrub']];
    var x = d3.scaleLinear().domain([1985, 2022]).range([m.l, w - m.r]);
    var y = d3.scaleLinear().domain([0, d3.max(d1, function (d) { return d.crop; }) * 1.08]).nice().range([h - m.b, m.t]);
    var svg = d3.select(el).append('svg').attr('viewBox', '0 0 ' + w + ' ' + h).attr('role', 'img').attr('aria-label', 'Cropland, forest and shrub land in Banswara by year, in hectares');
    svg.append('g').attr('class', 'bw-grid').selectAll('line').data(y.ticks(5)).join('line').attr('x1', m.l).attr('x2', w - m.r).attr('y1', y).attr('y2', y);
    svg.append('g').attr('class', 'bw-axis').attr('transform', 'translate(0,' + (h - m.b) + ')').call(d3.axisBottom(x).ticks(w < 420 ? 4 : 8).tickFormat(d3.format('d')));
    svg.append('g').attr('class', 'bw-axis').attr('transform', 'translate(' + m.l + ',0)').call(d3.axisLeft(y).ticks(5).tickFormat(d3.format('~s'))).call(function (g) { g.select('.domain').remove(); });
    svg.append('text').attr('x', m.l).attr('y', 10).text('hectares');
    keys.forEach(function (k, i) {
      svg.append('path').datum(d1).attr('d', d3.line().x(function (d) { return x(d.year); }).y(function (d) { return y(d[k[0]]); })).style('fill', 'none').style('stroke', dash.colors[i % dash.colors.length]).style('stroke-width', 2);
      var last = d1[d1.length - 1]; svg.append('text').attr('x', x(last.year) + 5).attr('y', y(last[k[0]]) + 4).text(k[1]);
    });
    var T = tip(el);
    svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', w - m.l - m.r).attr('height', h - m.t - m.b).style('fill', 'transparent')
      .on('pointermove', function (e) { var p = d3.pointer(e, el), yr = x.invert(d3.pointer(e, svg.node())[0]); var d = d1.reduce(function (a, c) { return Math.abs(c.year - yr) < Math.abs(a.year - yr) ? c : a; }); T.show([String(d.year)].concat(keys.map(function (k) { return k[1] + ': ' + f0(d[k[0]]) + ' ha'; })), p[0], p[1]); })
      .on('pointerleave', T.hide);
  });

  function table(name, id, key, cols) {
    dash.draw(name, function (tb) {
      var r = rows(id); if (!r) { tb.replaceChildren(); return; }
      tb.replaceChildren.apply(tb, r.map(function (d) {
        var tr = document.createElement('tr'); tr.setAttribute('data-key', key.map(function (k) { return encodeURIComponent(d[k] == null ? '' : d[k]); }).join(','));
        cols.forEach(function (c) { var td = document.createElement('td'); var v = d[c[0]]; if (c[1]) { td.className = 'bw-num'; td.textContent = (v == null || v === '') ? '' : (c[1] === 'n' ? f0(num(v)) : String(num(v))); } else td.textContent = v == null ? '' : v; tr.appendChild(td); });
        return tr;
      }));
    });
  }
  table('rtable', 'records', ['period'], [['period'], ['forest_pct', 'p'], ['pasture_pct', 'p'], ['culturable_waste_pct', 'p'], ['barren_pct', 'p'], ['fallow_pct', 'p'], ['net_sown_pct', 'p'], ['source']]);
  table('ftable', 'forest', ['measure', 'year'], [['measure'], ['year', 'p'], ['hectares', 'n'], ['basis']]);

  // ---------- controls (listen only)
  function on(sel, ev, fn) { document.querySelectorAll(sel).forEach(function (n) { n.addEventListener(ev, fn); }); }
  on('#bw-q', 'input', function (e) { S.q = e.target.value.trim(); dash.draw('btable'); dash.draw('bmap'); });
  on('#bw-status', 'change', function (e) { S.status = e.target.value; dash.draw('btable'); dash.draw('bmap'); });
  on('#bw-vq', 'input', function (e) { S.vq = e.target.value.trim(); dash.draw('gsel'); });
  on('#bw-only', 'change', function (e) { S.only = e.target.checked; dash.draw('gap'); });
  on('#bw-x', 'change', function (e) { S.x = e.target.value; dash.draw('gap'); });
  on('#bw-y', 'change', function (e) { S.y = e.target.value; dash.draw('gap'); });
  function setYear(i) { S.yi = i; document.querySelectorAll('#bw-year').forEach(function (n) { n.value = i; }); dash.draw('gyear'); dash.draw('gap'); }
  on('#bw-year', 'input', function (e) { stop(); setYear(+e.target.value); });
  function stop() { if (S.timer) { clearInterval(S.timer); S.timer = null; } document.querySelectorAll('#bw-play').forEach(function (n) { n.setAttribute('aria-pressed', 'false'); }); }
  on('#bw-play', 'click', function () {
    if (S.timer) { stop(); return; }
    var V = vdata(); if (!V) return;
    var n = V.years.length; if (S.yi >= n - 1) setYear(0);
    document.querySelectorAll('#bw-play').forEach(function (b) { b.setAttribute('aria-pressed', 'true'); });
    S.timer = setInterval(function () { if (S.yi >= n - 1) { stop(); return; } setYear(S.yi + 1); }, 550);
  });
})();
