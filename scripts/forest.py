import rasterio, numpy as np, geopandas as gpd, pandas as pd, sys
from rasterio.windows import from_bounds
from rasterio.features import rasterize
D='/home/claude/bw/data/'; bb=(73.94,23.04,74.80,23.94)
b=gpd.read_file(D+'banswara.geojson')
def win(url,out):
    with rasterio.Env(CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_HTTP_MAX_RETRY=5,GDAL_HTTP_RETRY_DELAY=3,GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
        with rasterio.open(url) as s:
            w=from_bounds(*bb,transform=s.transform).round_offsets().round_lengths()
            a=s.read(1,window=w); p=s.profile.copy(); T=s.window_transform(w)
            p.update(height=a.shape[0],width=a.shape[1],transform=T,compress='deflate',tiled=False)
            for k in ('blockxsize','blockysize'): p.pop(k,None)
    with rasterio.open(D+out,'w',**p) as d: d.write(a,1)
    return a,T
H='/home/claude/bw/dl/hansen/%s.tif'
tc,T=win(H%'treecover2000','h_tc2000.tif'); ly,_=win(H%'lossyear','h_lossyear.tif'); gn,_=win(H%'gain','h_gain.tif')
dm=rasterize([(b.geometry.iloc[0],1)],out_shape=tc.shape,transform=T,dtype='uint8').astype(bool)
lat=T.f+T.e*(np.arange(tc.shape[0])+0.5); R=6371008.8
pa=((np.deg2rad(abs(T.e))*R)*(np.deg2rad(T.a)*R*np.cos(np.deg2rad(lat)))/1e4)[:,None]*np.ones(tc.shape)
print('district ha',(pa*dm).sum())
for th in (10,15,20,30,50):
    f=(tc>=th)&dm; print('tc2000>=%d: %.0f ha (%.1f%%)  loss01-24 %.0f ha'%(th,(pa*f).sum(),100*(pa*f).sum()/(pa*dm).sum(),(pa*(f&(ly>0))).sum()))
print('gain 2000-12 ha',(pa*((gn==1)&dm)).sum())
rows=[]
for y in range(1,25):
    rows.append((2000+y,round((pa*((ly==y)&dm&(tc>=10))).sum(),1),round((pa*((ly==y)&dm&(tc>=30))).sum(),1)))
pd.DataFrame(rows,columns=['year','loss_ha_tc10','loss_ha_tc30']).to_csv(D+'hansen_loss_year.csv',index=False); print(rows)
print('tc hist',np.histogram(tc[dm],bins=[0,1,10,20,30,40,50,75,101])[0])
