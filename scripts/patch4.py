# Rivers: tag each river stretch with its river (OpenStreetMap lines), rename labels, add river search and river page.
import json, pandas as pd, numpy as np, re
S='site/'
el=json.load(open('audit/q3.json'))['elements']
P=[];N=[]
for e in el:
    nm=e['tags'].get('name:en') or e['tags'].get('name')
    g=e['geometry']
    for a,b in zip(g[:-1],g[1:]):
        n=max(1,int(np.hypot((a['lat']-b['lat'])*111,(a['lon']-b['lon'])*102)/0.1))
        for t in np.linspace(0,1,n+1): P.append((a['lat']+(b['lat']-a['lat'])*t,a['lon']+(b['lon']-a['lon'])*t)); N.append(nm)
P=np.array(P)
def clean(n):
    n=re.sub(r'\s+(River|Nadi|NAdi)$','',n.strip()); return n
DAMS={'BW0001':'Mahi','BW0002':'Mahi','PR0001':'Mahi','DU0002':'Som','PR0002':'Jakham'}
for s in ['banswara','dungarpur','pratapgarh']:
    p=f'{S}data/{s}/water_bodies.csv'; w=pd.read_csv(p); w['river']=''
    for i,x in w.iterrows():
        if x.id in DAMS: w.at[i,'river']=DAMS[x.id]; continue
        if x.status!='river': continue
        d=np.hypot((P[:,0]-x.lat)*111,(P[:,1]-x.lon)*102); j=d.argmin()
        if N[j] and d[j]<0.5:
            r=clean(N[j]); w.at[i,'river']=r
            if str(x.label).startswith('River stretch near '):
                w.at[i,'label']=r+' river near '+x.label[len('River stretch near '):]; w.at[i,'name_basis']='river name from OpenStreetMap, nearest village'
    for i,x in w[w.label.str.contains('Kadana',case=False)&(w.river=='')].iterrows(): w.at[i,'river']='Mahi'
    w.to_csv(p,index=False); print(s,w[w.river!=''].river.value_counts().to_dict(),'untagged river rows',((w.status=='river')&(w.river=='')).sum())

a=open(S+'search.js').read()
def rep(old,new):
    global a
    assert a.count(old)==1,(old[:60],a.count(old)); a=a.replace(old,new)
rep("S.find = ''; S.village = null;","S.find = ''; S.village = null; S.river = null;")
rep("status: d.status || '', a75:","status: d.status || '', river: d.river || '', a75:")
rep("var ok = function (s) { s = s.toLowerCase(); return toks.every(function (t) { return s.indexOf(t) >= 0; }); };",
    "var joined = toks.join('');\n    var ok = function (s) { s = s.toLowerCase(); return toks.every(function (t) { return s.indexOf(t) >= 0; }) || (joined.length >= 4 && s.replace(/[\\s-]+/g, '').indexOf(joined) >= 0); };")
rep("return { v: V.slice(0, 12), b: B.slice(0, 10), more:",
    "var rv = {}; (bodies() || []).forEach(function (b) { if (b.river) rv[b.river] = (rv[b.river] || 0) + 1; });\n    var R = Object.keys(rv).filter(function (r) { return ok(r + ' river nadi'); }).map(function (r) { return { name: r, n: rv[r] }; }).sort(function (a, b) { return b.n - a.n; });\n    return { r: R, v: V.slice(0, 12), b: B.slice(0, 10), more:")
rep("if (!h.v.length && !h.b.length) {","if (!h.v.length && !h.b.length && !h.r.length) {")
rep("    h.v.forEach(function (v) {\n      var b = el('button', 'bw-chip' + (v.code === S.village",
    "    h.r.forEach(function (r) {\n      var b = el('button', 'bw-chip' + (r.name === S.river ? ' bw-chip-on' : ''), r.name + ' · river · ' + r.n + (r.n === 1 ? ' stretch' : ' stretches and dams')); b.type = 'button';\n      b.addEventListener('click', function () { S.river = r.name; S.village = null; dash.draw('sres'); dash.draw('vprof'); try { history.replaceState(null, '', location.pathname + location.search + '#r=' + encodeURIComponent(r.name)); } catch (e) {} }); box.appendChild(b);\n    });\n    h.v.forEach(function (v) {\n      var b = el('button', 'bw-chip' + (v.code === S.village")
