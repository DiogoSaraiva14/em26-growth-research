import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np,numpy.linalg as la
E='../export/'
ps=pd.read_csv(E+'players_snap.csv'); ps=ps[ps.club.notna()&(ps.club!='')].drop_duplicates(['snapshot','nick'])
pm=pd.read_csv(E+'player_maps.csv',usecols=['date','map_rec','nick','team','rounds','kills','deaths','damage','win'])
mp_=pd.read_csv(E+'maps.csv',usecols=['map_rec','tournament']).drop_duplicates('map_rec')
tr=pd.read_csv(E+'tournaments.csv',usecols=['tournament','f4','f5']).drop_duplicates('tournament').rename(columns={'f4':'tier','f5':'weight'})
pm=pm.merge(mp_,on='map_rec',how='left').merge(tr,on='tournament',how='left'); pm['date']=pd.to_datetime(pm.date)
snaps=sorted(ps.snapshot.unique()); dts={s:pd.Timestamp(s) for s in snaps}
pairs=[]
for a in snaps:
    t=[b for b in snaps if 330<=(dts[b]-dts[a]).days<=400]
    if t: pairs.append((a,t[0]))
out=[]
for a,b in pairs[::3]:   # non-overlapping-ish windows
    A=ps[ps.snapshot==a].set_index('nick'); B=ps[ps.snapshot==b].set_index('nick')
    w=pm[(pm.date>a)&(pm.date<=b)].copy()
    w['sk']=w.nick.map(A.skill); w=w.dropna(subset=['sk'])
    tm=w.groupby(['map_rec','team']).sk.mean().rename('team_sk').reset_index()
    w=w.merge(tm,on=['map_rec','team'])
    o=tm.rename(columns={'team':'opp_team','team_sk':'opp_sk'}); o['k']=o.map_rec
    t2=tm.groupby('map_rec').team_sk.agg(['sum','count']); w=w.merge(t2,left_on='map_rec',right_index=True)
    w['opp_sk']=(w['sum']-w.team_sk)  # two teams -> other team's mean
    w=w[w['count']==2]
    g=w.groupby('nick').agg(maps=('map_rec','size'),opp=('opp_sk','mean'),tier=('tier','mean'),wt=('weight','mean'),rounds=('rounds','sum'),k=('kills','sum'),d=('deaths','sum'),dmg=('damage','sum'))
    j=A[['age','skill','productivity','loyalty','stress','tactic','leader','teamwork']].join(B[['skill']],rsuffix='_b',how='inner').join(g,how='left')
    j['dskill']=j.skill_b-j.skill; j['maps']=j.maps.fillna(0); j['win']=a; out.append(j.reset_index())
d=pd.concat(out); d['rel']=d.opp-d.skill
d.to_csv(E+'player_year_growth2.csv',index=False)
print('player-years',len(d),'with >=20 maps',(d.maps>=20).sum())
y=d[(d.age<=24)&(d.maps>=20)].copy()
print('\nage<=24, >=20 maps: corr dskill with: maps %.3f | rel opponent (opp-own skill) %.3f | opp %.3f | tier %.3f | productivity %.3f'%tuple(y.dskill.corr(y[c]) for c in('maps','rel','opp','tier','productivity')))
y['sb']=pd.cut(y.skill,[0,6,9,12,15,21]); y['rb']=pd.qcut(y.rel,3,labels=['weaker opp','similar','stronger opp'])
print('\nmean dskill: own skill band x opposition relative to own skill (age<=24,>=20 maps)'); print(y.pivot_table(index='sb',columns='rb',values='dskill',aggfunc='mean',observed=True).round(2)); print(y.pivot_table(index='sb',columns='rb',values='dskill',aggfunc='size',observed=True))
y['pb']=pd.cut(y.productivity,[0,7,10,13,21]); print('\nmean dskill by productivity band (age<=24,>=20 maps):',y.groupby('pb',observed=True).dskill.mean().round(2).to_dict())
y['pb2']=pd.cut(y.productivity,[0,8,12,21],labels=['low','mid','high']); print('prod x maps band:'); y['mb']=pd.cut(y.maps,[19,60,120,1000],labels=['20-60','61-120','120+']); print(y.pivot_table(index='pb2',columns='mb',values='dskill',aggfunc='mean',observed=True).round(2))
cols=['age','skill','maps','rel','productivity']; z=y.dropna(subset=cols+['dskill'])
X=np.c_[np.ones(len(z)),z.age,z.skill,z.maps/100,z.rel,z.productivity]; b=la.lstsq(X,z.dskill,rcond=None)[0]; r=z.dskill-X@b
se=np.sqrt(np.diag(la.inv(X.T@X))*(r**2).sum()/(len(z)-X.shape[1]))
print('\nOLS n',len(z),'R2',round(1-(r**2).sum()/((z.dskill-z.dskill.mean())**2).sum(),3))
for n,bb,ss in zip(['const','age','skill','maps/100','rel_opp','productivity'],b,se): print(f'  {n:12s}{bb:+.3f} t={bb/ss:+.1f}')
