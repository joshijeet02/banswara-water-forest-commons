# Plain-language story for each water body, above its chart.
S='site/'
a=open(S+'app.js').read()
def rep(old,new):
    global a
    assert a.count(old)==1,(old[:60],a.count(old)); a=a.replace(old,new)
rep("lo: num(d.wet_1975_76_low), hi: num(d.wet_1975_76_high) };","lo: num(d.wet_1975_76_low), hi: num(d.wet_1975_76_high), ty: num(d.typical_2010s), su10: num(d.summer_2010s), river: d.river || '' };")
rep("['btable', 'bmap', 'bname', 'bmeta', 'bchart', 'bstats']","['btable', 'bmap', 'bname', 'bmeta', 'bstory', 'bchart', 'bstats']")
story = r'''
  function hidden(b) { var s = series(b.id); if (!s) return false; var tm = s.filter(function (d) { return !d.mss; }); return tm.length > 0 && tm.filter(function (d) { return isFinite(d.v); }).length < tm.length / 2 && tm.some(function (d) { return isFinite(d.on); }); }
  function story(b) {
    var own = !/^(Water body|River stretch)/.test(b.label), nm = own ? b.label : 'This water body', out = [];
    var A = isFinite(b.a75) ? ha(b.a75) + ' hectares' : '', N = isFinite(b.a13) ? ha(b.a13) + ' hectares' : '', p = (isFinite(b.a75) && isFinite(b.a13) && b.a75 >= 1) ? 100 * (b.a13 - b.a75) / b.a75 : NaN;
    var late = isFinite(b.a75) && isFinite(b.a13) && b.a75 < 0.3 * b.a13;
    if (hidden(b)) {
      if (isFinite(b.a75) && b.a75 >= 1) out.push(nm + ' showed ' + A + ' of open water in 1975-76.');
      out.push('Since 1990 the satellite finds little open water here in most years. The talab has not gone. This usually means weeds or lotus cover the surface, and a satellite cannot see water under plants.');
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
    else if (b.status.indexOf('small or unclear') === 0) out.push(nm + ' is small, and the old satellite could not measure it well before 1989.' + (N ? ' In a wet year it now spreads over ' + N + '.' : ''));
    else if (!isFinite(p)) out.push(N ? nm + ' spreads over ' + N + ' in a wet year. There is no good reading from the 1970s to compare it with.' : nm + ' has no clear reading for recent wet years.');
    else {
      var then = A + ' in the wet years of 1975-76', now = N + ' in 2013 and 2019';
      if (p <= -50) out.push(nm + ' has lost about ' + f0(-p) + '% of its water spread in fifty years. It covered ' + then + ' and ' + now + '.');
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
'''
rep("  text('bname', function () { var b = current(); return b ? b.label : null; });", story+"  text('bname', function () { var b = current(); return b ? b.label : null; });")
# cards: say 'not visible' for hidden water bodies
rep("['Wet years 1994 and 1996', ha(b.a94) + (isFinite(b.a94) ? ' ha' : ''), ''], ['Wet years 2013 and 2019', ha(b.a13) + (isFinite(b.a13) ? ' ha' : ''), chg(b) ?",
    "['Wet years 1994 and 1996', isFinite(b.a94) ? ha(b.a94) + ' ha' : (hid ? 'not visible' : ha(b.a94)), !isFinite(b.a94) && hid ? 'plants cover the water' : ''], ['Wet years 2013 and 2019', isFinite(b.a13) ? ha(b.a13) + ' ha' : (hid ? 'not visible' : ha(b.a13)), !isFinite(b.a13) && hid ? 'plants cover the water' : chg(b) ?")
rep("    var b = current(); if (!b) { el.replaceChildren(); return; }\n    var items = [['Wet years 1975-76'","    var b = current(); if (!b) { el.replaceChildren(); return; }\n    var hid = hidden(b);\n    var items = [['Wet years 1975-76'")
rep("nt.textContent = 'In most years the satellite could not see the whole of this water body, often because plants cover the water. The thin line is its October and November reading, which is a low estimate.';","nt.textContent = 'Thin line: the open water the satellite could still see in October and November.';")
open(S+'app.js','w').write(a)
h=open(S+'index.html').read()
def hrep(old,new):
    global h
    assert h.count(old)==1,(old[:60],h.count(old)); h=h.replace(old,new)