rep("b.addEventListener('click', function () { S.village = v.code; dash.draw('sres');","b.addEventListener('click', function () { S.village = v.code; S.river = null; dash.draw('sres');")
rep("b.addEventListener('click', function () { if (w.code) S.village = w.code; dash.draw('sres');","b.addEventListener('click', function () { if (w.code) { S.village = w.code; S.river = null; } dash.draw('sres');")
river='''
  function riverPage(box, B) {
    var mine = B.filter(function (w) { return w.river === S.river; }).sort(function (a, b) { return b.foot - a.foot; });
    if (!mine.length) { box.appendChild(el('p', 'bw-sub', 'No stretch of this river is mapped in this district.')); return; }
    var open = mine.filter(function (w) { return w.status === 'river' && w.foot < 2000; }), dams = mine.filter(function (w) { return open.indexOf(w) < 0; });
    var sum = function (k) { var s = 0, n = 0; open.forEach(function (w) { if (isFinite(w[k])) { s += w[k]; n++; } }); return n ? s : NaN; };
    var card = el('div', 'bw-card bw-prof');
    card.appendChild(el('h3', 'bw-name', S.river + ' river'));
    card.appendChild(el('p', 'bw-meta', ['River', open.length + (open.length === 1 ? ' open stretch' : ' open stretches') + ' in this district', dams.length ? dams.length + (dams.length === 1 ? ' reservoir' : ' reservoirs') : ''].filter(Boolean).join(' · ')));
    var grid = el('div', 'bw-facts');
    [['Open water in wet years 1975-76', show(sum('a75'), ' ha')], ['Wet years 1994 and 1996', show(sum('a94'), ' ha')], ['Wet years 2013 and 2019', show(sum('a13'), ' ha')]].forEach(function (f) { var c = el('div', 'bw-fact'); c.appendChild(el('div', 'bw-card-l', f[0])); c.appendChild(el('div', 'bw-fact-v', f[1])); grid.appendChild(c); });
    card.appendChild(grid);
    card.appendChild(el('p', 'bw-sub', 'A satellite sees only the wide pools of a river, so these figures are the standing water it could see, added up over the stretches below. Reservoirs are listed but left out of the sum. River names come from OpenStreetMap.'));
    box.appendChild(card);
    var by = rows('body_year');
    if (by && open.length) {
      var ids = {}; open.forEach(function (w) { ids[w.id] = 1; });
      var acc = {}; by.forEach(function (d) { if (!ids[d.id]) return; var y = +d.year, v = num(d.max_water_ha); if (y < 1990 || !isFinite(v)) return; acc[y] = (acc[y] || 0) + v; });
      var ys = Object.keys(acc).map(function (y) { return { year: +y, water: acc[y] }; }).sort(function (a, b) { return a.year - b.year; });
      box.appendChild(el('h3', 'bw-h3', 'Open water seen along the ' + S.river + ', hectares')); var h = el('div', 'bw-chart bw-chart-s'); box.appendChild(h);
      if (ys.length) lineChart(h, ys, [['water', 'Water']], 'Water spread along the ' + S.river + ' river by year', 'ha');
    }
    box.appendChild(el('h3', 'bw-h3', 'Stretches and reservoirs on the ' + S.river));
    var wrap = el('div', 'bw-wide'), t = el('table', 'bw-table'), th = el('tr');
    ['Where', 'Tehsil', '1975-76', '1994/96', '2013/19'].forEach(function (s, i) { th.appendChild(el('th', i > 1 ? 'bw-num' : '', s)); });
    var head = el('thead'); head.appendChild(th); t.appendChild(head); var tb = el('tbody');
    dams.concat(open).forEach(function (w) {
      var tr = el('tr', 'bw-pick'); tr.tabIndex = 0;
      [[w.label, ''], [w.tehsil, ''], [isFinite(w.a75) ? show(w.a75) : '\\u2013', 'bw-num'], [isFinite(w.a94) ? show(w.a94) : '\\u2013', 'bw-num'], [isFinite(w.a13) ? show(w.a13) : '\\u2013', 'bw-num']].forEach(function (c) { tr.appendChild(el('td', c[1], c[0])); });
      tr.addEventListener('click', function () { openBody(w.id); }); tr.addEventListener('keydown', function (e) { if (e.key === 'Enter') openBody(w.id); });
      tb.appendChild(tr);
    });
    t.appendChild(tb); wrap.appendChild(t); box.appendChild(wrap);
    box.appendChild(el('p', 'bw-sub', 'Hectares in wet years. Click a row to see that stretch year by year.'));
  }
'''
rep("  dash.draw('vprof', function (box) {", river+"\n  dash.draw('vprof', function (box) {")
rep("    if (!S.village) return;\n    if (!V || !B) { box.appendChild(el('p', 'bw-sub', '—')); return; }",
    "    if (S.river) { if (!B) { box.appendChild(el('p', 'bw-sub', '—')); return; } riverPage(box, B); return; }\n    if (!S.village) return;\n    if (!V || !B) { box.appendChild(el('p', 'bw-sub', '—')); return; }")
