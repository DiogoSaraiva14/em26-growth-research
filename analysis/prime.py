import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np
E='../export/'
pm=pd.read_csv(E+'player_maps.csv',usecols=['date','map_rec','nick','team','rounds','kills','deaths','assists','damage','kast_rounds','win'])
mp=pd.read_csv(E+'maps.csv',usecols=['map_rec','tournament']).drop_duplicates('map_rec')
tr=pd.read_csv(E+'tournaments.csv',usecols=['tournament','name','f4','f5']).drop_duplicates('tournament').rename(columns={'f4':'tier','f5':'weight'})
d=pm.merge(mp,on='map_rec',how='left').merge(tr,on='tournament',how='left'); d['year']=d.date.str[:4].astype(int)
g=d.groupby(['year','tournament','nick','team']).agg(maps=('map_rec','size'),rounds=('rounds','sum'),k=('kills','sum'),dth=('deaths','sum'),a=('assists','sum'),dmg=('damage','sum'),kast=('kast_rounds','sum'),tier=('tier','first'),weight=('weight','first')).reset_index()
g=g[g.maps>=6]
kpr=g.k/g.rounds; dpr=g.dth/g.rounds; apr=g.a/g.rounds; imp=2.13*kpr+0.42*apr-0.41
g['rating']=0.0073*100*g.kast/g.rounds+0.3591*kpr-0.5329*dpr+0.2372*imp+0.0032*g.dmg/g.rounds+0.1587
print('rating proxy: mean %.2f sd %.2f p90 %.2f p99 %.2f'%(g.rating.mean(),g.rating.std(),g.rating.quantile(.9),g.rating.quantile(.99)))
big=g[g.tier<=1]; print('tier<=1 player-tournaments',len(big),'| tier0 (majors/top events):',(g.tier==0).sum())
# team-relative: rating minus team mean in same tournament
big['team_mean']=big.groupby(['tournament','team']).rating.transform('mean'); big['carry']=big.rating-big.team_mean
for thr in (1.15,1.2,1.25):
    hits=big[big.rating>=thr].groupby(['year','nick']).tournament.nunique().reset_index(name='n')
    for need in (2,3):
        h=hits[hits.n>=need]; print(f'rating>={thr}, >= {need} separate tier0-1 events in a year: players per year',h.groupby('year').size().to_dict())
    # with carry condition (>= +0.10 above team mean)
    hc=big[(big.rating>=thr)&(big.carry>=0.10)].groupby(['year','nick']).tournament.nunique().reset_index(name='n'); h=hc[hc.n>=3]
    print(f'   + carry >= +0.10 vs team mean, 3 events:',h.groupby('year').size().to_dict())
h=big[(big.rating>=1.2)].groupby(['year','nick']).tournament.nunique().reset_index(name='n'); h=h[h.n>=3]
a=pd.read_csv('D:/Games/Esports Manager 2026/BepInEx/emskin/attrs-24783-2028-01-01.csv',sep=';').drop_duplicates('nick').set_index('nick')
x=h[h.year==2027].join(a[['stars','potential','age']],on='nick'); print('\n2027 triggers (rating>=1.2 in 3+ tier0-1 events): n',len(x),' stars mean %.2f; potential-stars gap mean %.2f'%(x.stars.mean(),(x.potential-x.stars).mean())); print(x.sort_values('stars',ascending=False).head(12).to_string(index=False))
print('\n== carry-condition triggers (rating>=1.2 in 3+ tier0-1 events, >= +0.10 over team mean) by star level, all years')
hc=big[(big.rating>=1.2)&(big.carry>=0.10)].groupby(['year','nick']).tournament.nunique().reset_index(name='n'); hc=hc[hc.n>=3]
res=[]
for y in (2026,2027,2028,2029):
    a=pd.read_csv(f'D:/Games/Esports Manager 2026/BepInEx/emskin/attrs-24783-{y}-01-01.csv',sep=';').drop_duplicates('nick').set_index('nick')
    x=hc[hc.year==y].join(a[['stars','potential','age']],on='nick'); res.append(x)
r=pd.concat(res); r['sb']=pd.cut(r.stars,[0,3,3.5,4,4.5,5.1]); print(r.groupby('sb',observed=True).agg(n=('nick','size'),gap=('potential',lambda s:0)).n.to_dict(),' (stars at Jan-1 of the year; unpatched career)')
print('under 4.0 stars:',(r.stars<4).sum(),'of',len(r),'| under 3.5:',(r.stars<3.5).sum(),'| mean age of <4.0:',round(r[r.stars<4].age.mean(),1))
print(r[r.stars<3.6].sort_values('stars').head(8)[['year','nick','n','stars','potential','age']].to_string(index=False))
