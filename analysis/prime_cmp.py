"""Live primes vs the offline replica. usage: py -3 prime_cmp.py   (reads BepInEx/LogOutput.log)"""
import re,collections,pandas as pd
L=open('D:/Games/Esports Manager 2026/BepInEx/LogOutput.log',encoding='utf-8',errors='ignore').read().split('\n')
tiers=[l.split('growthv2: ')[1] for l in L if 'ledger sees tier value' in l]; print('tier values seen:',tiers[:12])
hook=[l.split('growthv2: ')[1] for l in L if 'prime ledger hooked' in l or 'ledger' in l and 'not found' in l]; print('hook:',hook[:3])
P=[]
for l in L:
    m=re.search(r'PRIME (\d{4}-\d\d-\d\d) (\S+) \(tier (\d+), role (\w+), (\w+), \+([\d.]+) stars, (\d)y, avg rating ([\d.]+)',l)
    if m: P.append(dict(date=m[1],nick=m[2],tier=int(m[3]),role=m[4],grp=m[5],bonus=float(m[6]),years=int(m[7]),avg=float(m[8])))
d=pd.DataFrame(P); print('primes granted:',len(d))
if len(d):
    d['year']=d.date.str[:4]; d['season']=d.date.apply(lambda s:int(s[:4]) if int(s[5:7])>=8 else int(s[:4])-1)
    print(d.groupby(['season','grp']).size().unstack(fill_value=0).to_string()); print('by tier:',d.tier.value_counts().sort_index().to_dict()); print('role mix:',d.role.value_counts(normalize=True).round(2).to_dict()); print('avg rating by group:',d.groupby('grp').avg.mean().round(2).to_dict()); print('players with 2 primes:',int((d.nick.value_counts()>=2).sum()))
print('\noffline replica (K1ck, season window, thr 1.23/1.25/1.40, elite = tiers 0+1): elite 21-28 a year, tier 2 ~3, tiers 3+4 ~16 (after the first season: first season is low because the ledger starts empty)')
for l in L:
    if 'growthv2:' in l and ('warn' in l.lower() or 'Warning' in l): print(l[:200])
