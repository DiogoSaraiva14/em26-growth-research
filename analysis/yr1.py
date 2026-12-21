import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
AB=[0,17,19,21,24,27,50]
def load(slot,y): return pd.read_csv(G+f'attrs-{slot}-{y}-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
def trans(slot,y):
    a=load(slot,y); b=load(slot,y+1); j=a[['age','stars','potential','Skill','team']].join(b[['stars','potential','Skill']],rsuffix='_b',how='inner'); j['d']=j.stars_b-j.stars; j['ab']=pd.cut(j.age,AB); return a,b,j
for slot,lab in((24783,'baseline K1ck (mod today)'),(46208,'patched career')):
    a,b,j=trans(slot,2026)
    print(f'== {lab}: 2026 -> 2027, players {len(j)}')
    print(' dstars/yr by age band:',j.groupby('ab',observed=True).d.mean().round(3).tolist(),'  share growing:',j.groupby('ab',observed=True).d.apply(lambda s:(s>0.05).mean()).round(2).tolist())
    for nm,d in(('start',a),('end',b)):
        print(f'  {nm}: n {len(d)}  mean stars {d.stars.mean():.3f}  top10 {d.stars.nlargest(10).mean():.2f} top50 {d.stars.nlargest(50).mean():.2f} top100 {d.stars.nlargest(100).mean():.2f}  >=4.5: {(d.stars>=4.5).sum()}  >=4: {(d.stars>=4).sum()} >=3.5: {(d.stars>=3.5).sum()}  mean age top50 {d.loc[d.stars.nlargest(50).index].age.mean():.1f}')
    print('  potential vs stars (age<=21): mean pot %.2f stars %.2f ; gap %.2f'%(j[j.age<=21].potential.mean(),j[j.age<=21].stars.mean(),(j[j.age<=21].potential-j[j.age<=21].stars).mean()), '| stars_b > potential: %.1f%%'%(100*(j.stars_b>j.potential_b+0.05).mean()))
