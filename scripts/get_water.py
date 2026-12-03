import rasterio, numpy as np, sys, os
from rasterio.windows import from_bounds
from concurrent.futures import ThreadPoolExecutor
bb=(73.94,23.04,74.80,23.94)
B="/vsicurl/https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GSWE/YearlyClassification/LATEST/tiles/yearlyClassification{y}/yearlyClassification{y}{sep}0000200000-0001000000.tif"
def get(y):
    out=f"/home/claude/bw/data/water_{y}.tif"
    if os.path.exists(out): return y,'cached'
    for attempt in range(4):
        try:
            with rasterio.Env(CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_HTTP_MAX_RETRY=5,GDAL_HTTP_RETRY_DELAY=3,GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
                with rasterio.open(B.format(y=y,sep="_" if y==2021 else "-")) as s:
                    w=from_bounds(*bb,transform=s.transform).round_offsets().round_lengths()
                    a=s.read(1,window=w); p=s.profile.copy()
                    p.update(height=a.shape[0],width=a.shape[1],transform=s.window_transform(w),compress='deflate',tiled=False)
                    for k in ('blockxsize','blockysize'): p.pop(k,None)
            with rasterio.open(out,'w',**p) as d: d.write(a,1)
            return y,dict(zip(*np.unique(a,return_counts=True)))
        except Exception as e: err=e
    return y,f'FAIL {err}'
with ThreadPoolExecutor(6) as ex:
    for r in ex.map(get,range(1984,2022)): print(r,flush=True)
