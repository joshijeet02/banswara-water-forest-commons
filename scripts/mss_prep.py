import rasterio, numpy as np, json, glob, os
from rasterio.warp import reproject, Resampling
D='/home/claude/bw/data/'; M='/home/claude/bw/dl/mss/'
with rasterio.open(D+'water_2000.tif') as s: T=s.transform; shp=s.shape; crs=s.crs
os.makedirs(D+'mss',exist_ok=True)
ids=sorted(set(os.path.basename(f).rsplit('_nir09',1)[0] for f in glob.glob(M+'*_nir09.tif')))
for i in ids:
    mtl=json.load(open(M+i+'_mtl.json'))['LANDSAT_METADATA_FILE']
    rr=mtl.get('LEVEL1_RADIOMETRIC_RESCALING',{}); sun=float(mtl['IMAGE_ATTRIBUTES']['SUN_ELEVATION'])
    l13=i[3] in '123'; bn={'green':4 if l13 else 1,'red':5 if l13 else 2,'nir08':6 if l13 else 3,'nir09':7 if l13 else 4}
    out={}
    for b,n in bn.items():
        with rasterio.open(M+f'{i}_{b}.tif') as s:
            dst=np.zeros(shp,'float32')
            reproject(rasterio.band(s,1),dst,dst_transform=T,dst_crs=crs,resampling=Resampling.bilinear,src_nodata=0,dst_nodata=0)
        mu=float(rr.get(f'REFLECTANCE_MULT_BAND_{n}',0)); ad=float(rr.get(f'REFLECTANCE_ADD_BAND_{n}',0))
        if mu==0: print('no refl coeff',i,b, [k for k in rr][:6])
        ref=(dst*mu+ad)/np.sin(np.deg2rad(sun)); ref[dst==0]=np.nan; out[b]=ref.astype('float32')
    with rasterio.open(M+f'{i}_qa_pixel.tif') as s:
        qa=np.zeros(shp,'uint16'); reproject(rasterio.band(s,1),qa,dst_transform=T,dst_crs=crs,resampling=Resampling.nearest)
    np.savez_compressed(D+f'mss/{i}.npz',qa=qa,**out)
    v=np.isfinite(out['nir09']); print(i,'sun %.0f valid %.2f'%(sun,v.mean()),'nir09 med %.3f green med %.3f'%(np.nanmedian(out['nir09']),np.nanmedian(out['green'])),'qa',np.unique(qa)[:8],flush=True)
