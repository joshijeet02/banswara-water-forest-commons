import rasterio, numpy as np, geopandas as gpd
from rasterio.features import rasterize
from scipy import ndimage as ndi
D='/home/claude/bw/data/'
yrs=list(range(1989,2022))
with rasterio.open(D+'water_2000.tif') as s: T=s.transform; shp=s.shape; prof=s.profile
st=np.stack([rasterio.open(D+f'water_{y}.tif').read(1) for y in yrs])
b=gpd.read_file(D+'banswara.geojson')
dm=rasterize([(b.geometry.iloc[0],1)],out_shape=shp,transform=T,dtype='uint8').astype(bool)
# pixel area by row (ha)
lat=T.f+T.e*(np.arange(shp[0])+0.5)
R=6371008.8; dy=np.deg2rad(abs(T.e))*R; dx=np.deg2rad(T.a)*R*np.cos(np.deg2rad(lat))
pa=(dx*dy/1e4)[:,None]*np.ones(shp)
np.savez_compressed(D+'stack.npz',st=st,dm=dm,pa=pa.astype('float32'),yrs=np.array(yrs))
wat=(st>=2); obs=(st>=1)
print('district ha',(pa*dm).sum())
for i,y in enumerate(yrs):
    m=dm; print(y, 'water %.0f perm %.0f dry %.0f ha'%((pa*(wat[i]&m)).sum(),(pa*((st[i]==3)&m)).sum(),(pa*((st[i]==1)&m)).sum()))
freq=wat.sum(0); ever=obs.any(0)
print('ever-mask ha',(pa*(ever&dm)).sum(),'water>=1yr',(pa*((freq>=1)&dm)).sum(),'>=5yr',(pa*((freq>=5)&dm)).sum())
for k in (1,3,5):
    lab,n=ndi.label((freq>=k),structure=np.ones((3,3)))
    a=ndi.sum(pa,lab,range(1,n+1)); a=np.array(a)
    print(k,'components',n,'>=0.5ha',(a>=0.5).sum(),'>=1ha',(a>=1).sum(),'>=5ha',(a>=5).sum(),'>=50',(a>=50).sum(),'top',np.sort(a)[-8:].round(0))
