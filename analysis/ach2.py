import warnings; warnings.filterwarnings('ignore')
import numpy as np,pandas as pd,numpy.linalg as la
E='../export/'
T=pd.read_csv(E+'team_tournament_results.csv'); T['date']=pd.to_datetime(T.date)
ps=pd.read_csv(E+'players_snap.csv',usecols=['snapshot','nick','club','age','skill','productivity']); ps=ps[ps.club.notna()&(ps.club!='')].drop_duplicates(['snapshot','nick'])
g=pd.read_csv(E+'player_year_growth2.csv',usecols=['nick','win','maps','rel','dskill']).drop_duplicates(['nick','win'])
rows=[]
for a in g.win.unique():
    b=sorted(ps.snapshot.unique()); b=[x for x in b if 330<=(pd.Timestamp(x)-pd.Timestamp(a)).days<=400][0]
    w=T[(T.date>a)&(T.date<=b)]; ach=w.groupby('team').ach.sum().rename('ach'); best=w.groupby('team').ach.max().rename('best'); top=w[w.tier<=1].groupby('team').ach.sum().rename('ach_top')
    s=ps[ps.snapshot==a][['nick','club','age','skill','productivity']].merge(g[g.win==a],on='nick').merge(ach,left_on='club',right_index=True,how='left').merge(best,left_on='club',right_index=True,how='left').merge(top,left_on='club',right_index=True,how='left')
    rows.append(s)
d=pd.concat(rows).fillna({'ach':0,'best':0,'ach_top':0}); y=d[(d.age<=24)&(d.maps>=20)].copy()
y['lach']=np.log1p(y.ach*5); y['lbest']=y.best; y['ltop']=np.log1p(y.ach_top*5)
print('n',len(y),' ach: mean %.2f sd %.2f  pct zero %.2f'%(y.ach.mean(),y.ach.std(),(y.ach==0).mean()))
def r2(cols):
    X=np.c_[np.ones(len(y)),y[cols]]; b=la.lstsq(X,y.dskill,rcond=None)[0]; r=y.dskill-X@b; se=np.sqrt(np.diag(la.inv(X.T@X))*(r**2).sum()/(len(y)-X.shape[1]))
    return 1-(r**2).sum()/((y.dskill-y.dskill.mean())**2).sum(),dict(zip(cols,(b/se).round(1)))
for cols in (['age','skill','maps'],['age','skill','maps','rel'],['age','skill','maps','lach'],['age','skill','maps','lbest'],['age','skill','maps','ltop'],['age','skill','maps','rel','lach','ltop']):
    r,t=r2(cols); print(round(r,3),t)
print('corr(rel, lach)',round(y.rel.corr(y.lach),2))
