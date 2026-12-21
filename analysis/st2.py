import pandas as pd,numpy as np,numpy.linalg as la
E='../export/'
s=pd.read_csv(E+'staff_snap.csv',low_memory=False); s=s[s.club.notna()&(s.club!='')]
g=pd.read_csv(E+'player_year_growth.csv')
feat={'coach_skill':'skill','coach_tactic':'tactic','coach_creat':'creativity','physio':'physio','fitness':'fitness','psych':'psychology','analysis':'analysis','insight':'insight','playerability':'playerability'}
agg=s.groupby(['snapshot','club']).agg({v:'max' for v in feat.values()}).rename(columns={v:k for k,v in feat.items()}).reset_index()
d=g.drop(columns=['snapshot']).rename(columns={'win':'snapshot'}).merge(agg,on=['snapshot','club'],how='left')
print('players with club staff data:',d.coach_skill.notna().mean().round(2),len(d))
d['staff_all']=d[list(feat)].mean(axis=1)
y=d[(d.age<=24)&d.coach_skill.notna()].copy()
print('\ncorr of dskill with staff attrs (age<=24, with club coach):')
for k in list(feat)+['staff_all']:
    z=y.dropna(subset=[k]); print(f'{k:14s} n={len(z):5d} corr={z.dskill.corr(z[k]):+.3f}  range {z[k].min():.0f}-{z[k].max():.0f}')
cols=['age','maps','skill','coach_skill','coach_tactic','physio','fitness','psych','analysis','playerability']
z=y.dropna(subset=cols); X=np.c_[np.ones(len(z)),z.age,z.maps/100,z.skill,z[cols[3:]]]; b=la.lstsq(X,z.dskill,rcond=None)[0]
r=z.dskill-X@b; print('\nOLS age<=24 n',len(z),'R2',round(1-(r**2).sum()/((z.dskill-z.dskill.mean())**2).sum(),3))
se=np.sqrt(np.diag(la.inv(X.T@X))*(r**2).sum()/(len(z)-X.shape[1]))
for n,bb,ss in zip(['c','age','maps/100','skill']+cols[3:],b,se): print(f'{n:14s} {bb:+.3f}  t={bb/ss:+.1f}')
# top vs bottom staff quartile within age 15-20
q=y[(y.age<=20)].copy(); q['sb']=pd.qcut(q.staff_all,4,labels=False,duplicates='drop')
print('\nage<=20 mean dskill by staff quartile:',q.groupby('sb').dskill.agg(['mean','size']).round(2).to_dict('index'))
q=y[(y.age>20)].copy(); q['sb']=pd.qcut(q.staff_all,4,labels=False,duplicates='drop')
print('age 21-24 by staff quartile:',q.groupby('sb').dskill.agg(['mean','size']).round(2).to_dict('index'))
