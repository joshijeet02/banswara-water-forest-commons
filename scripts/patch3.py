# Audit fixes, 3 Dec 2026: labels, tehsil gaps, rounding, small display fixes.
import pandas as pd, numpy as np, json, re
S='site/'
for s in ['banswara','dungarpur','pratapgarh']:
    p=f'{S}data/{s}/water_bodies.csv'; w=pd.read_csv(p); v=pd.read_csv(f'{S}data/{s}/villages.csv').dropna(subset=['lat','lon'])
    n1=n2=0
    for i,r in w.iterrows():
        need_label='unmapped' in str(r.label); need_teh=pd.isna(r.tehsil)
        if not(need_label or need_teh): continue
        d=np.hypot((v.lat-r.lat)*111,(v.lon-r.lon)*102); j=d.idxmin()
        if need_teh: w.at[i,'tehsil']=v.at[j,'tehsil']; n2+=1
        if need_label:
            kind='River stretch' if str(r.label).startswith('River') else 'Water body'
            w.at[i,'label']=f"{kind} near {v.at[j,'village']}"; w.at[i,'name_basis']='nearest mapped village'; n1+=1
    if s=='dungarpur':
        w.loc[w.id=='DU0012','label']='Gaib Sagar Lake'
        w.loc[w.id=='DU0002',['label','name_basis']]=['Som Kamla Amba reservoir','known name']
    if s=='pratapgarh':
        w.loc[w.id=='PR0001',['label','tehsil']]=['Mahi Bajaj Sagar reservoir, Pratapgarh side only','Peepalkhoont']
    w.to_csv(p,index=False); print(s,'relabelled',n1,'tehsil filled',n2,'left unmapped',w.label.str.contains('unmapped').sum(),'tehsil NaN',w.tehsil.isna().sum())
    p=f'{S}data/{s}/land_records.csv'; r=pd.read_csv(p)
    for c in [c for c in r.columns if c.endswith('_pct')]: r[c]=r[c].round(1)
    r.to_csv(p,index=False)
d=json.load(open(S+'data/districts.json'))
eg={'banswara':'Talwara Banswara','dungarpur':'Punjpur Aspur','pratapgarh':'Dhamotar Pratapgarh'}
hn={'banswara':'','dungarpur':'','pratapgarh':'Most of that rise is one dam. Jakham Dam filled in the late 1980s and holds about 1,423 of those hectares.'}
for x in d: x['example']=eg[x['slug']]; x['headline_note']=hn[x['slug']]
json.dump(d,open(S+'data/districts.json','w'),indent=1,ensure_ascii=False)

a=open(S+'app.js').read()
def rep(old,new,cnt=1):
    global a
    assert a.count(old)==cnt,(old[:50],a.count(old)); a=a.replace(old,new)
rep("b.a75 >= 3 && b.foot >= 5","b.a75 >= 5 && b.foot >= 5")
rep("[isFinite(b.a75) ? ha(b.a75) : '', 'bw-num'], [isFinite(b.a94) ? ha(b.a94) : '', 'bw-num'], [isFinite(b.a13) ? ha(b.a13) : '', 'bw-num']","[isFinite(b.a75) ? ha(b.a75) : '\\u2013', 'bw-num'], [isFinite(b.a94) ? ha(b.a94) : '\\u2013', 'bw-num'], [isFinite(b.a13) ? ha(b.a13) : '\\u2013', 'bw-num']")
rep("'Bubble chart of Banswara villages by year'","'Bubble chart of villages by year'")
# legend: move out of the plot into an HTML row above it
i=a.index("      var lg = svg.append('g').attr('transform'"); j=a.index("      svg.append('g').attr('class', 'bw-dots')")
a=a[:i]+a[j:]
rep("      el.replaceChildren();\n      var svg = d3.select(el).append('svg').attr('viewBox', '0 0 ' + w + ' ' + h).attr('role', 'img').attr('aria-label', 'Bubble chart of villages by year');",
"""      el.replaceChildren();
      var lg = document.createElement('div'); lg.className = 'bw-legend bw-gleg';
      V.tehsils.forEach(function (t) { var on = !S.teh.size || S.teh.has(t); var b = document.createElement('button'); b.type = 'button'; b.className = 'bw-leg bw-legbtn'; b.style.opacity = on ? 1 : 0.4; b.setAttribute('aria-pressed', S.teh.has(t) ? 'true' : 'false'); var d = document.createElement('i'); d.style.background = color(t); b.appendChild(d); b.appendChild(document.createTextNode(t)); b.addEventListener('click', function () { if (S.teh.has(t)) S.teh.delete(t); else S.teh.add(t); dash.draw('gap'); }); lg.appendChild(b); });
      el.appendChild(lg);
      var svg = d3.select(el).append('svg').attr('viewBox', '0 0 ' + w + ' ' + h).attr('role', 'img').attr('aria-label', 'Bubble chart of villages by year');""")
open(S+'app.js','w').write(a)

h=open(S+'index.html').read()
def hrep(old,new):
    global h
    assert h.count(old)==1,(old[:50],h.count(old)); h=h.replace(old,new)
hrep("for example Talwara Banswara.","for example <span class=\"bw-eg\">Talwara Banswara</span>.")
hrep("Click one to see it year by year.</p>","Click one to see it year by year. The 1975-76 figure comes from a coarser 60 m sensor, so read a fall of less than a third with care.</p>")
hrep("</style>",".bw-legbtn{background:none;border:0;padding:2px 0;font:inherit;color:inherit;cursor:pointer}\n.bw-table td.bw-num{white-space:nowrap}\n</style>")
h=h.replace('?v=5','?v=6')
open(S+'index.html','w').write(h)
sh=open(S+'shim.js').read()
old="    document.querySelectorAll('.bw-rnote')"
assert sh.count(old)==1
sh=sh.replace(old,"    document.querySelectorAll('.bw-eg').forEach(function (n) { if (me.example) n.textContent = me.example; });\n    document.querySelectorAll('.bw-hnote').forEach(function (n) { n.textContent = me.headline_note ? ' ' + me.headline_note : ''; });\n"+old)
sh=sh.replace('v=5','v=6')
open(S+'shim.js','w').write(sh)

# Where one of the two wet years has no reading, use the other one.
for s in ['banswara','dungarpur','pratapgarh']:
    p=f'{S}data/{s}/water_bodies.csv'; w=pd.read_csv(p); wy=pd.read_csv(f'{S}data/{s}/water_body_year.csv')
    pv=wy.pivot_table(index='id',columns='year',values='max_water_ha',aggfunc='max')
    n=0
    for col,yrs in [('wet_1994_96',[1994,1996]),('wet_2013_19',[2013,2019])]:
        alt=pv.reindex(columns=yrs).max(axis=1,skipna=True)
        m=w[col].isna() & w.id.map(alt).notna()
        w.loc[m,col]=w.loc[m,'id'].map(alt).round(2); n+=int(m.sum())
    w.to_csv(p,index=False); print(s,'filled single-year wet values',n)
