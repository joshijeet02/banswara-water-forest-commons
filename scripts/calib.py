import requests, json, os, numpy as np, rasterio, pandas as pd, geopandas as gpd
from rasterio.warp import reproject, Resampling
from rasterio.features import rasterize
from scipy import ndimage as ndi
D='/home/claude/bw/data/'
it=json.load(open(D+'tm_items.json')); sid='LT05_L2SP_148044_19961019_02_T1'; f='/home/claude/bw/dl/tm/'+sid+'_nir.tif'
if not os.path.exists(f):
    s=requests.get('https://planetarycomputer.microsoft.com/api/sas/v1/sign',params={'href':it[sid]},timeout=60).json()['href']
    r=requests.get(s,timeout=600); r.raise_for_status(); open(f,'wb').write(r.content); print('dl',len(r.content))
z=np.load(D+'stack.npz'); pa=z['pa'].astype('float64'); st=z['st']
with rasterio.open(D+'water_2000.tif') as s0: T=s0.transform; shp=s0.shape; crs=s0.crs
with rasterio.open(f) as s:
    a=s.read(1).astype('float32'); tr=s.transform; c=s.crs
a[a==0]=np.nan; a=a*0.0000275-0.2
# emulate MSS: ~79 m IFOV -> 3x3 mean of 30 m, then resample to 60 m grid
v=np.isfinite(a); a0=np.where(v,a,0); k=np.ones((3,3))/9
num=ndi.convolve(a0,k,mode='nearest'); den=ndi.convolve(v.astype('float32'),k,mode='nearest'); sm=np.where(den>0.99,num/np.maximum(den,1e-6),np.nan)
m60=sm[::2,::2]; tr60=tr*tr.scale(2,2)
dst=np.zeros(shp,'float32'); reproject(m60,dst,src_transform=tr60,src_crs=c,dst_transform=T,dst_crs=crs,resampling=Resampling.bilinear,src_nodata=np.nan,dst_nodata=np.nan)
dst[dst==0]=np.nan
g=gpd.read_file(D+'bodies_named.gpkg')
lab=rasterize([(geom,i+1) for i,geom in enumerate(g.geometry)],out_shape=shp,transform=T,dtype='int32'); n=len(g); idx=np.arange(1,n+1); foot=ndi.sum(pa,lab,idx)
near=ndi.distance_transform_edt(lab==0,return_indices=True); dist_px=near[0]; nlab=lab[near[1][0],near[1][1]]
ever=(st>=2).any(0); V=np.isfinite(dst); a9=dst/np.nanmedian(dst[V&~ever])
jr=np.load(D+'monthly/m_1996_10.npy'); truth=ndi.sum(pa*(jr==2),lab,idx); tobs=ndi.sum(pa*(jr>=1),lab,idx)/foot; mobs=ndi.sum(pa*V,lab,idx)/foot
ok=(tobs>0.95)&(mobs>0.99)&(g['type']!='river stretch').values&~g.id.isin(['BW0001','BW0002']).values
print('bodies usable',ok.sum())
res={}
for t in (0.30,0.36,0.42,0.50,0.58):
    W=V&(a9<t); cl,nc=ndi.label(W,structure=np.ones((3,3))); touch=np.zeros(nc+1,bool); touch[np.unique(cl[(dist_px<=3)&(cl>0)])]=True
    sel=touch[cl]&(dist_px<=15); A=ndi.sum(pa*sel,nlab,idx); res[t]=A
    line=f't={t:.2f} total est {A[ok].sum():7.0f} vs truth {truth[ok].sum():7.0f} ratio {A[ok].sum()/truth[ok].sum():.2f} |'
    for lo,hi in ((1,5),(5,20),(20,100),(100,1e4)):
        mm=ok&(truth>=lo)&(truth<hi); line+=f' {lo}-{hi:g}ha n={mm.sum()} ratio {A[mm].sum()/truth[mm].sum():.2f}'
    print(line)
pd.DataFrame({'id':g.id,'truth':truth,'ok':ok,**{f't{t}':res[t] for t in res}}).to_csv(D+'calib.csv',index=False)