rep("window.bwOpenVillage = function (code) { S.village = code; dash.draw('vprof'); };","window.bwOpenVillage = function (code) { S.village = code; S.river = null; dash.draw('vprof'); };\n  window.bwOpenRiver = function (name) { S.river = name; S.village = null; dash.draw('vprof'); };")
open(S+'search.js','w').write(a)

h=open(S+'index.html').read()
def hrep(old,new):
    global h
    assert h.count(old)==1,(old[:60],h.count(old)); h=h.replace(old,new)
hrep('data-draw="vprof" data-source="villages village_year bodies"','data-draw="vprof" data-source="villages village_year bodies body_year"')
hrep('placeholder="Village or talab name"','placeholder="Village, talab or river name"')
hrep('>Find a village or a water body<','>Find a village, a talab or a river<')
h=h.replace('?v=6','?v=7'); open(S+'index.html','w').write(h)
sh=open(S+'shim.js').read().replace('v=6','v=7'); open(S+'shim.js','w').write(sh)

# Follow-ups: fallback line where the yearly reading is missing; river chip wording; empty river sums.
a=open(S+'app.js').read()
def rep2(old,new):
    global a
    assert a.count(old)==1,(old[:60],a.count(old)); a=a.replace(old,new)
rep2("v: num(d.max_water_ha), su: num(d.summer_ha),","v: num(d.max_water_ha), on: num(d.oct_nov_ha), su: num(d.summer_ha),")
rep2("    var top = d3.max(s, function (d) { return Math.max(isFinite(d.v) ? d.v : 0, isFinite(d.hi) ? d.hi : 0); }) || 1;",
     "    var seen = tm.filter(function (d) { return isFinite(d.v); }).length, thin = tm.length > 0 && seen < tm.length / 2 && tm.some(function (d) { return isFinite(d.on); });\n    var top = d3.max(s, function (d) { return Math.max(isFinite(d.v) ? d.v : 0, isFinite(d.hi) ? d.hi : 0, thin && isFinite(d.on) ? d.on : 0); }) || 1;")
rep2("    svg.append('path').datum(tm).attr('d', line).style('fill', 'none').style('stroke', dash.colors[0]).style('stroke-width', 2);",
     "    if (thin) svg.append('path').datum(tm).attr('d', d3.line().defined(function (d) { return isFinite(d.on); }).x(function (d) { return x(d.year); }).y(function (d) { return y(d.on); })).style('fill', 'none').style('stroke', dash.colors[0]).style('stroke-width', 1.2).style('opacity', 0.65);\n    svg.append('path').datum(tm).attr('d', line).style('fill', 'none').style('stroke', dash.colors[0]).style('stroke-width', 2);")
rep2("    var pts = s.filter(function (d) { return isFinite(d.v); });\n    svg.append('rect')",
     "    var pts = s.filter(function (d) { return isFinite(d.v) || (thin && isFinite(d.on)); });\n    if (thin) { var nt = document.createElement('p'); nt.className = 'bw-sub'; nt.textContent = 'In most years the satellite could not see the whole of this water body, often because plants cover the water. The thin line is its October and November reading, which is a low estimate.'; el.appendChild(nt); }\n    svg.append('rect')")
rep2("        dot.style('display', null).attr('cx', x(d.year)).attr('cy', y(d.v));\n        var lines = [String(d.year), 'Largest spread: ' + ha(d.v) + ' ha'];",
     "        var yv = isFinite(d.v) ? d.v : d.on; dot.style('display', null).attr('cx', x(d.year)).attr('cy', y(yv));\n        var lines = [String(d.year), isFinite(d.v) ? 'Largest spread: ' + ha(d.v) + ' ha' : 'October-November: ' + ha(d.on) + ' ha'];")
open(S+'app.js','w').write(a)
a=open(S+'search.js').read()
rep2("r.name + ' · river · ' + r.n + (r.n === 1 ? ' stretch' : ' stretches and dams')","r.name + ' · river · ' + r.n + (r.n === 1 ? ' place' : ' places')")
rep2("    card.appendChild(grid);\n    card.appendChild(el('p', 'bw-sub', 'A satellite sees only","    if (open.length) card.appendChild(grid);\n    card.appendChild(el('p', 'bw-sub', !open.length ? 'In this district the river shows up only as the reservoir below. River names come from OpenStreetMap.' : 'A satellite sees only")
open(S+'search.js','w').write(a)
