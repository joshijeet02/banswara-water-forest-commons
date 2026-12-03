# One-district pipeline: python3 pipe.py <District name> <slug>
import sys, os, json, re, glob, numpy as np, pandas as pd, geopandas as gpd, rasterio, requests
from rasterio.windows import from_bounds
from rasterio.features import rasterize, shapes
from rasterio.warp import reproject, Resampling
from rasterio.transform import Affine
from scipy import ndimage as ndi
from shapely.geometry import shape
from shapely.ops import unary_union
from concurrent.futures import ThreadPoolExecutor

NAME, SLUG = sys.argv[1], sys.argv[2]
BASE = '/home/claude/bw/'; D = BASE + 'd/' + SLUG + '/'; O = BASE + 'site/data/' + SLUG + '/'
MSSD = BASE + 'dl/mss/'; RAW = '/mnt/user-data/uploads/Data about Water bodies, Commons and forests in tribal India/raw/'
for p in (D, O, D + 'm', MSSD): os.makedirs(p, exist_ok=True)
def log(*a): print(SLUG, *a, flush=True)

# ---------- A boundary
dist = gpd.read_file(BASE + 'data/d2011.shp'); dist = dist[(dist.DISTRICT == NAME) & (dist.ST_NM == 'Rajasthan')].to_crs(4326)
geom = dist.geometry.iloc[0]; b = geom.bounds; bb = (b[0] - 0.03, b[1] - 0.03, b[2] + 0.03, b[3] + 0.03)
dist.to_file(D + 'boundary.geojson', driver='GeoJSON')
J = '/vsicurl/https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GSWE/'
ENV = dict(GDAL_HTTP_MAX_RETRY=5, GDAL_HTTP_RETRY_DELAY=3, GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR')
def window(url, out, tif=False):
    if os.path.exists(out): return
    for t in range(4):
        try:
            with rasterio.Env(**ENV):
                with rasterio.open(url) as s:
                    w = from_bounds(*bb, transform=s.transform).round_offsets().round_lengths(); a = s.read(1, window=w)
                    if tif:
                        p = s.profile.copy(); p.update(height=a.shape[0], width=a.shape[1], transform=s.window_transform(w), compress='deflate', tiled=False)
                        for k in ('blockxsize', 'blockysize'): p.pop(k, None)
                        with rasterio.open(out, 'w', **p) as d: d.write(a, 1)
                    else: np.save(out, a)
            return
        except Exception as e: err = e
    log('FAIL', url[-60:], str(err)[:80])
T10 = '0000200000-0001000000.tif'
yrs = list(range(1989, 2022))
jobs = [(J + f'YearlyClassification/LATEST/tiles/yearlyClassification{y}/yearlyClassification{y}{"_" if y == 2021 else "-"}{T10}', D + f'y_{y}.tif', True) for y in yrs]
jobs += [(J + f'MonthlyHistory/LATEST/tiles/{y}/{y}_{m:02d}/{"" if y == 2021 else f"{y}_{m:02d}-"}{T10}', D + f'm/m_{y}_{m:02d}.npy', False) for y in yrs for m in (4, 5, 10, 11)]
with ThreadPoolExecutor(8) as ex: list(ex.map(lambda j: window(*j), jobs))
with rasterio.open(D + 'y_2000.tif') as s: T = s.transform; shp = s.shape; crs = s.crs
st = np.stack([rasterio.open(D + f'y_{y}.tif').read(1) for y in yrs])
dm = rasterize([(geom, 1)], out_shape=shp, transform=T, dtype='uint8').astype(bool)
lat = T.f + T.e * (np.arange(shp[0]) + 0.5); R = 6371008.8
pa = ((np.deg2rad(abs(T.e)) * R) * (np.deg2rad(T.a) * R * np.cos(np.deg2rad(lat))) / 1e4)[:, None] * np.ones(shp)
wat = st >= 2; obs = st >= 1; freq = wat.sum(0); ever = freq >= 1
log('district ha', round((pa * dm).sum()))

# ---------- C bodies
lab, n = ndi.label(ever, structure=np.ones((3, 3))); idx = np.arange(1, n + 1)
foot = ndi.sum(pa, lab, idx); nyr = ndi.maximum(freq, lab, idx); indist = ndi.sum(pa * dm, lab, idx)
Wy = np.stack([ndi.sum(pa * wat[i], lab, idx) for i in range(len(yrs))])
keep = (Wy.max(0) >= 1.0) & (nyr >= 3) & (indist / foot >= 0.2); ids = idx[keep]
polys = {}
for g, v in shapes(lab.astype('int32'), mask=np.isin(lab, ids), transform=T, connectivity=8): polys.setdefault(int(v), []).append(shape(g))
G = gpd.GeoDataFrame({'lab0': list(polys)}, geometry=[unary_union(v) for v in polys.values()], crs=4326)
G['footprint_ha'] = [foot[k - 1] for k in G.lab0]; G = G.sort_values('footprint_ha', ascending=False).reset_index(drop=True)
PRE = ''.join(w[0] for w in re.findall(r'[A-Za-z]+', NAME))[:1].upper() + SLUG[1].upper()
G['id'] = [f'{PRE}{i + 1:04d}' for i in range(len(G))]
gu = G.to_crs(32643)
def kind(ru):
    m = ru.minimum_rotated_rectangle; xs, ys = m.exterior.coords.xy
    e1 = np.hypot(xs[1] - xs[0], ys[1] - ys[0]); e2 = np.hypot(xs[2] - xs[1], ys[2] - ys[1]); L = max(e1, e2); W = max(min(e1, e2), 1)
    return 'river stretch' if (L / W > 6 and ru.area / (m.area + 1) < 0.35) else 'tank or reservoir'
G['type'] = [kind(x) for x in gu.geometry]
G['osm_name'] = None
of = RAW + 'osm_water_' + SLUG + '.json'
if os.path.exists(of):
    from shapely.geometry import Polygon, LineString
    from shapely.ops import polygonize
    rws = []
    for e in json.load(open(of))['elements']:
        t = e.get('tags', {})
        try:
            if e['type'] == 'way':
                cc = [(p['lon'], p['lat']) for p in e['geometry']]
                if len(cc) < 4 or cc[0] != cc[-1]: continue
                gm = Polygon(cc)
            else: gm = unary_union(list(polygonize(unary_union([LineString([(p['lon'], p['lat']) for p in m['geometry']]) for m in e['members'] if m['type'] == 'way' and m.get('role') != 'inner' and 'geometry' in m]))))
            if gm.is_empty: continue
            rws.append((t.get('name') or t.get('name:en'), t.get('water'), gm if gm.is_valid else gm.buffer(0)))
        except Exception: pass
    osm = gpd.GeoDataFrame(rws, columns=['name', 'water', 'geometry'], crs=4326)
    riv = osm[osm.water.isin(['river', 'stream', 'canal'])]; rivu = unary_union(riv.geometry.values) if len(riv) else None
    nmd = osm[osm.name.notna() & ~osm.water.isin(['river', 'stream', 'canal'])]
    for i, gmm in enumerate(G.geometry):
        if rivu is not None and gmm.intersection(rivu).area / gmm.area > 0.3: G.loc[i, 'type'] = 'river stretch'
        h = nmd[nmd.intersects(gmm)]
        if len(h) and G.loc[i, 'type'] != 'river stretch': G.loc[i, 'osm_name'] = h.assign(ov=h.intersection(gmm).area).sort_values('ov', ascending=False).name.iloc[0]
c = G.geometry.representative_point(); G['lon'] = c.x.round(5); G['lat'] = c.y.round(5)
lab = rasterize([(g, i + 1) for i, g in enumerate(G.geometry)], out_shape=shp, transform=T, dtype='int32'); n = len(G); idx = np.arange(1, n + 1); foot = ndi.sum(pa, lab, idx)
log('bodies', n, G['type'].value_counts().to_dict())

# ---------- D yearly and seasonal area
def per(mask_w, mask_o):
    W = ndi.sum(pa * mask_w, lab, idx); Ob = ndi.sum(pa * mask_o, lab, idx) / foot; W = np.where(Ob >= 0.8, W, np.nan); return W
A = pd.DataFrame({y: per(wat[i], obs[i]) for i, y in enumerate(yrs)}, index=G.id)
def season(y, months):
    w = np.zeros(shp, bool); o = np.zeros(shp, bool)
    for m in months:
        f = D + f'm/m_{y}_{m:02d}.npy'
        if os.path.exists(f): x = np.load(f); w |= (x == 2); o |= (x >= 1)
    return per(w, o)
ON = pd.DataFrame({y: season(y, (10, 11)) for y in yrs}, index=G.id); SU = pd.DataFrame({y: season(y, (4, 5)) for y in yrs}, index=G.id)

# ---------- E early scenes (Landsat MSS, 60 m)
S = 'https://planetarycomputer.microsoft.com/api/stac/v1/search'
feats = []; body = {'collections': ['landsat-c2-l1'], 'bbox': list(b), 'datetime': '1972-01-01/1988-12-31', 'limit': 500}
r = requests.post(S, json=body, timeout=120).json(); feats += r['features']
while True:
    nx = [l for l in r.get('links', []) if l['rel'] == 'next']
    if not nx: break
    r = requests.post(nx[0]['href'], json=nx[0].get('body', body), timeout=120).json(); feats += r['features']
cand = [f for f in feats if f['id'].startswith('LM') and '_L1TP_' in f['id'] and int(f['properties']['datetime'][5:7]) >= 10 and int(f['properties']['datetime'][:4]) in (1972, 1975, 1976, 1980, 1987) and shape(f['geometry']).intersection(geom).area / geom.area > 0.15]
def fetch(f):
    out = {}
    for a in ('nir09', 'mtl.json'):
        p = MSSD + f['id'] + '_' + a.replace('.json', '') + ('.json' if 'json' in a else '.tif'); out[a] = p
        if os.path.exists(p) and os.path.getsize(p) > 1000: continue
        for t in range(4):
            try:
                h = requests.get('https://planetarycomputer.microsoft.com/api/sas/v1/sign', params={'href': f['assets'][a]['href']}, timeout=60).json()['href']
                q = requests.get(h, timeout=300); q.raise_for_status(); open(p, 'wb').write(q.content); break
            except Exception as e: err = e
    return f['id']
with ThreadPoolExecutor(3) as ex: list(ex.map(fetch, cand))
near = ndi.distance_transform_edt(lab == 0, return_indices=True); dpx = near[0]; nlab = lab[near[1][0], near[1][1]]
seas = {}
for f in cand:
    i = f['id']; y = int(f['properties']['datetime'][:4])
    try:
        mtl = json.load(open(MSSD + i + '_mtl.json'))['LANDSAT_METADATA_FILE']; rr = mtl['LEVEL1_RADIOMETRIC_RESCALING']; bn = 7 if i[3] in '123' else 4
        with rasterio.open(MSSD + i + '_nir09.tif') as s:
            dst = np.zeros(shp, 'float32'); reproject(rasterio.band(s, 1), dst, dst_transform=T, dst_crs=crs, resampling=Resampling.bilinear, src_nodata=0, dst_nodata=0)
        ref = dst * float(rr[f'REFLECTANCE_MULT_BAND_{bn}']) + float(rr[f'REFLECTANCE_ADD_BAND_{bn}']); v = dst > 0
        if v.sum() < 1000: continue
        med = np.median(ref[v & ~ever]); a9 = ref / med
        noise = (v & ~ever & (dpx > 20) & (a9 < 0.42)).sum() / max(1, (v & ~ever & (dpx > 20)).sum())
        if med < 0.05 or noise > 0.01: log('reject scene', i, round(float(med), 3), round(float(noise), 4)); continue
        seas.setdefault(y, []).append((a9, v)); log('use scene', i)
    except Exception as e: log('scene error', i, str(e)[:80])
mrows = []
for y, lst in seas.items():
    V = np.zeros(shp, bool); Wt = {t: np.zeros(shp, bool) for t in (0.36, 0.42, 0.50)}
    for a9, v in lst:
        V |= v
        for t in Wt: Wt[t] |= v & (a9 < t)
    ob = ndi.sum(pa * V, lab, idx) / foot; res = {}
    for t in Wt:
        cl, nc = ndi.label(Wt[t], structure=np.ones((3, 3))); touch = np.zeros(nc + 1, bool); touch[np.unique(cl[(dpx <= 3) & (cl > 0)])] = True
        res[t] = np.where(ob >= 0.95, ndi.sum(pa * (touch[cl] & (dpx <= 15)), nlab, idx), np.nan)
    for j in range(n): mrows.append((G.id[j], y, res[0.42][j], res[0.36][j], res[0.50][j]))
MS = pd.DataFrame(mrows, columns=['id', 'year', 'water_ha', 'low_ha', 'high_ha'])
M = MS.pivot(index='id', columns='year', values='water_ha').reindex(G.id) if len(MS) else pd.DataFrame(index=G.id)
for y in (1975, 1976):
    if y not in M.columns: M[y] = np.nan
log('early seasons', sorted(seas))

# ---------- H villages
vp = pd.concat([gpd.read_file(BASE + f'dl/vill/rj{i}.geojson', bbox=bb) for i in range(1, 5)], ignore_index=True).set_crs(4326, allow_override=True)
vp['geometry'] = vp.buffer(0); vp = vp[vp.representative_point().within(geom)].reset_index(drop=True); vp['code'] = vp.CEN_2001.str[-6:]; vp['vid'] = np.arange(1, len(vp) + 1)
vdf = BASE + 'data/vd2011_' + SLUG + '.csv'
vd = pd.read_csv(vdf, low_memory=False)
col = lambda k: [c for c in vd.columns if k in c][0]
ren = {'Village Code': 'code', 'Village Name': 'village', 'Sub District Name': 'tehsil', 'CD Block Name': 'block', 'Gram Panchayat Name': 'gp', 'Total Geographical Area (in Hectares)': 'rec_area_ha', 'Forest Area (in Hectares)': 'rec_forest_ha', 'Area under Non-Agricultural Uses (in Hectares)': 'rec_nonag_ha', 'Barren & Un-cultivable Land Area (in Hectares)': 'rec_barren_ha', 'Permanent Pastures and Other Grazing Land Area (in Hectares)': 'rec_pasture_ha', 'Land Under Miscellaneous Tree Crops etc. Area (in Hectares)': 'rec_misctree_ha', 'Culturable Waste Land Area (in Hectares)': 'rec_cultwaste_ha', 'Fallows Land other than Current Fallows Area (in Hectares)': 'rec_oldfallow_ha', 'Current Fallows Area (in Hectares)': 'rec_curfallow_ha', 'Net Area Sown (in Hectares)': 'rec_netsown_ha', 'Total Population of Village': 'pop', col('Scheduled Tribes Population'): 'st_pop'}
vd = vd.rename(columns=ren)[list(ren.values())]; vd['code'] = vd.code.astype(int).astype(str).str.zfill(6)
for k in vd.columns:
    if k.endswith('_ha') or k in ('pop', 'st_pop'): vd[k] = pd.to_numeric(vd[k], errors='coerce')
vlab = rasterize([(g, i) for g, i in zip(vp.geometry, vp.vid)], out_shape=shp, transform=T, dtype='int32'); vidx = vp.vid.values
varea = pd.Series(ndi.sum(pa, vlab, vidx), index=vp.code).groupby(level=0).sum()
cen = vp.to_crs(32643).centroid.to_crs(4326); pos = pd.DataFrame({'code': vp.code, 'lon': cen.x.round(5), 'lat': cen.y.round(5)}).drop_duplicates('code')
vm = vd.merge(pos, on='code', how='left'); vm['map_area_ha'] = vm.code.map(varea).round(1); vm['st_share_pct'] = (100 * vm.st_pop / vm['pop']).round(1)
for k in ('forest', 'pasture', 'cultwaste'): vm[f'rec_{k}_pct'] = (100 * vm[f'rec_{k}_ha'] / vm.rec_area_ha).round(1)
vm['rec_commons_pct'] = (100 * (vm.rec_pasture_ha + vm.rec_cultwaste_ha + vm.rec_misctree_ha) / vm.rec_area_ha).round(1)
vm[['code', 'village', 'tehsil', 'block', 'gp', 'lon', 'lat', 'map_area_ha', 'rec_area_ha', 'pop', 'st_pop', 'st_share_pct', 'rec_forest_ha', 'rec_pasture_ha', 'rec_cultwaste_ha', 'rec_barren_ha', 'rec_nonag_ha', 'rec_netsown_ha', 'rec_forest_pct', 'rec_pasture_pct', 'rec_cultwaste_pct', 'rec_commons_pct']].to_csv(O + 'villages.csv', index=False)
vw = []
for k, y in enumerate(yrs):
    W = pd.Series(ndi.sum(pa * wat[k], vlab, vidx), index=vp.code).groupby(level=0).sum(); vw.append(pd.DataFrame({'code': W.index, 'year': y, 'water_ha': W.values.round(2)}))
vw = pd.concat(vw)
# body -> village
ov = gpd.overlay(gu[['id', 'geometry']], vp.to_crs(32643)[['NAME', 'SUB_DIST_CODE', 'code', 'geometry']], how='intersection'); ov['a'] = ov.area
best = ov.sort_values('a', ascending=False).drop_duplicates('id').set_index('id')
G['village'] = G.id.map(best.NAME).str.title(); G['tehsil'] = G.id.map(best.SUB_DIST_CODE); G['village_code'] = G.id.map(best.code)
G['label'] = [('River stretch near ' if t == 'river stretch' else 'Water body at ') + (v if isinstance(v, str) else 'unmapped village') for t, v in zip(G['type'], G.village)]
G['name_basis'] = ['known name' if isinstance(o, str) and t != 'river stretch' else 'village location only' for o, t in zip(G.osm_name, G['type'])]
G['label'] = [o if nb == 'known name' else l for o, nb, l in zip(G.osm_name, G.name_basis, G.label)]; G['gaz_year'] = ''

# ---------- G land cover
grp = {'crop': [10, 11, 12, 20], 'forest': [51, 52, 61, 62, 71, 72, 81, 82, 91, 92], 'shrub': [120, 121, 122], 'grass': [130], 'built': [190]}
drow = []; vl = []
for f, ys in (('GLC_FCS30D_19852000_E70N25_5years_V1.1.tif', [1985, 1990, 1995]), ('GLC_FCS30D_20002022_E70N25_Annual_V1.1.tif', list(range(2000, 2023)))):
    with rasterio.open(BASE + 'dl/glc/' + f) as s:
        w = from_bounds(max(bb[0], s.bounds.left), max(bb[1], s.bounds.bottom), min(bb[2], s.bounds.right), min(bb[3], s.bounds.top), transform=s.transform).round_offsets().round_lengths(); T2 = s.window_transform(w); a = s.read(window=w)
    dm2 = rasterize([(geom, 1)], out_shape=a.shape[1:], transform=T2, dtype='uint8').astype(bool)
    la = T2.f + T2.e * (np.arange(a.shape[1]) + 0.5); pa2 = ((np.deg2rad(abs(T2.e)) * R) * (np.deg2rad(T2.a) * R * np.cos(np.deg2rad(la))) / 1e4)[:, None] * np.ones(a.shape[1:])
    vl2 = rasterize([(g, i) for g, i in zip(vp.geometry, vp.vid)], out_shape=a.shape[1:], transform=T2, dtype='int32'); ar = pd.Series(ndi.sum(pa2, vl2, vidx), index=vp.code).groupby(level=0).sum()
    for k, y in enumerate(ys):
        drow.append({'year': y, **{'lc_' + g + '_ha': round((pa2 * (np.isin(a[k], cc) & dm2)).sum()) for g, cc in grp.items()}, 'lc_cover': (pa2 * ((a[k] > 0) & dm2)).sum() / (pa2 * dm2).sum()})
        if y in [1990, 1995] + list(range(2000, 2022)):
            df = pd.DataFrame({'code': ar.index, 'year': y})
            for g, cc in grp.items():
                if g == 'grass': continue
                h = pd.Series(ndi.sum(pa2 * np.isin(a[k], cc), vl2, vidx), index=vp.code).groupby(level=0).sum(); df[g + '_pct'] = (100 * h / ar).round(1).values
                if g == 'forest': df['forest_ha'] = h.round(1).values
            vl.append(df)
lc = pd.DataFrame(drow).rename(columns={'lc_shrub_ha': 'lc_shrubland_ha', 'lc_grass_ha': 'lc_grassland_ha', 'lc_crop_ha': 'lc_cropland_ha'})
log('land cover coverage', round(float(lc.lc_cover.min()), 3))
vy = pd.concat(vl).merge(vw, on=['code', 'year'], how='left'); vy = vy[vy.code.isin(vm.code)]
vy[['code', 'year', 'forest_pct', 'shrub_pct', 'crop_pct', 'built_pct', 'forest_ha', 'water_ha']].to_csv(O + 'village_year.csv', index=False)

# ---------- I outputs
G = G.set_index('id'); lo = MS.pivot(index='id', columns='year', values='low_ha').reindex(G.index) if len(MS) else M; hi = MS.pivot(index='id', columns='year', values='high_ha').reindex(G.index) if len(MS) else M
for X in (lo, hi):
    for y in (1975, 1976):
        if y not in X.columns: X[y] = np.nan
mx = lambda X, a, c: X[[a, c]].max(axis=1, skipna=False)
G['wet_1975_76'] = mx(M, 1975, 1976); G['wet_1975_76_low'] = mx(lo, 1975, 1976); G['wet_1975_76_high'] = mx(hi, 1975, 1976)
G['wet_1994_96'] = mx(A, 1994, 1996); G['wet_2013_19'] = mx(A, 2013, 2019)
G['typical_1990s'] = A[list(range(1989, 1999))].median(axis=1); G['typical_2010s'] = A[list(range(2012, 2022))].median(axis=1)
G['summer_1990s'] = SU[list(range(1989, 1999))].median(axis=1); G['summer_2010s'] = SU[list(range(2012, 2022))].median(axis=1)
big = G.footprint_ha >= 5; top2 = set(G.index[(G.footprint_ha >= 2000)])
G['chg_since_1975_pct'] = (100 * (G.wet_2013_19 - G.wet_1975_76) / G.wet_1975_76).where(big & (G.wet_1975_76 >= 3)).round(0)
G['chg_since_1994_pct'] = (100 * (G.wet_2013_19 - G.wet_1994_96) / G.wet_1994_96).where(G.wet_1994_96 >= 1).round(0)
def status(r):
    if r['type'] == 'river stretch': return 'river'
    if r.name in top2: return 'large reservoir'
    if r.wet_1994_96 < 0.5 and r.wet_2013_19 >= 1 and (not big[r.name] or r.wet_1975_76 < 0.5): return 'new since mid-1990s'
    if big[r.name] and r.wet_1994_96 >= 3 and (r.wet_1975_76 < 0.5 or (r.wet_1994_96 >= 5 and r.wet_1975_76 < 0.3 * r.wet_1994_96)): return 'built 1977-1994'
    if big[r.name] and r.wet_1975_76 >= 3 and r.wet_2013_19 < 0.5 * r.wet_1975_76 and r.wet_1994_96 < 0.75 * r.wet_1975_76: return 'shrunk by half or more since 1975-76'
    if big[r.name] and r.wet_1975_76 >= 3: return 'present since 1970s'
    return 'small or unclear before 1989'
G['status'] = G.apply(status, axis=1)
cols = ['label', 'name_basis', 'village', 'tehsil', 'type', 'footprint_ha', 'gaz_year', 'status', 'wet_1975_76', 'wet_1975_76_low', 'wet_1975_76_high', 'wet_1994_96', 'wet_2013_19', 'typical_1990s', 'typical_2010s', 'summer_1990s', 'summer_2010s', 'chg_since_1975_pct', 'chg_since_1994_pct', 'lon', 'lat', 'village_code']
out = G[cols].copy()
for k in cols:
    if out[k].dtype == float and k not in ('lon', 'lat'): out[k] = out[k].round(2)
for k in ('label', 'village'): out[k] = out[k].astype(str).str.replace(',', ' ').replace('nan', '')
out.reset_index().to_csv(O + 'water_bodies.csv', index=False)
rows = [(i, y, 'Landsat 30 m (JRC)', A.loc[i, y], ON.loc[i, y], SU.loc[i, y], np.nan, np.nan) for i in G.index for y in yrs]
rows += [(r.id, r.year, 'Landsat MSS 60 m', r.water_ha, np.nan, np.nan, r.low_ha, r.high_ha) for r in MS.itertuples()]
pd.DataFrame(rows, columns=['id', 'year', 'sensor', 'max_water_ha', 'oct_nov_ha', 'summer_ha', 'low_ha', 'high_ha']).sort_values(['id', 'year']).round(2).to_csv(O + 'water_body_year.csv', index=False)
tank = (G['type'] != 'river stretch') & ~G.index.isin(top2)
pan = tank & big & G.wet_1975_76.notna() & G.wet_1994_96.notna() & G.wet_2013_19.notna()
pd.DataFrame([dict(panel_n=int(pan.sum()), wet_1975_76=G.wet_1975_76[pan].sum(), wet_1975_76_low=G.wet_1975_76_low[pan].sum(), wet_1975_76_high=G.wet_1975_76_high[pan].sum(), wet_1994_96=G.wet_1994_96[pan].sum(), wet_2013_19=G.wet_2013_19[pan].sum())]).round(0).to_csv(O + 'tank_panel_summary.csv', index=False)
dy = pd.DataFrame({'year': yrs, 'water_all_ha': [round((pa * (wat[i] & dm)).sum()) for i in range(len(yrs))], 'obs': 1.0})
ft = G.footprint_ha[tank]
def scaled(X):
    X = X.loc[ft.index]; cov = X.notna().mul(ft, axis=0).sum() / ft.sum(); return (X.sum() / cov).where(cov >= 0.6).round(0).values
dy['tanks_ha'] = scaled(A); dy['tanks_summer_ha'] = scaled(SU)
dy['mahi_bajaj_sagar_ha'] = np.nan
rf = BASE + 'data/rain_' + SLUG + '.csv'
dy = dy.merge(pd.read_csv(rf), on='year', how='outer') if os.path.exists(rf) else dy.assign(rain_mm=np.nan)
dy = dy.merge(lc.drop(columns='lc_cover'), on='year', how='outer').sort_values('year'); dy.to_csv(O + 'district_year.csv', index=False)
tot = vd[[k for k in vd.columns if k.endswith('_ha')]].sum(); ar = tot.rec_area_ha; pc = lambda k: round(100 * tot[k] / ar, 1)
pd.DataFrame([dict(year=2011, period='2011', source=f'Census 2011 Village Directory; summed over {len(vd)} villages', reporting_area_ha=round(ar), forest_pct=pc('rec_forest_ha'), pasture_pct=pc('rec_pasture_ha'), culturable_waste_pct=pc('rec_cultwaste_ha'), barren_pct=pc('rec_barren_ha'), non_farm_use_pct=pc('rec_nonag_ha'), fallow_pct=round(100 * (tot.rec_oldfallow_ha + tot.rec_curfallow_ha) / ar, 1), net_sown_pct=pc('rec_netsown_ha'), note='')]).to_csv(O + 'land_records.csv', index=False)
g2 = lambda y: int(lc[lc.year == y].lc_forest_ha.iloc[0])
fm = [('GLC_FCS30D land cover; forest classes', y, g2(y), '30 m Landsat') for y in (1985, 2000, 2021)] + [('Land records; area classed as forest', 2011, round(tot.rec_forest_ha), 'Census Village Directory')]
ff = BASE + 'data/fsi_' + SLUG + '.json'
if os.path.exists(ff): x = json.load(open(ff)); fm = [('Forest Survey of India; ISFR 2021 forest cover', 2021, round(x['forest_km2'] * 100), '23.5 m satellite; canopy 10%+ on 1 ha+'), ('Forest Survey of India; ISFR 2021 scrub', 2021, round(x['scrub_km2'] * 100), '')] + fm
pd.DataFrame(fm, columns=['measure', 'year', 'hectares', 'basis']).to_csv(O + 'forest_measures.csv', index=False)
gg = G.reset_index()[['id', 'label', 'village', 'tehsil', 'status', 'footprint_ha', 'geometry']]; gg = gpd.GeoDataFrame(gg, geometry='geometry', crs=4326); gg['geometry'] = gg.geometry.simplify(0.0001); gg.to_file(O + 'water_bodies_outlines.geojson', driver='GeoJSON')
log('DONE bodies', n, 'villages', len(vm), 'panel', int(pan.sum()), G.wet_1975_76[pan].sum().round(), G.wet_1994_96[pan].sum().round(), G.wet_2013_19[pan].sum().round(), G.status.value_counts().to_dict())
