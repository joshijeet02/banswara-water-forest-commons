// Minimal runtime: picks the district from ?d=, loads its CSV files and runs the drawings.
(function () {
  var FILES = { district: 'district_year.csv', bodies: 'water_bodies.csv', body_year: 'water_body_year.csv', villages: 'villages.csv', village_year: 'village_year.csv', records: 'land_records.csv', forest: 'forest_measures.csv', panel: 'tank_panel_summary.csv', boundary: 'boundary.csv' };
  var DIST = (new URLSearchParams(location.search).get('d') || 'banswara').replace(/[^a-z]/g, '');
  var store = {}, calcs = {}, draws = {}, ready = false;
  Object.keys(FILES).forEach(function (id) { store[id] = { status: 'loading', data: [] }; });
  function run(name) { var fn = draws[name]; if (!fn) return; document.querySelectorAll('[data-draw="' + name + '"]').forEach(function (el) { try { fn(el); } catch (e) { console.error(name, e); } }); }
  function runAll() { Object.keys(draws).forEach(run); }
  window.dash = {
    district: DIST,
    colors: ['#2a78d6', '#e07b39', '#3a9a5c', '#8e5cc2', '#c44569', '#6b7280'],
    data: function (id) {
      if (calcs[id]) {
        var c = calcs[id], ins = c.inputs.map(function (i) { return store[i]; });
        if (ins.some(function (s) { return !s || s.status !== 'ok'; })) return { status: 'loading', data: null };
        try { return { status: 'ok', data: c.fn.apply(null, ins.map(function (s) { return s.data; })) }; } catch (e) { return { status: 'error', data: null }; }
      }
      return store[id] || { status: 'missing', data: [] };
    },
    calc: function (id, o) { calcs[id] = o; },
    draw: function (name, fn) { if (fn) { draws[name] = fn; if (ready) run(name); } else run(name); },
    onData: function (fn) { fn(); }, params: function () { return {}; }, setParams: function () {}, resetParams: function () {}, setLink: function () {}, refresh: function () {}
  };
  function load(id) {
    return fetch('data/' + DIST + '/' + FILES[id] + '?v=8').then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); }).then(function (t) {
      var rows = d3.csvParse(t); rows.forEach(function (r) { for (var k in r) if (r[k] === '') r[k] = null; });
      store[id] = { status: 'ok', data: rows };
    }).catch(function () { store[id] = { status: id === 'boundary' ? 'ok' : 'error', data: [] }; });
  }
  function chrome(list) {
    var me = list.filter(function (d) { return d.slug === DIST; })[0] || list[0];
    document.querySelectorAll('.bw-dname').forEach(function (n) { n.textContent = me.name; });
    document.querySelectorAll('.bw-dnote').forEach(function (n) { n.textContent = me.note || ''; });
    document.querySelectorAll('.bw-eg').forEach(function (n) { if (me.example) n.textContent = me.example; });
    document.querySelectorAll('.bw-hnote').forEach(function (n) { n.textContent = me.headline_note ? ' ' + me.headline_note : ''; });
    document.querySelectorAll('.bw-rnote').forEach(function (n) { n.textContent = me.records_note || ''; });
    if (me.slug !== 'banswara') document.querySelectorAll('.bw-only-banswara').forEach(function (n) { n.hidden = true; });
    document.title = me.name + ': water bodies, forest and commons';
    document.querySelectorAll('#bw-nav').forEach(function (nav) {
      nav.replaceChildren.apply(nav, list.map(function (d) { var a = document.createElement('a'); a.href = '?d=' + d.slug; a.textContent = d.name; a.className = 'bw-tab' + (d.slug === me.slug ? ' bw-tab-on' : ''); return a; }));
    });
  }
  function applyHash() {
    var r = /^#r=(.+)$/.exec(location.hash || ''); if (r && window.bwOpenRiver) { window.bwOpenRiver(decodeURIComponent(r[1])); var tr = document.querySelector('#find-h'); if (tr) tr.scrollIntoView(); return; }
    var m = /^#([bv])=([A-Za-z0-9]+)$/.exec(location.hash || ''); if (!m) return;
    if (m[1] === 'b' && window.bwPick) window.bwPick(m[2]);
    if (m[1] === 'v' && window.bwOpenVillage) { window.bwOpenVillage(m[2]); var t = document.querySelector('#find-h'); if (t) t.scrollIntoView(); }
  }
  window.addEventListener('DOMContentLoaded', function () {
    ready = true; runAll();
    fetch('data/districts.json?v=8').then(function (r) { return r.json(); }).then(chrome).catch(function () {});
    Promise.all(Object.keys(FILES).map(function (id) { return load(id).then(runAll); })).then(applyHash);
    var t; window.addEventListener('resize', function () { clearTimeout(t); t = setTimeout(runAll, 200); });
  });
})();
