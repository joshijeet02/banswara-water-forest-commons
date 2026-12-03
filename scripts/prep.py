import openpyxl, pandas as pd, os, subprocess, rasterio, geopandas as gpd
from rasterio.mask import mask
B='/home/claude/bw/'; f="/mnt/user-data/uploads/Data about Water bodies, Commons and forests in tribal India/raw/census2011_village_directory_rajasthan.xlsx"
want={124:'dungarpur',131:'pratapgarh'}
if not all(os.path.exists(B+f'data/vd2011_{s}.csv') for s in want.values()):
    wb=openpyxl.load_workbook(f,read_only=True); ws=wb[wb.sheetnames[0]]; rows={k:[] for k in want}; hdr=None
    for i,r in enumerate(ws.iter_rows(values_only=True)):
        if i==0: hdr=list(r); di=hdr.index('District Code'); continue
        try: k=int(r[di])
        except Exception: continue
        if k in rows: rows[k].append(r)
    for k,s in want.items(): pd.DataFrame(rows[k],columns=hdr).to_csv(B+f'data/vd2011_{s}.csv',index=False); print(s,len(rows[k]),flush=True)
d=gpd.read_file(B+'data/d2011.shp'); d=d[d.ST_NM=='Rajasthan'].to_crs(4326)
os.makedirs(B+'dl/chirps',exist_ok=True); out={s:[] for s in want.values()}
for y in range(1981,2026):
    p=B+f'dl/chirps/c{y}.tif'
    for t in range(3):
        subprocess.run(['curl','-s','-m','280','-o',p,f'https://data.chc.ucsb.edu/products/CHIRPS/v3.0/annual/global/tifs/chirps-v3.0.{y}.tif'])
        try:
            with rasterio.open(p) as s:
                for k,sl in want.items():
                    a,_=mask(s,d[d.censuscode==k].geometry,crop=True,all_touched=True,nodata=-9999); x=a[a>-9000]; out[sl].append((y,round(float(x.mean()))))
            break
        except Exception as e: err=e
    if os.path.exists(p): os.remove(p)
for s,v in out.items(): pd.DataFrame(v,columns=['year','rain_mm']).drop_duplicates('year').to_csv(B+f'data/rain_{s}.csv',index=False); print(s,'rain years',len(v),flush=True)
