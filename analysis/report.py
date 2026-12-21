"""One-shot comparison of a patched career against the unpatched baselines. usage: py -3 report.py <slot> [last year]"""
import warnings; warnings.filterwarnings('ignore')
import sys,pandas as pd,numpy as np
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'; slot=int(sys.argv[1]); last=int(sys.argv[2]) if len(sys.argv)>2 else 2028
AB=[0,17,19,21,24,27,50]; BASE={'K1ck unpatched':24783,'replicate unpatched':11279}
A15=['Skill','Awp','Rifle','Pistol','Grenades','Creativity','Clutch','Tactic','Leader','Teamwork','Reaction','Eyesight','Immunity','Strength','Endurance']
def ld(s,y):
    try: return pd.read_csv(G+f'attrs-{s}-{y}-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
    except Exception: return None
runs={**BASE,'THIS RUN':slot}; out=[]
print(f'### Report slot {slot} vs baselines\n')
print('| run | year | players | mean stars | top10 | top50 | top100 | >=4.5 | >=4.0 | >=3.5 | mean age top50 | Leader>=18 | Leader>=19 | players with >=3 twenties |'); print('|'+'---|'*14)
for lab,s in runs.items():
    for y in range(2026,last+1):
        d=ld(s,y)
        if d is None: continue
        n20=(d[[c for c in A15 if c in d.columns]]>=19.95).sum(axis=1); t=d.stars.nlargest(50)
        print(f'| {lab} | {y} | {len(d)} | {d.stars.mean():.2f} | {d.stars.nlargest(10).mean():.2f} | {t.mean():.2f} | {d.stars.nlargest(100).mean():.2f} | {(d.stars>=4.5).sum()} | {(d.stars>=4).sum()} | {(d.stars>=3.5).sum()} | {d.loc[t.index].age.mean():.1f} | {(d.Leader>=18).sum()} | {(d.Leader>=19).sum()} | {(n20>=3).sum()} |')
print('\nstars change per year by age band (<=17 / 17-19 / 19-21 / 21-24 / 24-27 / 27+):')
for lab,s in runs.items():
    for y in range(2026,last):
        a=ld(s,y); b=ld(s,y+1)
        if a is None or b is None: continue
        j=a[['age','stars','potential']].join(b[['stars','potential']],rsuffix='_b',how='inner'); j['d']=j.stars_b-j.stars; j['ab']=pd.cut(j.age,AB)
        print(f'  {lab:20s} {y}->{y+1}: {j.groupby("ab",observed=True).d.mean().round(3).tolist()}  big jumps (>+1.0 star in a year): {(j.d>1.0).sum()}  potential up >0.5: {((j.potential_b-j.potential)>0.5).sum()}')
a=ld(slot,2026); b=ld(slot,last)
if a is not None and b is not None:
    j=a[['nick','stars','potential','age']].join(b[['stars','potential']],rsuffix='_b',how='inner'); e=j[j.stars_b>=4.5]
    print(f'\nTHIS RUN 2026->{last}: players >=4.5 at end {len(e)}; started <3.8: {(e.stars<3.8).sum()}; biggest risers:',[(r.nick,r.stars,r.stars_b) for r in j.assign(dd=j.stars_b-j.stars).sort_values('dd',ascending=False).head(6).itertuples()])
for lab,s in (('THIS RUN',slot),):
    for y in range(2027,last+1):
        d=ld(s,y)
        if d is None: continue
        y2=d[(d.age<=19)&(d.potential>=3.8)]
        print(f'check {y}: players with potential < stars-0.05: {int((d.potential<d.stars-0.05).sum())}; potential>=4.8: {int((d.potential>=4.8).sum())}; Leader>=18: {int((d.Leader>=18).sum())}; Leader mean of IGLs <=30: {d[(d.igl==1)&(d.age<=30)].Leader.mean():.2f}; aim attrs (Reaction) mean age 29-33: {d[(d.age>=29)&(d.age<33)&(d.stars>3)].Reaction.mean():.1f}')
