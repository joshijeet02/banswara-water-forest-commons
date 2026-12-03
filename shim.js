// Minimal stand-in for the dashboard runtime: loads the CSV files and runs the drawings.
(function () {
  var FILES = { district: 'district_year.csv', bodies: 'water_bodies.csv', body_year: 'water_body_year.csv', villages: 'villages.csv', village_year: 'village_year.csv', records: 'land_records.csv', forest: 'forest_measures.csv', panel: 'tank_panel_summary.csv' };
  var store = {}, calcs = {}, draws = {}, ready = false;
  Object.keys(FILES).forEach(function (id) { store[id] = { status: 'loading', data: [] }; });
  function runAll() { Object.keys(draws).forEach(run); }
  function run(name) {
    var fn = draws[name]; if (!fn) return;
    document.querySelectorAll('[data-draw="' + name + '"]').forEach(function (el) { try { fn(el); } catch (e) { console.error(name, e); } });
  }
  window.dash = {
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
    return fetch('data/' + FILES[id]).then(function (r) { if (!r.ok) throw new Error(r.status); return r.text(); }).then(function (t) {
      var rows = d3.csvParse(t); rows.forEach(function (r) { for (var k in r) if (r[k] === '') r[k] = null; });
      store[id] = { status: 'ok', data: rows };
    }).catch(function () { store[id] = { status: 'error', data: [] }; });
  }
  window.addEventListener('DOMContentLoaded', function () {
    ready = true; runAll();
    Promise.all(Object.keys(FILES).map(function (id) { return load(id).then(runAll); }));
    var t; window.addEventListener('resize', function () { clearTimeout(t); t = setTimeout(runAll, 200); });
  });
})();
