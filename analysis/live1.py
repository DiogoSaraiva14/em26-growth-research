import warnings; warnings.filterwarnings('ignore')
import numpy as np,pandas as pd
from arcsim import cols,own
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
d=pd.read_csv(G+'growth-path-46208.tsv',sep='\t',header=None); d.columns=cols[:d.shape[1]]
a=pd.read_csv(G+'attrs-46208-2026-01-01.csv',sep=';').drop_duplicates('nick').set_index('nick'); b=pd.read_csv(G+'attrs-46208-2027-01-01.csv',sep=';').drop_duplicates('nick').set_index('nick')
j=d.set_index('nick').join(a[['age','stars','potential']],how='inner').join(b[['stars']],rsuffix='_b',how='inner'); j['t']=(j.Last-j.T0)/365.25
j['act']=j.stars_b-j.stars; j['dP']=[own(r,r.Te,r.t,r.age+r.t)+r.Walk-r.Sag for r in j.itertuples()]
j['ab']=pd.cut(j.age,[0,17,19,21,24,27,50])
print(len(j),'players with arc and both years; mean t %.2f'%j.t.mean())
print(j.groupby('ab',observed=True).agg(n=('act','size'),act=('act','mean'),arc=('dP','mean'),t=('t','mean'),riser=('Shape',lambda s:(s==1).mean()),LogG=('LogG','mean'),Te=('Te','mean')).round(3))
print('corr arc vs actual',round(j.dP.corr(j.act),3),' ratio act/arc per band:',(j.groupby('ab',observed=True).act.mean()/j.groupby('ab',observed=True).dP.mean()).round(2).tolist())
x=j[j.Shape==1]; print('risers: mean act %.3f arc %.3f Te %.2f tau %.2f G %.2f Room %.2f'%(x.act.mean(),x.dP.mean(),x.Te.mean(),x.Tau.mean(),np.exp(x.LogG+0.12*x.Q).mean(),x.Room.mean()))
