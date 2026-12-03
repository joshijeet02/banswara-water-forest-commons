import numpy as np, pandas as pd, geopandas as gpd, rasterio, os, glob, re, difflib
from rasterio.features import rasterize, shapes
from scipy import ndimage as ndi
from shapely.geometry import shape
D='/home/claude/bw/data/'
z=np.load(D+'stack.npz'); st=z['st']; dm=z['dm']; pa=z['pa'].astype('float64')
with rasterio.open(D+'water_2000.tif') as s: T=s.transform; shp=s.shape
g=gpd.read_file(D+'bodies.gpkg')
lab=rasterize([(geom,i+1) for i,geom in enumerate(g.geometry)],out_shape=shp,transform=T,dtype='int32')
n=len(g); idx=np.arange(1,n+1); foot=ndi.sum(pa,lab,idx)
def mon(y,m):
    f=D+f'monthly/m_{y}_{m:02d}.npy'
    return np.load(f) if os.path.exists(f) else None
rows=[]; dist=[]
for y in range(1989,2022):
    for season,months in (('post_monsoon',[(y,10),(y,11)]),('summer',[(y,4),(y,5)])):
        w=np.zeros(shp,bool); o=np.zeros(shp,bool)
        for yy,mm in months:
            x=mon(yy,mm)
            if x is None: continue
            w|=(x==2); o|=(x>=1)
        W=ndi.sum(pa*w,lab,idx); O=ndi.sum(pa*o,lab,idx)
        for j in range(n): rows.append((g.id[j],y,season,round(W[j],2),round(O[j]/foot[j],3)))
        ever=lab>0
        dist.append((y,season,round((pa*(w&dm)).sum(),0),round((pa*(o&ever&dm)).sum()/(pa*(ever&dm)).sum(),3)))
by=pd.DataFrame(rows,columns=['id','year','season','water_ha','observed_share'])
# ---- MSS seasons
seasons={1972:['LM01_L1TP_158044_19721115','LM01_L1TP_158044_19721221','LM01_L1TP_159044_19721116'],
1975:['LM02_L1TP_158044_19751022','LM02_L1TP_158044_19751127','LM02_L1TP_159044_19751110'],
1976:['LM02_L1TP_158044_19761016','LM02_L1TP_158044_19761103','LM02_L1TP_158044_19761227','LM02_L1TP_159044_19761104'],
1980:['LM03_L1TP_159044_19801128','LM03_L1TP_159044_19801216'],
1987:['LM05_L1TP_148044_19871027','LM05_L1TP_148043_19871027','LM05_L1TP_148044_19871214','LM05_L1TP_148043_19871214']}
everj=(st>=2).any(0)
near=ndi.distance_transform_edt(lab==0,return_indices=True)
dist_px=near[0]; nlab=lab[near[1][0],near[1][1]]
mrows=[]; mssw={}
for y,ids in seasons.items():
    W={t:np.zeros(shp,bool) for t in (0.36,0.42,0.50)}; V=np.zeros(shp,bool)
    for i in ids:
        m=np.load(D+f'mss/{i}_02_T2.npz'); n9=m['nir09']; v=np.isfinite(n9)
        a9=n9/np.nanmedian(n9[v&~everj])
        for t in W: W[t]|=v&(a9<t)
        V|=v
    mssw[y]=(W[0.42],V)
    for t in W:
        # components touching a footprint; count pixels within 15 px (~400 m) of that footprint
        cl,nc=ndi.label(W[t],structure=np.ones((3,3)))
        touch=np.zeros(nc+1,bool); touch[np.unique(cl[(dist_px<=3)&(cl>0)])]=True
        sel=touch[cl]&(dist_px<=15)
        A=ndi.sum(pa*sel,nlab,idx); O=ndi.sum(pa*V,lab,idx)
        for j in range(n): mrows.append((g.id[j],y,t,round(A[j],2),round(O[j]/foot[j],3)))
    dist.append((y,'post_monsoon_mss',round((pa*(W[0.42]&dm&(dist_px<=15))).sum(),0),round((pa*(V&dm)).sum()/(pa*dm).sum(),3)))
ms=pd.DataFrame(mrows,columns=['id','year','thr','water_ha','observed_share'])
msp=ms.pivot_table(index=['id','year'],columns='thr',values='water_ha').reset_index(); msp.columns=['id','year','low_ha','water_ha','high_ha']
msp=msp.merge(ms[ms.thr==0.42][['id','year','observed_share']],on=['id','year'])
by.to_csv(D+'body_season.csv',index=False); msp.to_csv(D+'body_mss.csv',index=False)
pd.DataFrame(dist,columns=['year','season','water_ha','observed_share']).to_csv(D+'district_season.csv',index=False)
np.savez_compressed(D+'mss_season_water.npz',**{f'w{y}':v[0] for y,v in mssw.items()},**{f'v{y}':v[1] for y,v in mssw.items()})
print(pd.DataFrame(dist,columns=['year','season','water_ha','obs']).pivot(index='year',columns='season',values='water_ha').to_string())
for i in ['BW0085','BW0003','BW0004','BW0006','BW0009','BW0016','BW0095']:
    a=by[(by.id==i)&(by.season=='post_monsoon')].set_index('year'); b=msp[msp.id==i].set_index('year')
    print(i,g[g.id==i].near.iloc[0],'| MSS',{y:(r.low_ha,r.water_ha,r.high_ha,r.observed_share) for y,r in b.iterrows()})
    print('    PM',{y:(r.water_ha if r.observed_share>0.7 else None) for y,r in a.iterrows()})
