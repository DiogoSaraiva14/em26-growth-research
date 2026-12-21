"""Replica of the plugin's prime ledger on an exported career. usage: py -3 prime_sim.py <export dir> [label]"""
import warnings; warnings.filterwarnings('ignore')
import sys,numpy as np,pandas as pd
D=sys.argv[1]; lab=sys.argv[2] if len(sys.argv)>2 else D
pm=pd.read_csv(D+'/player_maps.csv',usecols=['date','map_rec','nick','team','rounds','kills','deaths','assists','damage','kast_rounds'])
mp=pd.read_csv(D+'/maps.csv',usecols=['map_rec','tournament']).drop_duplicates('map_rec')
tr=pd.read_csv(D+'/tournaments.csv',usecols=['tournament','name','f4']).drop_duplicates('tournament').rename(columns={'f4':'tier'})
d=pm.merge(mp,on='map_rec',how='left').merge(tr,on='tournament',how='left'); d['dt']=pd.to_datetime(d.date)
g=d.groupby(['tournament','nick','team']).agg(maps=('map_rec','size'),rounds=('rounds','sum'),k=('kills','sum'),dth=('deaths','sum'),a=('assists','sum'),dmg=('damage','sum'),kast=('kast_rounds','sum'),tier=('tier','first'),last=('dt','max')).reset_index()
g=g[g.maps>=6]; kpr=g.k/g.rounds; dpr=g.dth/g.rounds; apr=g.a/g.rounds; imp=2.13*kpr+0.42*apr-0.41
g['rating']=0.0073*100*g.kast/g.rounds+0.3591*kpr-0.5329*dpr+0.2372*imp+0.0032*g.dmg/g.rounds+0.1587
g['grp']=np.where(g.tier<=2,'elite',np.where(g.tier==3,'t3','t4')); g['carry']=g.rating-g.groupby(['tournament','team']).rating.transform('mean')
print(f'== {lab}: player-events {len(g)}, years {g["last"].dt.year.min()}-{g["last"].dt.year.max()}')
THR0=dict(elite=1.23,t3=1.32,t4=1.36)
for nm in('elite','t3','t4'):
    x=g[g.grp==nm]; print(f'  {nm:5s} events {len(x):6d}  rating mean {x.rating.mean():.3f} sd {x.rating.std():.3f} p90 {x.rating.quantile(.9):.3f} p99 {x.rating.quantile(.99):.3f}   share >= thr: {(x.rating>=THR0[nm]).mean()*100:.1f}%')
THR=dict(elite=1.23,t3=1.32,t4=1.36); BON=dict(elite=0.5,t3=0.25,t4=0.10)
q={}; primes=[]; cnt={}; active={}
for r in g[(g.rating>=g.grp.map(THR))&(g.carry>=0.10)].sort_values('last').itertuples():
    key=(r.nick,r.last.year,r.grp); q.setdefault(key,[]).append(r.rating)
    if len(q[key])<3: continue
    avg=np.mean(q[key]); yrs=(3 if avg>=1.32 else 2 if avg>=1.27 else 1) if r.grp=='elite' else ((2 if avg>=1.38 else 1) if r.grp=='t3' else 1)
    if cnt.get(r.nick,0)>=2: continue
    act=max([b for (s,e,b) in active.get(r.nick,[]) if s<=r.last<e],default=0)
    if act>=BON[r.grp]: continue
    cnt[r.nick]=cnt.get(r.nick,0)+1; active.setdefault(r.nick,[]).append((r.last,r.last+pd.Timedelta(days=365*yrs),BON[r.grp])); primes.append((r.last,r.nick,r.grp,BON[r.grp],yrs,round(avg,2))); q[key]=[]
P=pd.DataFrame(primes,columns=['date','nick','grp','bonus','years','avg']); P['year']=P.date.dt.year
print('  primes granted per year/group:'); print(P.groupby(['year','grp']).size().unstack(fill_value=0).to_string())
print('  distinct players with primes:',P.nick.nunique(),'| players who used both primes:',(pd.Series(cnt)>=2).sum())
for y in sorted(P.year.unique()):
    t=pd.Timestamp(f'{y}-12-31'); n=sum(1 for v in active.values() for (s,e,b) in v if s<=t<e); print(f'  active primes on {y}-12-31: {n}')
P.to_csv(D+'/primes_sim.csv',index=False)
