import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
A=['Skill','Awp','Rifle','Pistol','Grenades','Creativity','Clutch','Tactic','Leader','Teamwork','Reaction','Eyesight','Immunity','Strength','Endurance','Morale','Conflict','Productivity','StressResistance','Loyalty']
def ld(s,y): return pd.read_csv(G+f'attrs-{s}-{y}-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
def n20max(p): return np.interp(p,[3.5,4.0,4.5,4.8,5.0],[0,1,4,7,10])   # FM-like budget by potential
def cap(d,k=0.4):
    X=d[A].values.copy(); n=n20max(d.potential.values); out=X.copy(); lost=np.zeros(len(d))
    o=np.argsort(-X,axis=1)
    for i in range(len(d)):
        m=int(round(n[i])); 
        for r,j in enumerate(o[i]):
            c=20.0 if r<m else 20-k*(r-m+1)/3   # first non-budget slot capped 19.9..., then softer
            c=min(c,19.4) if r>=m else 20
            if X[i,j]>c: out[i,j]=c
    return out
a=ld(24783,2026); 
# stars~attrs linear fit on 2026 db (stars derived from attrs)
M=np.c_[a[A].values,np.ones(len(a))]; w=np.linalg.lstsq(M,a.stars.values,rcond=None)[0]; print('stars~attrs R2',round(1-((M@w-a.stars)**2).sum()/((a.stars-a.stars.mean())**2).sum(),3))
for lab,d in [('K1ck unpatched 2026 db',a),('K1ck unpatched 2030',ld(24783,2030)),('mixture patch 2028',ld(19055,2028))]:
    o=cap(d); n_before=(d[A].values>=19.5).sum(1); n_after=(o>=19.5).sum(1)
    ds=(np.c_[o,np.ones(len(d))]@w)-(np.c_[d[A].values,np.ones(len(d))]@w)
    hit=n_before>n_after
    print(f'{lab}: players clipped {hit.sum()} ({hit.mean()*100:.1f}%), twenties removed {int((n_before-n_after).sum())}, mean dStars of clipped {ds[hit].mean():.3f}, worst {ds.min():.2f}; >=5 twenties: {int((n_before>=5).sum())}->{int((n_after>=5).sum())}')
    top=d.assign(nb=n_before,na=n_after,ds=ds).sort_values('stars',ascending=False).head(5)[['nick','stars','potential','nb','na','ds']]; print(top.round(2).to_string(index=False))
