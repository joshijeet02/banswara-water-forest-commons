import json, requests, os, sys
from concurrent.futures import ThreadPoolExecutor
items={x['id']:x for x in json.load(open('/home/claude/bw/data/mss_items.json'))}
want="""LM01_L1TP_158044_19721115_02_T2 LM01_L1TP_158044_19721221_02_T2 LM01_L1TP_159044_19721116_02_T2 LM01_L1TP_158044_19720922_02_T2
LM02_L1TP_158044_19751022_02_T2 LM02_L1TP_158044_19751109_02_T2 LM02_L1TP_158044_19751127_02_T2 LM02_L1TP_159044_19751110_02_T2
LM02_L1TP_158044_19761016_02_T2 LM02_L1TP_158044_19761103_02_T2 LM02_L1TP_159044_19761104_02_T2 LM02_L1TP_158044_19761227_02_T2
LM03_L1TP_158044_19801127_02_T2 LM03_L1TP_158044_19801215_02_T2 LM03_L1TP_159044_19801128_02_T2 LM03_L1TP_159044_19801216_02_T2
LM05_L1TP_148044_19871027_02_T2 LM05_L1TP_148043_19871027_02_T2 LM05_L1TP_148044_19871214_02_T2 LM05_L1TP_148043_19871214_02_T2
LM05_L1TP_148044_19890322_02_T2 LM05_L1TP_148043_19890322_02_T2""".split()
jobs=[(i,a) for i in want for a in ('green','red','nir08','nir09','qa_pixel','mtl.json')]
def get(j):
    i,a=j; href=items[i]['assets'][a]['href']; out=f"/home/claude/bw/dl/mss/{i}_{a.replace('.json','')}"+('.json' if a.endswith('json') else '.tif')
    if os.path.exists(out) and os.path.getsize(out)>1000: return out,'cached'
    for t in range(3):
        try:
            s=requests.get('https://planetarycomputer.microsoft.com/api/sas/v1/sign',params={'href':href},timeout=60).json()['href']
            r=requests.get(s,timeout=300); r.raise_for_status(); open(out,'wb').write(r.content); return out,len(r.content)
        except Exception as e: err=e
    return out,f'FAIL {err}'
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(get,jobs):
        if 'nir09' in r[0] or 'FAIL' in str(r[1]): print(r,flush=True)
