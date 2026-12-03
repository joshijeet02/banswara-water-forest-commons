import numpy as np, pandas as pd, geopandas as gpd, rasterio, os, sys
from rasterio.features import rasterize
from rasterio.transform import Affine
from scipy import ndimage as ndi
D='/home/claude/bw/data/'; U=sys.argv[1]
v=gpd.read_file(D+'villages_bw.gpkg').reset_index(drop=True); v['vid']=np.arange(1,len(v)+1); v['code']=v.CEN_2001.str[-6:]
n=len(v); idx=np.arange(1,n+1)
# --- water (JRC grid)
z=np.load(D+'stack.npz'); pa=z['pa'].astype('float64'); dm=z['dm']
with rasterio.open(D+'water_2000.tif') as s: T=s.transform; shp=s.shape
lab=rasterize([(g,i) for g,i in zip(v.geometry,v.vid)],out_shape=shp,transform=T,dtype='int32')
varea=ndi.sum(pa,lab,idx)
def mon(y,m):
    f=D+f'monthly/m_{y}_{m:02d}.npy'; return np.load(f) if os.path.exists(f) else None
ever=(z['st']>=2).any(0)
rows=[]
st=z['st']; yrs=list(z['yrs'])
for k,y in enumerate(yrs):
    W=ndi.sum(pa*(st[k]>=2),lab,idx); O=ndi.sum(pa*((st[k]>=1)&ever),lab,idx); E=ndi.sum(pa*ever,lab,idx)
    for j in range(n): rows.append((v.code[j],int(y),round(W[j],2),round(O[j]/E[j],2) if E[j]>0 else 1.0))
wv=pd.DataFrame(rows,columns=['code','year','water_ha','water_obs'])
# --- land cover (GLC grid)
grp={'crop':[10,11,12,20],'forest':[51,52,61,62,71,72,81,82,91,92],'shrub':[120,121,122],'grass':[130],'built':[190]}
lrows=[]
for f in ('glc_1985.npz','glc_2000.npz'):
    q=np.load(D+f); a=q['a']; pa2=q['pa'].astype('float64'); ys=q['ys']; T2=Affine(*q['T'])
    lab2=rasterize([(g,i) for g,i in zip(v.geometry,v.vid)],out_shape=a.shape[1:],transform=T2,dtype='int32')
    A2=ndi.sum(pa2,lab2,idx)
    for k,y in enumerate(ys):
        r={g:ndi.sum(pa2*np.isin(a[k],c),lab2,idx) for g,c in grp.items()}
        for j in range(n): lrows.append((v.code[j],int(y),round(A2[j],1),*[round(r[g][j],1) for g in grp]))
lv=pd.DataFrame(lrows,columns=['code','year','area_ha']+[g+'_ha' for g in grp])
# --- census
vd=pd.read_csv(D+'vd2011_banswara.csv',low_memory=False)
ren={'Village Code':'code','Village Name':'vd_name','Sub District Name':'tehsil','CD Block Name':'block','Gram Panchayat Name':'gp','Total Geographical Area (in Hectares)':'rec_area_ha','Forest Area (in Hectares)':'rec_forest_ha','Area under Non-Agricultural Uses (in Hectares)':'rec_nonag_ha','Barren & Un-cultivable Land Area (in Hectares)':'rec_barren_ha','Permanent Pastures and Other Grazing Land Area (in Hectares)':'rec_pasture_ha','Land Under Miscellaneous Tree Crops etc. Area (in Hectares)':'rec_misctree_ha','Culturable Waste Land Area (in Hectares)':'rec_cultwaste_ha','Fallows Land other than Current Fallows Area (in Hectares)':'rec_oldfallow_ha','Current Fallows Area (in Hectares)':'rec_curfallow_ha','Net Area Sown (in Hectares)':'rec_netsown_ha','Total Population of Village':'pop_vd'}
vd=vd.rename(columns=ren); vd['code']=vd.code.astype(int).astype(str).str.zfill(6)
keep=[c for c in ren.values() if c in vd.columns]; vd=vd[keep]
p=pd.read_excel(U+'/census2011_pca_banswara.xlsx'); print(p.columns.tolist()[:20])
p=p[(p.Level=='VILLAGE')&(p.TRU=='Rural')] if 'Level' in p.columns else p
p['code']=p['Town/Village'].astype(int).astype(str).str.zfill(6)
pc=p[['code','TOT_P','P_ST','P_SC','No_HH']].rename(columns={'TOT_P':'pop','P_ST':'st_pop','P_SC':'sc_pop','No_HH':'hh'})
meta=v[['code','NAME','SUB_DIST_CODE']].rename(columns={'NAME':'name','SUB_DIST_CODE':'tehsil_map'})
c=v.to_crs(32643).centroid.to_crs(4326); meta['lon']=c.x.round(5); meta['lat']=c.y.round(5); meta['map_area_ha']=varea.round(1)
meta=meta.merge(vd,on='code',how='left').merge(pc,on='code',how='left')
print('villages',len(meta),'matched VD',meta.rec_area_ha.notna().sum(),'matched PCA',meta['pop'].notna().sum())
print('unmatched sample',meta[meta.rec_area_ha.isna()][['code','name']].head(8).to_string())
print('map vs record area corr', meta[['map_area_ha','rec_area_ha']].corr().iloc[0,1], meta.map_area_ha.sum(), meta.rec_area_ha.sum())
meta.to_csv(D+'village_meta.csv',index=False); wv.to_csv(D+'village_water_year.csv',index=False); lv.to_csv(D+'village_landcover_year.csv',index=False)
print(lv.groupby('year')[['forest_ha','shrub_ha','crop_ha']].sum().iloc[[0,3,25]])
