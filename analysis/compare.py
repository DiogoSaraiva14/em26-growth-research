"""Compare a real run (attrs-<slot>-YYYY-01-01.csv from the game's emskin folder) with the offline sims. Usage: py -3 compare.py [slot] [folder]"""
import sys,pandas as pd,numpy as np
slot=sys.argv[1] if len(sys.argv)>1 else '24783'; G=sys.argv[2] if len(sys.argv)>2 else 'D:/Games/Esports Manager 2026/BepInEx/emskin/'
AB=[0,17,19,21,24,27,50]; fs={}
import glob,re
for f in sorted(glob.glob(G+f'attrs-{slot}-*-01-01.csv')): fs[int(re.search(r'-(\d{4})-01-01',f).group(1))]=pd.read_csv(f,sep=';').drop_duplicates('id').set_index('id')
ys=sorted(fs); rows=[]
for y in ys[:-1]:
    j=fs[y][['age','stars']].join(fs[y+1][['stars']],rsuffix='_b',how='inner'); j['d']=j.stars_b-j.stars; j['ab']=pd.cut(j.age,AB); rows.append(j)
d=pd.concat(rows); real=d.groupby('ab',observed=True).d.mean().round(3)
top=[fs[y].sort_values('stars',ascending=False).head(50) for y in ys]
print('real dstars/yr by age band:',real.to_dict()); print('top-50 stars by year:',[round(t.stars.mean(),2) for t in top],' top-50 age:',[round(t.age.mean(),1) for t in top])
for m in('baseline','patched'):
    try: s=pd.read_csv(f'../export/sim_{m}.csv'); print(m,'sim mean dstars/yr by band:',s[[c for c in s.columns if c.startswith('d_')]].mean().round(3).to_dict())
    except Exception as e: print(m,'-',e)
