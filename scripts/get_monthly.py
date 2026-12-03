import rasterio, numpy as np, os
from rasterio.windows import from_bounds
from concurrent.futures import ThreadPoolExecutor
bb=(73.94,23.04,74.80,23.94)
B="/vsicurl/https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GSWE/MonthlyHistory/LATEST/tiles/{y}/{y}_{m:02d}/{pre}0000200000-0001000000.tif"
def get(a):
    y,m=a; out=f"/home/claude/bw/data/monthly/m_{y}_{m:02d}.npy"
    if os.path.exists(out): return a,'c'
    err=None
    for t in range(4):
        try:
            with rasterio.Env(GDAL_HTTP_MAX_RETRY=5,GDAL_HTTP_RETRY_DELAY=3,GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
                with rasterio.open(B.format(y=y,m=m,pre='' if y==2021 else f'{y}_{m:02d}-')) as s:
                    w=from_bounds(*bb,transform=s.transform).round_offsets().round_lengths(); x=s.read(1,window=w)
            np.save(out,x); return a,(int((x==1).sum()),int((x==2).sum()))
        except Exception as e: err=e
    return a,f'FAIL {str(err)[:80]}'
jobs=[(y,m) for y in range(1984,2022) for m in range(1,13)]
fails=0
with ThreadPoolExecutor(8) as ex:
    for r in ex.map(get,jobs):
        if 'FAIL' in str(r[1]): fails+=1; print(r,flush=True)
print('done fails',fails)
