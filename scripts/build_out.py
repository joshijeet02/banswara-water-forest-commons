import pandas as pd, numpy as np, geopandas as gpd
D='/home/claude/bw/data/'; O='/home/claude/bw/out/'
g=gpd.read_file(D+'bodies_named.gpkg'); bs=pd.read_csv(D+'body_season.csv'); ms=pd.read_csv(D+'body_mss.csv')
rain=pd.read_csv(D+'rain_year.csv'); glc=pd.read_csv(D+'glc_year.csv')
pm=bs[bs.season=='post_monsoon'].copy(); su=bs[bs.season=='summer'].copy()
pm.loc[pm.observed_share<0.7,'water_ha']=np.nan; su.loc[su.observed_share<0.7,'water_ha']=np.nan
PM=pm.pivot(index='id',columns='year',values='water_ha')
an=pd.read_csv(D+'body_year.csv'); an['obs']=an.observed_ha/(an.observed_ha+an.unobserved_ha); an.loc[an.obs<0.8,'water_ha']=np.nan
P=an.pivot(index='id',columns='year',values='water_ha'); S=su.pivot(index='id',columns='year',values='water_ha')
ms.loc[ms.observed_share<0.9,['low_ha','water_ha','high_ha']]=np.nan
M=ms.pivot(index='id',columns='year',values='water_ha')
g=g.set_index('id')
wetM=M[[1975,1976]].max(axis=1,skipna=False); Lw=ms.pivot(index='id',columns='year',values='low_ha')[[1975,1976]].max(axis=1,skipna=False); Hw=ms.pivot(index='id',columns='year',values='high_ha')[[1975,1976]].max(axis=1,skipna=False)
g['wet_1975_76']=wetM; g['wet_1975_76_low']=Lw; g['wet_1975_76_high']=Hw
g['wet_1994_96']=P[[1994,1996]].max(axis=1,skipna=False); g['wet_2013_19']=P[[2013,2019]].max(axis=1,skipna=False)
g['typical_1990s']=P[list(range(1989,1999))].median(axis=1); g['typical_2010s']=P[list(range(2012,2022))].median(axis=1)
g['summer_1990s']=S[list(range(1989,1999))].median(axis=1); g['summer_2010s']=S[list(range(2012,2022))].median(axis=1)
big=g.footprint_ha>=5
g['chg_since_1975_pct']=(100*(g.wet_2013_19-g.wet_1975_76)/g.wet_1975_76).where(big&(g.wet_1975_76>=3)).round(0)
g['chg_since_1994_pct']=(100*(g.wet_2013_19-g.wet_1994_96)/g.wet_1994_96).where(g.wet_1994_96>=1).round(0)
tank=(g['type']!='river stretch')&~g.index.isin(['BW0001','BW0002'])
def status(r):
    if r['type']=='river stretch': return 'river'
    if r.name in ('BW0001','BW0002'): return 'large reservoir'
    if r.wet_1994_96<0.5 and r.wet_2013_19>=1 and (not big[r.name] or r.wet_1975_76<0.5): return 'new since mid-1990s'
    if big[r.name] and r.wet_1975_76<0.5 and r.wet_1994_96>=3: return 'built 1977-1994'
    if big[r.name] and r.wet_1975_76>=3 and r.wet_2013_19<0.5*r.wet_1975_76 and r.wet_1994_96<0.75*r.wet_1975_76: return 'shrunk by half or more since 1975-76'
    if big[r.name] and r.wet_1975_76>=3: return 'present since 1970s'
    return 'small or unclear before 1989'
g['status']=g.apply(status,axis=1)
g['lon']=g.lon.round(5); g['lat']=g.lat.round(5)
b=g.reset_index()[['id','label','name_basis','village','tehsil','type','lon','lat','footprint_ha','gaz_year','status','wet_1975_76','wet_1975_76_low','wet_1975_76_high','wet_1994_96','wet_2013_19','typical_1990s','typical_2010s','summer_1990s','summer_2010s','chg_since_1975_pct','chg_since_1994_pct']].round(2)
b.to_csv(O+'water_bodies.csv',index=False)
# long series
rows=[]
for i in P.index:
    for y in P.columns:
        rows.append((i,y,'Landsat 30 m (JRC)',P.loc[i,y],PM.loc[i,y],S.loc[i,y] if y in S.columns else np.nan,np.nan,np.nan))
mm=ms.set_index(['id','year'])
for (i,y),r in mm.iterrows(): rows.append((i,y,'Landsat MSS 60 m',r.water_ha,np.nan,np.nan,r.low_ha,r.high_ha))
by=pd.DataFrame(rows,columns=['id','year','sensor','max_water_ha','oct_nov_ha','summer_ha','low_ha','high_ha']).sort_values(['id','year']).round(2)
by.to_csv(O+'water_body_year.csv',index=False)
# district series
ds=pd.read_csv(D+'district_season.csv')
dy=pd.read_csv(D+'district_water_year.csv').set_index('year'); d=pd.DataFrame({'water_all_ha':dy.water_ha,'obs':1.0})
tk=g.index[tank]
d['tanks_ha']=P.loc[tk].sum(min_count=300); d['tanks_summer_ha']=S.loc[tk].sum(min_count=300)
d['mahi_bajaj_sagar_ha']=P.loc['BW0001']
d=d.reset_index()
dm=ds[ds.season=='post_monsoon_mss'][['year','water_ha','observed_share']].rename(columns={'water_ha':'water_all_ha','observed_share':'obs'})
dm['mahi_bajaj_sagar_ha']=dm.year.map(M.loc['BW0001'])
dm.loc[dm.obs<0.95,'water_all_ha']=np.nan
dist=pd.concat([dm,d]).sort_values('year').merge(rain[['year','rain_mm']],on='year',how='outer').merge(glc[['year','forest_ha','shrubland_ha','grassland_ha','cropland_ha','built_ha']].rename(columns=lambda c:c if c=='year' else 'lc_'+c),on='year',how='outer').sort_values('year')
dist.to_csv(O+'district_year.csv',index=False)
print(g.status.value_counts().to_string())
pan=tank&big&g.wet_1975_76.notna()&g.wet_1994_96.notna()&g.wet_2013_19.notna()
print('panel',pan.sum(),g.wet_1975_76[pan].sum().round(0),g.wet_1975_76_low[pan].sum().round(0),g.wet_1975_76_high[pan].sum().round(0),g.wet_1994_96[pan].sum().round(0),g.wet_2013_19[pan].sum().round(0))
pd.DataFrame([dict(panel_n=int(pan.sum()),wet_1975_76=g.wet_1975_76[pan].sum(),wet_1975_76_low=g.wet_1975_76_low[pan].sum(),wet_1975_76_high=g.wet_1975_76_high[pan].sum(),wet_1994_96=g.wet_1994_96[pan].sum(),wet_2013_19=g.wet_2013_19[pan].sum())]).round(0).to_csv(O+'tank_panel_summary.csv',index=False)
print(b[b.id.isin(['BW0085','BW0004','BW0003'])].T.to_string())
