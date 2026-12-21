"""Prime ledger variants: tier grouping elite={0,1} mid={2} low={3,4}; window rule year / season / consecutive. usage: prime_sim2.py <export dir>"""
import warnings; warnings.filterwarnings('ignore')
import sys,numpy as np,pandas as pd
D=sys.argv[1]
pm=pd.read_csv(D+'/player_maps.csv',usecols=['date','map_rec','nick','team','rounds','kills','deaths','assists','damage','kast_rounds'])
mp=pd.read_csv(D+'/maps.csv',usecols=['map_rec','tournament']).drop_duplicates('map_rec')
tr=pd.read_csv(D+'/tournaments.csv',usecols=['tournament','name','f4']).drop_duplicates('tournament').rename(columns={'f4':'tier'})
d=pm.merge(mp,on='map_rec',how='left').merge(tr,on='tournament',how='left'); d['dt']=pd.to_datetime(d.date)
g=d.groupby(['tournament','nick','team']).agg(maps=('map_rec','size'),rounds=('rounds','sum'),k=('kills','sum'),dth=('deaths','sum'),a=('assists','sum'),dmg=('damage','sum'),kast=('kast_rounds','sum'),tier=('tier','first'),last=('dt','max')).reset_index()
g=g[g.maps>=6]; kpr=g.k/g.rounds; dpr=g.dth/g.rounds; apr=g.a/g.rounds; imp=2.13*kpr+0.42*apr-0.41
g['rating']=0.0073*100*g.kast/g.rounds+0.3591*kpr-0.5329*dpr+0.2372*imp+0.0032*g.dmg/g.rounds+0.1587
g['grp']=g.tier.map({0:'elite',1:'elite',2:'mid',3:'low',4:'low'}); g['carry']=g.rating-g.groupby(['tournament','team']).rating.transform('mean')
print('events per tier:',g.tier.value_counts().sort_index().to_dict(),'| years',g['last'].dt.year.min(),'-',g['last'].dt.year.max())
for nm in('elite','mid','low'):
    x=g[g.grp==nm]; print(f'  {nm:5s} n {len(x):6d} mean {x.rating.mean():.3f} sd {x.rating.std():.3f} p90 {x.rating.quantile(.9):.3f} p95 {x.rating.quantile(.95):.3f} p99 {x.rating.quantile(.99):.3f}')
def season(t): return t.year if t.month>=8 else t.year-1       # Aug-Jul
def run(thr,win):
    primes=[]; cnt={}; act={}
    q={}; hist={}
    for r in g[g.grp.notna()].sort_values('last').itertuples():
        ok=r.rating>=thr[r.grp] and r.carry>=0.10
        if win=='consec':
            h=hist.setdefault((r.nick,r.grp),[]); h.append((r.last,ok)); h[:]=h[-3:]
            if not(len(h)==3 and all(o for _,o in h) and (h[2][0]-h[0][0]).days<=548): continue
            hist[(r.nick,r.grp)]=[]; ratings=None
        else:
            if not ok: continue
            key=(r.nick,(r.last.year if win=='year' else season(r.last)),r.grp); q.setdefault(key,[]).append(r.rating)
            if len(q[key])<3: continue
            q[key]=[]
        if cnt.get(r.nick,0)>=2: continue
        bon={'elite':.5,'mid':.25,'low':.10}[r.grp]; yrs={'elite':2,'mid':1.5,'low':1}[r.grp]
        a=max([b for (s,e,b) in act.get(r.nick,[]) if s<=r.last<e],default=0)
        if a>=bon: continue
        cnt[r.nick]=cnt.get(r.nick,0)+1; act.setdefault(r.nick,[]).append((r.last,r.last+pd.Timedelta(days=365*yrs),bon)); primes.append((r.last.year,r.grp,r.nick))
    return pd.DataFrame(primes,columns=['year','grp','nick']),cnt
for thr in (dict(elite=1.23,mid=1.30,low=1.36),dict(elite=1.20,mid=1.27,low=1.33)):
    print('\nthresholds',thr)
    for win in('year','season','consec'):
        P,cnt=run(thr,win); t=P.groupby(['year','grp']).size().unstack(fill_value=0)
        print(f'  window={win:7s} primes/yr (elite,mid,low) by year:',{int(y):tuple(int(t.loc[y].get(c,0)) for c in('elite','mid','low')) for y in t.index},'| players',P.nick.nunique(),'| both primes used',sum(1 for v in cnt.values() if v>=2))
print('\n-- mid (tier 2) with fewer events needed')
m=g[(g.grp=='mid')]; 
for thr in (1.25,1.30):
    q=m[(m.rating>=thr)&(m.carry>=0.10)].sort_values('last'); cnt=0; seen=set()
    for nick,x in q.groupby('nick'):
        t=list(x['last'])
        for i in range(1,len(t)):
            if (t[i]-t[i-1]).days<=730: cnt+=1; break
    print(f' mid thr {thr}: players with 2 qualifying Major-level events within 24 months: {cnt}; single qualifying events {len(q)}; mid events total {len(m)}')
print('-- low group thresholds, season window')
for lo in (1.36,1.40,1.44):
    P,c=run(dict(elite=1.23,mid=9,low=lo),'season'); print(f'  low thr {lo}:',P[P.grp=="low"].groupby('year').size().to_dict())