hrep('  <div class="bw-cards bw-then" data-draw="bstats" data-source="bodies"></div>','  <p class="bw-story" data-draw="bstory" data-source="bodies body_year"></p>\n  <div class="bw-cards bw-then" data-draw="bstats" data-source="bodies body_year"></div>')
hrep('Solid line: largest water spread seen in the year, from 30 m Landsat. Dashed line: April and May. Dots: 1972 to 1987, from the older 60 m sensor, with a bar for the likely range.','How to read the chart. Blue line: how far the water spread each year. Grey dashed line: what was left by April and May. Dots: older and rougher readings from 1972 to 1987, with a bar for the likely range.')
hrep("</style>",".bw-story{margin:10px 0 14px;padding:10px 14px;border-left:3px solid var(--cds-chart-1,#3b7dd8);background:rgba(0,0,0,.03);font-size:1.02rem;line-height:1.55;max-width:60ch}\n.bw-story:empty{display:none}\n</style>")
h=h.replace('?v=7','?v=8'); open(S+'index.html','w').write(h)
sh=open(S+'shim.js').read().replace('v=7','v=8'); open(S+'shim.js','w').write(sh)

# Second pass: do not blame plants without evidence; local notes; wording fixes.
import pandas as pd
p=S+'data/banswara/water_bodies.csv'; w=pd.read_csv(p)
if 'local_note' not in w.columns: w['local_note']=''
w.loc[w.id=='BW0185','local_note']='People in Banswara know Raj Talab as covered with weeds and lotus. That is why the satellite misses most of its water.'
w.to_csv(p,index=False)
for s in ['dungarpur','pratapgarh']:
    p=S+f'data/{s}/water_bodies.csv'; w=pd.read_csv(p)
    if 'local_note' not in w.columns: w['local_note']=''; w.to_csv(p,index=False)
a=open(S+'app.js').read()
def rep3(old,new):
    global a
    assert a.count(old)==1,(old[:60],a.count(old)); a=a.replace(old,new)
rep3("su10: num(d.summer_2010s), river: d.river || '' };","su10: num(d.summer_2010s), river: d.river || '', note: d.local_note || '' };")
rep3("""      out.push('Since 1990 the satellite finds little open water here in most years. The talab has not gone. This usually means weeds or lotus cover the surface, and a satellite cannot see water under plants.');
      return out.join(' ');""",
"""      var rec = d3.max(series(b.id) || [], function (d) { return d.year >= 2010 && isFinite(d.on) ? d.on : NaN; });
      out.push('For most later years the satellite has no full reading here, only a part reading in October and November.');
      if (b.note) out.push(b.note);
      else if (isFinite(b.a75) && b.a75 >= 3 && isFinite(rec) && rec < 0.6 * b.a75) out.push('Those part readings stay well below the 1970s figure. Either it holds less water now, or weeds and lotus cover part of it. A satellite cannot see water under plants.');
      else if (isFinite(rec)) out.push('The largest of those since 2010 is ' + ha(rec) + ' hectares.');
      return out.join(' ');""")
rep3("""    if (b.status === 'river') {
      out.push(""","""    if (b.status === 'river' && b.foot >= 2000) {
      out.push('This is the backwater of a reservoir on the ' + (b.river ? b.river + ' ' : '') + 'river.' + (A && N ? ' It spread over ' + A + ' in the wet years of 1975-76 and ' + N + ' in 2013 and 2019.' : ''));
      return out.join(' ');
    }
    if (b.status === 'river') {
      out.push(""")
rep3("out.push(nm + ' is small, and the old satellite could not measure it well before 1989.' +","out.push('The old satellite could not measure ' + (own ? b.label : 'this water body') + ' well before 1989, so its past is unclear.' +")
rep3("' and ' + now + '.');\n      else if (p <= -20)","' and ' + now + '. Either it holds less water now, or weeds and lotus cover part of it.' + (b.note ? ' ' + b.note : ''));\n      else if (p <= -20)")
rep3("(hid ? 'not visible' : ha(b.a94)), !isFinite(b.a94) && hid ? 'plants cover the water' : '']","(hid ? 'no full reading' : ha(b.a94)), '']")
rep3("(hid ? 'not visible' : ha(b.a13)), !isFinite(b.a13) && hid ? 'plants cover the water' : chg(b) ?","(hid ? 'no full reading' : ha(b.a13)), !isFinite(b.a13) && hid ? '' : chg(b) ?")
rep3("nt.textContent = 'Thin line: the open water the satellite could still see in October and November.';","nt.textContent = 'Thin line: the part reading from October and November, a low estimate.';")
open(S+'app.js','w').write(a)
