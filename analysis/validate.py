import numpy as np,pandas as pd,json,sys
import arcvec as V
from tune import BIAS,TARGET,BANDS
th={**V.DEFAULT,**json.load(open('../export/theta_v5.json'))}
S=range(100)
bl=[V.sim('baseline',None,years=8,seed=s) for s in S]; pa=[V.sim('patched',th,years=8,seed=s) for s in S]
def stat(rs,col,sel=lambda d:d): 
    v=np.array([sel(r)[col].mean() for r in rs]); return v.mean(),1.96*v.std()/np.sqrt(len(v))
print('100 seeds x 8 years, real-unit bands (sim + bias correction), 95% CI of the mean')
print('band      baseline        patched         target')
for i,b in enumerate(BANDS):
    mb,cb=stat(bl,b,lambda d:d[d.year<8]); mp,cp=stat(pa,b,lambda d:d[d.year<8]); print(f'{b:9s} {mb+BIAS[i]:+.3f}±{cb:.3f}  {mp+BIAS[i]:+.3f}±{cp:.3f}  {TARGET[i]:+.2f}')
for col in ('top50','top50_age','mean_st','mean_age'):
    for nm,rs in(('baseline',bl),('patched',pa)):
        a=np.array([r[col].iloc[0] for r in rs]); z=np.array([r[col].iloc[-1] for r in rs]); print(f'{col:10s}{nm:9s} start {a.mean():.2f} -> year8 {z.mean():.2f} (sd {z.std():.2f})')
# year-by-year top-50 stability (patched)
print('top50 by year (patched):',pd.concat(pa).groupby('year').top50.mean().round(2).tolist())
print('mean stars by year (patched):',pd.concat(pa).groupby('year').mean_st.mean().round(2).tolist(),' baseline:',pd.concat(bl).groupby('year').mean_st.mean().round(2).tolist())
# segments: academy-age youth (16-19) with high vs low quality inputs; prime 21-25
def seg(mod,label,lo,hi,seeds=range(30)):
    rs=[V.sim('patched',th,years=4,seed=s,popmod=mod) for s in seeds]; d=pd.concat(rs); d=d[d.year<4]
    cols=[c for c in BANDS if lo<=int(c.split('_')[1].split('-')[1])<=hi]; return d[cols].mean().mean()
good=lambda P:(P.__setitem__('maps',150.0),P.__setitem__('co',0.85),P.__setitem__('rel',1.5),P.__setitem__('det',0.8),P.__setitem__('amb',0.8),P)[-1]
poor=lambda P:(P.__setitem__('maps',10.0),P.__setitem__('co',0.15),P.__setitem__('rel',-2.0),P.__setitem__('det',0.2),P.__setitem__('amb',0.2),P)[-1]
for lo,hi,nm in((17,19,'ages 17-19'),(21,24,'ages 19-24'),(27,50,'ages 24+')):
    pass
g=[V.sim('patched',th,years=4,seed=s,popmod=good) for s in range(30)]; p=[V.sim('patched',th,years=4,seed=s,popmod=poor) for s in range(30)]
print('\nbest vs worst conditions (all five inputs), stars/yr by band:')
for b in BANDS:
    print(f'  {b:8s} best {pd.concat(g)[lambda d:d.year<4][b].mean():+.3f}   worst {pd.concat(p)[lambda d:d.year<4][b].mean():+.3f}')
