import sys,glob,re,collections,warnings; warnings.filterwarnings('ignore')
import pandas as pd
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'; O=glob.glob('../backup-run-v08-2031/**/attrs-55890-2028-01-01.csv',recursive=True)[0].rsplit('attrs',1)[0]
Y=int(sys.argv[1])
def ld(p,s,y): return pd.read_csv(p+f'attrs-{s}-{y}-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
base=ld(G,55890,2026)
AT=['Skill','Awp','Rifle','Reaction','Eyesight','Immunity','Strength','Endurance']
for lab,p,s in (('v0.9',G,55890),('v0.8',O,55890),('unpatched',G,24783),('unpatched2',G,11279)):
    try: d=ld(p,s,Y); a=ld(p,s,2026)
    except Exception as e: print(lab,'missing',e); continue
    born=d[~d.index.isin(a.index)]
    j=a.join(d,rsuffix='_b',how='inner')
    print(f'\n== {lab} {Y}: n {len(d)} mean {d.stars.mean():.3f} >=3 {(d.stars>=3).sum()} | newgens {len(born)} >=3.5 {(born.stars>=3.5).sum()} >=4 {(born.stars>=4).sum()} PA>=4 {(born.potential>=4).sum()} PA>=4.5 {(born.potential>=4.5).sum()}')
    for lo,hi in ((0,21),(21,24),(24,27),(27,30),(30,99)):
        k=j[(j.age>=lo)&(j.age<hi)&(j.stars>=2.5)]
        print(f'  start age {lo}-{hi} (>=2.5*, n={len(k)}): stars {(k.stars_b-k.stars).mean():+.2f} '+' '.join(f'{c} {(k[c+"_b"]-k[c]).mean():+.2f}' for c in AT))
    for n in ['donk','ZywOo','m0NESY','kyousuke','Aleksib','karrigan','apEX','gaya','Jorko']:
        x=d[d.nick==n].head(1); y=a[a.nick==n].head(1)
        if len(x) and len(y): print(f'  {n} {y.stars.iloc[0]:.2f}->{x.stars.iloc[0]:.2f} PA {x.potential.iloc[0]:.2f} React {int(y.Reaction.iloc[0])}->{int(x.Reaction.iloc[0])}',end=';')
    print()
L=open('D:/Games/Esports Manager 2026/BepInEx/LogOutput.log',encoding='utf-8',errors='replace').read().splitlines()
P=[m.groups() for l in L if (m:=re.search(r'growthv2: PRIME (\d{4})-\S+ (.+?) \(tier (\d), role (\w+), (\w+), \+([\d,]+) stars, (\d)y',l))]
print('\nprimes',len(P),sorted(collections.Counter((p[0],p[4]) for p in P).items()),'repeat players',sum(v>1 for v in collections.Counter(p[1] for p in P).values()))
print('log warnings/errors',[l for l in L if re.search(r'\[(Error|Warning).*(growthv2|Growth V2)',l)][:5])
