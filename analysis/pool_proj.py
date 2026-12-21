import warnings; warnings.filterwarnings('ignore')
import numpy as np,pandas as pd
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
ld=lambda s,y: pd.read_csv(G+f'attrs-{s}-{y}-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
rows=[]
for s,ys in ((24783,(2026,2027,2028,2029)),(11279,(2026,2027))):
    for y in ys[:-1]:
        a=ld(s,y); b=ld(s,y+1); a['gone']=~a.index.isin(b.index); a['ag']=np.floor(a.age).clip(15,40); rows.append(a[['ag','gone']])
r=pd.concat(rows); ret=r.groupby('ag').gone.mean(); print('yearly leave rate by age:',ret.round(2).to_dict())
a=ld(24783,2026); pop=np.zeros(46); 
for ag,c in np.floor(a.age).clip(15,40).value_counts().items(): pop[int(ag)]=c
rate=np.array([ret.get(min(max(i,15),40),0.0) for i in range(46)])
def run(births,years=20,aged=18):
    p=pop.copy(); out=[]
    for y in range(years):
        p=p*(1-rate); p=np.roll(p,1); p[0]=0; p[aged]+=births; out.append(int(p.sum()))
    return out
for b in (420,550,650,800): o=run(b); print(f'births {b}/yr: pool after 1,2,3,5,10,20 y:',[o[i-1] for i in (1,2,3,5,10,20)])
