import numpy as np, json, pandas as pd, geopandas as gpd, rasterio
from rasterio.features import shapes, rasterize
from scipy import ndimage as ndi
from shapely.geometry import shape, Point
from shapely.ops import unary_union
D='/home/claude/bw/data/'
z=np.load(D+'stack.npz'); st=z['st']; dm=z['dm']; pa=z['pa'].astype('float64'); yrs=z['yrs']
with rasterio.open(D+'water_2000.tif') as s: T=s.transform
wat=st>=2; perm=st==3; obs=st>=1
freq=wat.sum(0)
lab,n=ndi.label(freq>=1,structure=np.ones((3,3)))
idx=np.arange(1,n+1)
foot=ndi.sum(pa,lab,idx); nyr=ndi.maximum(freq,lab,idx)
indist=ndi.sum(pa*dm,lab,idx)
W=np.stack([ndi.sum(pa*wat[i],lab,idx) for i in range(len(yrs))])   # yr x body
P=np.stack([ndi.sum(pa*perm[i],lab,idx) for i in range(len(yrs))])
O=np.stack([ndi.sum(pa*obs[i],lab,idx) for i in range(len(yrs))])
keep=(W.max(0)>=1.0)&(nyr>=3)&(indist/foot>=0.2)
print('bodies kept',keep.sum(),'of',n)
ids=idx[keep]
# polygons
m=np.isin(lab,ids)
polys={}
for g,v in shapes(lab.astype('int32'),mask=m,transform=T,connectivity=8):
    polys.setdefault(int(v),[]).append(shape(g))
geom={k:unary_union(v) for k,v in polys.items()}
gdf=gpd.GeoDataFrame({'lab':list(geom)},geometry=list(geom.values()),crs=4326)
osm=gpd.read_file(D+'osm_water_bw.gpkg')
pl=json.load(open('/home/claude/bw/osm/osm_places.json'))['elements']
vill=[(e['tags'].get('name') or e['tags'].get('name:en'),e['tags']['place'],e['lon'],e['lat']) for e in pl if e['type']=='node' and e.get('tags',{}).get('place') in('village','hamlet','town','city','suburb','neighbourhood') and (e['tags'].get('name') or e['tags'].get('name:en'))]
vg=gpd.GeoDataFrame(vill,columns=['vname','place','lon','lat'],geometry=[Point(v[2],v[3]) for v in vill],crs=4326).to_crs(32643)
dams=[(e['tags'].get('name'),e['center']['lon'],e['center']['lat']) for e in pl if e['type']=='way' and e.get('tags',{}).get('waterway') in('dam','weir') and e['tags'].get('name')]
dg=gpd.GeoDataFrame(dams,columns=['dname','lon','lat'],geometry=[Point(d[1],d[2]) for d in dams],crs=4326).to_crs(32643) if dams else None
print('named dams',len(dams),[d[0] for d in dams])
gu=gdf.to_crs(32643)
riv=unary_union(osm[osm.water=='river'].geometry.values) if (osm.water=='river').any() else None
rows=[]
for (i,r),ru in zip(gdf.iterrows(),gu.geometry):
    k=r.lab; j=k-1; c=r.geometry.representative_point(); cu=ru.representative_point()
    d=vg.distance(cu); a=d.idxmin()
    name=None; src=None
    hit=osm[osm.name.notna()&(osm.water!='river')&osm.intersects(r.geometry)]
    if len(hit):
        hit=hit.assign(ov=hit.intersection(r.geometry).area).sort_values('ov',ascending=False); name=hit.name.iloc[0]; src='OpenStreetMap'
    if name is None and dg is not None:
        dd=dg.distance(ru)
        if dd.min()<250: name=dg.dname[dd.idxmin()]; src='OpenStreetMap dam'
    mrr=ru.minimum_rotated_rectangle; xs,ys=mrr.exterior.coords.xy
    e1=np.hypot(xs[1]-xs[0],ys[1]-ys[0]); e2=np.hypot(xs[2]-xs[1],ys[2]-ys[1]); L=max(e1,e2); Wd=max(min(e1,e2),1)
    fill=ru.area/(mrr.area+1)
    rshare=(r.geometry.intersection(riv).area/r.geometry.area) if riv is not None else 0
    typ='river stretch' if (rshare>0.3 or (L/Wd>6 and fill<0.35)) else 'tank or reservoir'
    rows.append(dict(lab=k,osm_name=name,name_src=src,near=vg.vname[a],near_km=round(d.min()/1000,2),lon=round(c.x,5),lat=round(c.y,5),footprint_ha=round(foot[j],2),share_in_district=round(indist[j]/foot[j],2),years_with_water=int((W[:,j]>=0.3).sum()),type=typ,elong=round(L/Wd,1),fill=round(fill,2),river_share=round(rshare,2)))
meta=pd.DataFrame(rows)
gdf=gdf.merge(meta,on='lab').sort_values('footprint_ha',ascending=False).reset_index(drop=True)
gdf['id']=['BW%04d'%(i+1) for i in range(len(gdf))]
gdf.to_file(D+'bodies.gpkg',driver='GPKG')
long=[]
for _,r in gdf.iterrows():
    j=r.lab-1
    for i,y in enumerate(yrs):
        long.append((r.id,int(y),round(W[i,j],2),round(P[i,j],2),round(O[i,j],2),round(foot[j]-O[i,j],2)))
pd.DataFrame(long,columns=['id','year','water_ha','permanent_ha','observed_ha','unobserved_ha']).to_csv(D+'body_year.csv',index=False)
print(gdf.type.value_counts()); print(gdf[['id','osm_name','near','near_km','footprint_ha','type','elong','fill','river_share','share_in_district']].head(40).to_string())
# district totals
dt=[(int(y),round((pa*(wat[i]&dm)).sum(),1),round((pa*(perm[i]&dm)).sum(),1),round((pa*(obs[i]&dm)).sum(),1)) for i,y in enumerate(yrs)]
pd.DataFrame(dt,columns=['year','water_ha','permanent_ha','observed_ha']).to_csv(D+'district_water_year.csv',index=False)
