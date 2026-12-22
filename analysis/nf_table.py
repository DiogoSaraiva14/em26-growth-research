import pandas as pd,numpy as np
d=pd.read_csv('D:/Games/Esports Manager 2026/BepInEx/emskin/attrs-55890-2026-01-01.csv',sep=';').drop_duplicates('id')
d['phys']=d[['Immunity','Strength','Endurance']].median(axis=1); d['score']=.7*d.phys+.3*d.Productivity; d['a']=d.age.astype(int).clip(16,28)*10+np.where(d.stars<2.5,0,np.where(d.stars<3.5,1,2))
g=d.groupby('a').agg(m=('score','mean'),s=('score','std'),med=('phys','median'))
with open('../plugin-growthv2/growthv2-nf-ages.tsv','w') as f:
    for a,r in g.iterrows(): f.write(f'{a}\t{r.m:.3f}\t{r.s:.3f}\t{r["med"]:.2f}\n')
open('../plugin-growthv2/growthv2-baseids.txt','w',encoding='utf-8').write('\n'.join(map(str,d.id)))
from math import erf,sqrt
rng=np.random.default_rng(0); nf=np.clip([4+14*.5*(1+erf((r.score-g.m[r.a])/g.s[r.a]/sqrt(2)))+rng.uniform(-2,2) for r in d.itertuples()],1,20)
d['nf']=nf
print(len(d),'ids; NF quantiles',np.percentile(nf,[5,25,50,75,95]).round(1),'>=17:',(nf>=17).sum())
print(d[d.nick.isin(['donk','ZywOo','Aleksib','karrigan','apEX','m0NESY'])][['nick','age','phys','Productivity','nf']].to_string(index=False))
print('mean NF by age',d.groupby(d.a%10).nf.mean().round(1).to_dict())
