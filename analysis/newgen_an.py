import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
A=['Skill','Awp','Rifle','Pistol','Grenades','Creativity','Clutch','Tactic','Leader','Teamwork','Reaction','Eyesight','Immunity','Strength','Endurance','Morale','Conflict','Productivity','StressResistance','Loyalty']
def ld(s,y): return pd.read_csv(G+f'attrs-{s}-{y}-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
def prof(d,lab):
    d=d.copy(); d['n20']=(d[A]>=19.5).sum(axis=1); d['n18']=(d[A]>=18).sum(axis=1); d['mean']=d[A].mean(axis=1)
    d['sb']=pd.cut(d.stars,[0,2,3,3.5,4,4.5,5.1])
    print(f'\n== {lab} (n={len(d)}) by stars: n, mean attr, #>=19.5, #>=18, max#20, potential-stars')
    print(d.groupby('sb',observed=True).agg(n=('n20','size'),mean=('mean','mean'),n20=('n20','mean'),n18=('n18','mean'),max20=('n20','max'),pot=('potential','mean')).round(2).to_string())
for s in (24783,11279):
    a=ld(s,2026); prof(a,f'{s} 2026 database')
    for y in (2027,2028):
        b=ld(s,y); new=b[~b.index.isin(a.index)]
        print(f'\n{s} {y}: new ids {len(new)} age mean {new.age.mean():.1f} stars mean {new.stars.mean():.2f} pot mean {new.potential.mean():.2f}; >=3.5* {int((new.stars>=3.5).sum())} pot>=4.5 {int((new.potential>=4.5).sum())}')
        if len(new): prof(new,f'{s} {y} NEWGENS')
b=ld(19055,2028); a=ld(19055,2026); prof(b,'19055 mixture 2028 all')
# stars vs attr fit
a=ld(24783,2026); X=a[A]; print('\ncorr stars~mean(attr)',np.corrcoef(a.stars,X.mean(axis=1))[0,1].round(3), 'corr stars~Skill',np.corrcoef(a.stars,a.Skill)[0,1].round(3))
