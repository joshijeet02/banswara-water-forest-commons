import os, json, glob, shutil, geopandas as gpd, pandas as pd
S='/home/claude/bw/site/'; os.makedirs(S+'data/banswara',exist_ok=True)
for f in glob.glob(S+'data/*.csv'): shutil.move(f,S+'data/banswara/'+os.path.basename(f))
src={'banswara':'/home/claude/bw/data/banswara.geojson','dungarpur':'/home/claude/bw/d/dungarpur/boundary.geojson','pratapgarh':'/home/claude/bw/d/pratapgarh/boundary.geojson'}
meta={'banswara':dict(name='Banswara',note='In Banswara, 24 water bodies carry a checked name from the 1974 Gazetteer or the map. The rest are named by village. Early readings exist for 1972, 1975, 1976, 1980 and 1987.',records_note='Barren land and pasture shrank. Land under the plough and land classed as forest grew. The district lost Peepalkhoont tehsil in 2008, so compare shares and not hectares.'),
 'dungarpur':dict(name='Dungarpur',note='In Dungarpur every water body is named by the village it sits in. Local names are not yet added.',records_note='Only the 2011 record is loaded for this district so far.'),
 'pratapgarh':dict(name='Pratapgarh',note='In Pratapgarh every water body is named by the village it sits in. Local names are not yet added. The district was formed in 2008.',records_note='Only the 2011 record is loaded for this district so far.')}
out=[]
for slug in src:
    f=S+'data/'+slug+'/water_bodies.csv'
    if os.path.exists(f):
        w=pd.read_csv(f,dtype={'village_code':str}); m=(w.status=='present since 1970s')&(w.wet_1994_96>=5)&(w.wet_1975_76<0.3*w.wet_1994_96); w.loc[m,'status']='built 1977-1994'; w.to_csv(f,index=False); print(slug,'status fixed',int(m.sum()))
for slug,p in src.items():
    d=S+'data/'+slug+'/'
    if not (os.path.exists(p) and os.path.exists(d+'water_bodies.csv')): continue
    g=gpd.read_file(p).geometry.iloc[0].simplify(0.002); polys=list(g.geoms) if g.geom_type=='MultiPolygon' else [g]; rows=[]
    for i,pl in enumerate(polys):
        for x,y in pl.exterior.coords: rows.append((i,round(x,4),round(y,4)))
    pd.DataFrame(rows,columns=['part','lon','lat']).to_csv(d+'boundary.csv',index=False); out.append(dict(slug=slug,**meta[slug]))
json.dump(out,open(S+'data/districts.json','w'),indent=1); print([o['slug'] for o in out])
