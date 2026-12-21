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

print('\n== trigger counts per year by tier group (>=3 events in the group in one year, rating>=thr, carry>=+0.10, >=6 maps/event)')
g['carry']=g.rating-g.groupby(['tournament','team']).rating.transform('mean')
groups={'elite (tier 0-2)':[0,1,2],'tier 3':[3],'tier 4':[4]}
for nm,ts in groups.items():
    x=g[g.tier.isin(ts)]
    for thr in (1.23,1.30,1.35,1.40,1.45):
        h=x[(x.rating>=thr)&(x.carry>=0.10)].groupby(['year','nick']).tournament.nunique().reset_index(name='n'); h=h[h.n>=3]
        print(f'{nm:18s} thr {thr}: players/yr {h.groupby("year").size().round(0).to_dict()}')
