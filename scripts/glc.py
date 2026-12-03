import rasterio, numpy as np, geopandas as gpd, pandas as pd
from rasterio.windows import from_bounds
from rasterio.features import rasterize
D='/home/claude/bw/data/'; G='/home/claude/bw/dl/glc/'; bb=(73.94,23.04,74.80,23.94)
b=gpd.read_file(D+'banswara.geojson')
files=[('GLC_FCS30D_19852000_E70N25_5years_V1.1.tif',[1985,1990,1995]),('GLC_FCS30D_20002022_E70N25_Annual_V1.1.tif',list(range(2000,2023)))]
grp={'cropland':[10,11,12,20],'forest':[51,52,61,62,71,72,81,82,91,92],'shrubland':[120,121,122],'grassland':[130],'sparse_bare':[140,150,152,153,200,201,202],'wetland':[181,182,183,184,185,186,187],'built':[190],'water':[210]}
rows=[];cls=[]
arrs={}
for f,ys in files:
    with rasterio.open(G+f) as s:
        w=from_bounds(*bb,transform=s.transform).round_offsets().round_lengths(); T=s.window_transform(w)
        a=s.read(window=w)
    dm=rasterize([(b.geometry.iloc[0],1)],out_shape=a.shape[1:],transform=T,dtype='uint8').astype(bool)
    lat=T.f+T.e*(np.arange(a.shape[1])+0.5); R=6371008.8
    pa=((np.deg2rad(abs(T.e))*R)*(np.deg2rad(T.a)*R*np.cos(np.deg2rad(lat)))/1e4)[:,None]*np.ones(a.shape[1:])
    for i,y in enumerate(ys):
        x=a[i]; arrs[y]=x
        r={'year':y}
        for g,c in grp.items(): r[g+'_ha']=round((pa*(np.isin(x,c)&dm)).sum(),0)
        r['open_forest_ha']=round((pa*(np.isin(x,[51,61,71,81,91])&dm)).sum(),0); r['closed_forest_ha']=round((pa*(np.isin(x,[52,62,72,82,92])&dm)).sum(),0)
        r['total_ha']=round((pa*((x>0)&dm)).sum(),0); rows.append(r)
        u,c=np.unique(x[dm],return_counts=True); cls.append({'year':y,**{int(k):int(v) for k,v in zip(u,c)}})
    np.savez_compressed(D+f'glc_{ys[0]}.npz',a=a,dm=dm,pa=pa.astype('float32'),ys=np.array(ys),T=np.array(T)[:6])
df=pd.DataFrame(rows); df.to_csv(D+'glc_year.csv',index=False); pd.set_option('display.width',250); print(df.to_string())
print(pd.DataFrame(cls).fillna(0).astype(int).iloc[[0,3,13,25]].T)
