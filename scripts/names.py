import geopandas as gpd, pandas as pd, numpy as np, re, difflib
D='/home/claude/bw/data/'
g=gpd.read_file(D+'bodies.gpkg'); v=gpd.read_file(D+'villages_bw.gpkg')
gu=g.to_crs(32643); vu=v.to_crs(32643)
ov=gpd.overlay(gu[['id','geometry']],vu[['NAME','SUB_DIST_CODE','CEN_2001','geometry']],how='intersection'); ov['a']=ov.area
best=ov.sort_values('a',ascending=False).drop_duplicates('id').set_index('id')
g['village']=g.id.map(best.NAME).str.title(); g['tehsil']=g.id.map(best.SUB_DIST_CODE); g['vcode']=g.id.map(best.CEN_2001).str[-6:]
g['village']=g.village.fillna(g.near)
gaz="""Palwaria|Banswara|Old;Patela|Banswara|Old;Kushalpura|Banswara|1952;Kuwala|Banswara|Old;Gordi|Banswara|1954;Lodha|Banswara|1953;Kumpra|Banswara|1953;Banala|Banswara|1953;Masotiya|Banswara|Old;Surwaniya|Banswara|1963-64;Haro|Ghatol|1957;Makanpura|Ghatol|1951-56;Mimkhor|Ghatol|1966-67;Ghatol|Ghatol|Old;Bhatiya|Ghatol|under construction in 1974;Mordi Nichli|Ghatol|1954;Sompur|Ghatol|Old;Devji-ka-oda|Ghatol|Old;Sarola|Ghatol|Old;Delwara|Ghatol|Old;Paroli|Ghatol|1955;Senawasa|Ghatol|1953;Bhoongra|Ghatol|1966-67;Chandoo-ji-ka-Gara|Ghatol|Old;Bhandar|Garhi|1966-67;Sukhisalia|Garhi|1953;Khemore (Jaulana)|Garhi|1955-56;Vajwana|Garhi|Old;Arai|Garhi|1966-67;Bhagora|Garhi|1966-67;Sundni|Garhi|Old;Metwala|Garhi|Old;Asan|Garhi|Old;Bheemsaur|Garhi|Old;Ramore (Vasi)|Garhi|1957;Bai-ka-Gara|Garhi|;Tejela (Lauhariya)|Garhi|1958;Lasata|Garhi|Old;Patela (Jaulana)|Garhi|1955;Malwasa|Garhi|1951-56;Chokhla|Bagidora|1953;Bagidora|Bagidora|1955-56;Nogaonwan|Bagidora|Old;Akhepur|Kushalgarh|1955;Magarda|Kushalgarh|Old"""
gz=[x.split('|') for x in gaz.split(';')]
caps={'Palwaria': 1261, 'Patela': 2168, 'Kushalpura': 230, 'Kuwala': 742, 'Gordi': 538, 'Lodha': 253, 'Kumpra': 413, 'Banala': 339, 'Masotiya': 292, 'Surwaniya': 11201, 'Haro': 10323, 'Makanpura': 4651, 'Mimkhor': 3149, 'Ghatol': 664, 'Bhatiya': 1364, 'Mordi Nichli': 941, 'Sompur': 126, 'Devji-ka-oda': 196, 'Sarola': 215, 'Delwara': 1741, 'Paroli': 691, 'Senawasa': 329, 'Bhoongra': 203, 'Chandoo-ji-ka-Gara': 506, 'Bhandar': 357, 'Sukhisalia': 208, 'Khemore (Jaulana)': 448, 'Vajwana': 544, 'Arai': 3416, 'Bhagora': 3233, 'Sundni': 468, 'Metwala': 1186, 'Asan': 3111, 'Bheemsaur': 623, 'Ramore (Vasi)': 1188, 'Bai-ka-Gara': 241, 'Tejela (Lauhariya)': 560, 'Lasata': 1130, 'Patela (Jaulana)': 962, 'Malwasa': 849, 'Chokhla': 566, 'Bagidora': 669, 'Nogaonwan': 627, 'Akhepur': 532, 'Magarda': 532}
norm=lambda s: re.sub(r'[^A-Z]','',str(s).upper()).replace('W','V').replace('OO','U').replace('EE','I')
# candidate villages for each body: polygons within 1.2 km
sj=gpd.sjoin(gpd.GeoDataFrame(g[['id','footprint_ha','type']],geometry=gu.buffer(1200),crs=32643),vu[['NAME','SUB_DIST_CODE','geometry']],predicate='intersects')
g['gaz_name']=None; g['gaz_year']=None
used=set()
for nm,th,yr in gz:
    key=norm(re.sub(r'\(.*\)','',nm)); alt=norm(re.search(r'\((.*)\)',nm).group(1)) if '(' in nm else None
    c=sj[(sj['type']!='river stretch')].copy()
    c['r']=c.NAME.map(lambda x:max(difflib.SequenceMatcher(None,key,norm(x)).ratio(), difflib.SequenceMatcher(None,alt,norm(x)).ratio() if alt else 0))
    c['depth']=caps[nm]/(10*c.footprint_ha)
    c=c[(c.r>=0.9)&~c.id.isin(used)&(c.SUB_DIST_CODE==th)&c.depth.between(0.5,8)]
    if len(c):
        b=c.sort_values(['r','footprint_ha'],ascending=False).iloc[0]
        if b.footprint_ha>=2:
            g.loc[g.id==b.id,['gaz_name','gaz_year']]=[re.sub(r' \(.*\)','',nm)+' tank',yr]; used.add(b.id); print(f'{nm:22s} -> {b.id} {b.NAME} ({b.SUB_DIST_CODE}) r={b.r:.2f} {b.footprint_ha:.0f} ha')
        else: print(nm,'tiny match skipped')
    else: print(nm,'-- no match')
fix={'BW0001':'Mahi Bajaj Sagar reservoir','BW0002':'Kadana reservoir backwater','BW0016':'Kagdi Pick Up Weir'}
def label(r):
    if r.id in fix: return fix[r.id]
    if r.gaz_name: return r.gaz_name
    if isinstance(r.osm_name,str): return r.osm_name
    return ('River stretch near ' if r.type=='river stretch' else 'Water body at ')+str(r.village)
g['label']=g.apply(label,axis=1)
g['name_basis']=g.apply(lambda r:'known name' if r.id in fix or isinstance(r.osm_name,str) else ('1974 Gazetteer tank list' if r.gaz_name else 'village location only'),axis=1)
g.to_file(D+'bodies_named.gpkg',driver='GPKG')
print(g.name_basis.value_counts()); print(g[['id','label','village','tehsil','footprint_ha']].head(25).to_string())
