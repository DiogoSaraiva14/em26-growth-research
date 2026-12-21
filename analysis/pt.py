import pandas as pd,numpy as np
E='../export/'
ps=pd.read_csv(E+'players_snap.csv',usecols=['snapshot','nick','born','club','age','skill','tactic','leader','teamwork','productivity'])
pm=pd.read_csv(E+'player_maps.csv',usecols=['date','map_rec','nick','rounds','kills','deaths','damage'])
mp_=pd.read_csv(E+'maps.csv',usecols=['map_rec','tournament']).drop_duplicates('map_rec')
tr=pd.read_csv(E+'tournaments.csv',usecols=['tournament','f4']).drop_duplicates('tournament').rename(columns={'f4':'tier'})
pm=pm.merge(mp_,on='map_rec',how='left').merge(tr,on='tournament',how='left')
pm['date']=pd.to_datetime(pm['date']); ps['dt']=pd.to_datetime(ps['snapshot'])
D=['2026-09-07','2027-09-22','2028-09-18','2029-09-15']
out=[]
for a,b in zip(D,D[1:]):
    A=ps[ps.snapshot==a].drop_duplicates(['nick','born']).set_index(['nick','born']); B=ps[ps.snapshot==b].drop_duplicates(['nick','born']).set_index(['nick','born'])
    j=A.join(B[['skill','tactic','leader']],rsuffix='_b',how='inner'); j['dskill']=j.skill_b-j.skill; j['dtac']=j.tactic_b-j.tactic
    w=pm[(pm.date>a)&(pm.date<=b)]
    g=w.groupby('nick').agg(maps=('map_rec','size'),rounds=('rounds','sum'),kills=('kills','sum'),deaths=('deaths','sum'),dmg=('damage','sum'),tier=('tier','mean'),top=('tier',lambda s:(s<=1).mean()))
    g['kd']=g.kills/g.deaths.clip(lower=1); g['adr']=g.dmg/g.rounds.clip(lower=1)
    j=j.reset_index().merge(g,left_on='nick',right_index=True,how='left'); j['maps']=j.maps.fillna(0); j['win']=a; out.append(j)
d=pd.concat(out); d=d[d.club.notna()&(d.club!='')]
d.to_csv('../export/player_year_growth.csv',index=False)
d['ageb']=pd.cut(d.age,[14,17,19,21,24,28,40]); d['mb']=pd.cut(d.maps,[-1,0,20,60,120,1000],labels=['0','1-20','21-60','61-120','120+'])
print('rows',len(d)); print('\nmean dskill by age band x maps played'); print(d.pivot_table(index='ageb',columns='mb',values='dskill',aggfunc='mean',observed=True).round(2))
print('\nn'); print(d.pivot_table(index='ageb',columns='mb',values='dskill',aggfunc='size',observed=True))
d['tb']=pd.cut(d.tier,[-1,1,3,4.1],labels=['tier0-1','tier2-3','tier4'])
print('\nmean dskill by age band x avg tournament tier (players with >=20 maps)'); x=d[d.maps>=20]; print(x.pivot_table(index='ageb',columns='tb',values='dskill',aggfunc='mean',observed=True).round(2))
print('\ncorr(dskill, maps) within age bands'); 
for k,s in d.groupby('ageb',observed=True): print(k,round(s.dskill.corr(s.maps),3),'| with productivity',round(s.dskill.corr(s.productivity),3),'| with kd',round(s.dskill.corr(s.kd),3) if s.kd.notna().sum()>30 else '')
print('\nOLS dskill ~ age bands + maps + productivity + skill(level) for age<=24')
import numpy.linalg as la
s=d[(d.age<=24)].dropna(subset=['dskill','maps','productivity','skill','age']); X=np.c_[np.ones(len(s)),s.age,s.maps/100,s.productivity,s.skill]; bt=la.lstsq(X,s.dskill,rcond=None)[0]
print(dict(zip(['c','age','maps/100','productivity','skill'],bt.round(3))),'n',len(s),'R2',round(1-((s.dskill-X@bt)**2).sum()/((s.dskill-s.dskill.mean())**2).sum(),3))
