import pandas as pd,numpy as np
E='../export/'
ps=pd.read_csv(E+'players_snap.csv'); ps['dt']=pd.to_datetime(ps.snapshot)
ps=ps[ps.club.notna()&(ps.club!='')].drop_duplicates(['snapshot','nick','born'])
attrs='skill awp rifle pistol grenades creativity clutch tactic leader teamwork morale conflict productivity stress loyalty reaction perception immunity strength endurance'.split()
snaps=sorted(ps.snapshot.unique()); print('snapshots',len(snaps))
# yearly pairs: snapshot i and the one ~365d later
pairs=[]
dts={s:pd.Timestamp(s) for s in snaps}
for a in snaps:
    t=[b for b in snaps if 330<=(dts[b]-dts[a]).days<=400]
    if t: pairs.append((a,t[0]))
print(len(pairs),'yearly pairs')
rows=[]
for a,b in pairs:
    A=ps[ps.snapshot==a].set_index(['nick','born']); B=ps[ps.snapshot==b].set_index(['nick','born'])
    j=A[attrs+['age']].join(B[attrs],rsuffix='_b',how='inner')
    for k in attrs: j['d_'+k]=j[k+'_b']-j[k]
    rows.append(j.reset_index())
d=pd.concat(rows); d['ab']=pd.cut(d.age,[14,17,19,21,24,27,30,34,45])
print('n player-years',len(d))
print('\nmean yearly change by age band, per attribute')
t=d.groupby('ab',observed=True)[['d_'+k for k in attrs]].mean().round(2); t.columns=attrs; print(t.T.to_string())
print('\nSD of yearly change (skill) by age band:',d.groupby('ab',observed=True).d_skill.std().round(2).to_dict())
# timing: monthly deltas by calendar month
ms=[]
for a,b in zip(snaps,snaps[1:]):
    gap=(dts[b]-dts[a]).days
    if 20<=gap<=40:
        A=ps[ps.snapshot==a].set_index(['nick','born']); B=ps[ps.snapshot==b].set_index(['nick','born'])
        j=A[['skill','age']].join(B[['skill']],rsuffix='_b',how='inner'); j=j[j.age<22]
        ms.append((b[:7],round((j.skill_b-j.skill).mean(),3),len(j)))
print('\nmonthly mean skill change (age<22):'); print(ms[:40])
