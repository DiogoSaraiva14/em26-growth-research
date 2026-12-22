import pandas as pd,re,collections
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
def ld(s,y): return pd.read_csv(G+f'attrs-{s}-{y}-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
for lab,s in (('unpatched',24783),('ours',55890)):
    base=ld(s,2026); e=ld(s,2030); n=e[~e.index.isin(base.index)]; k=n[n.potential>=3.8]
    print(lab,'newgens PA>=3.8 in 2030:',len(k),'mean age',round(k.age.mean(),1),'stars',round(k.stars.mean(),2),'PA',round(k.potential.mean(),2),'gap',round((k.potential-k.stars).mean(),2),'ranked team',(k['rank']>0).sum(),'slot1',(k.slot==1).sum() if 'slot' in k else '')
    print('  Skill/Rifle/Reaction/Tactic/Leader mean',k[['Skill','Rifle','Reaction','Tactic','Leader']].mean().round(1).tolist(), ' maxed: 20s per player',round((k[['Rifle','Awp','Reaction','Eyesight','Grenades','Clutch']]>=19.95).sum(axis=1).mean(),2))
# best players + prime careers
d={y:ld(55890,y) for y in range(2026,2032)}
L=open('D:/Games/Esports Manager 2026/BepInEx/LogOutput.log',encoding='utf-8',errors='replace').read().splitlines()
P=collections.defaultdict(list)
for l in L:
    m=re.search(r'growthv2: PRIME (\d{4})-\S+ (.+?) \(tier \d, role \w+, (\w+), \+([\d,]+) stars, (\d)y, avg rating ([\d,]+)',l)
    if m: y,n,g,b,yr,r=m.groups(); P[n].append(f"{y} {g} +{b[:-1] if b.endswith('0') else b} {yr}y r{r}")
def row(i):
    s=[f'{d[y].stars.get(i,float("nan")):.2f}' for y in d]; x=d[2031].loc[i]
    return f'{x.nick:12s} age {int(x.age)} rank{int(x["rank"])} PA {x.potential:.2f} | '+' '.join(s)+' | '+('; '.join(P.get(x.nick,[])) or '-')
print('\nTOP 20 2031 (stars 2026..2031)')
for i in d[2031].sort_values(['stars','potential'],ascending=False).head(20).index: print(row(i))
# prime vs no prime, same start band
a=d[2026]; e=d[2031]; j=a[['nick','stars','age','potential']].join(e[['stars','potential']],rsuffix='_e',how='inner'); j['p']=j.nick.isin(P)
j=j[(j.age<=28)&(j.stars>=3.5)]; j['band']=pd.cut(j.stars,[3.49,4.0,4.4,5.1])
print('\nstarting >=3.5, age<=28: change to 2031 by prime'); print(j.assign(ds=j.stars_e-j.stars,dp=j.potential_e-j.potential).groupby(['band','p'],observed=True)[['ds','dp','age']].mean().round(2).assign(n=j.groupby(['band','p'],observed=True).size()))
