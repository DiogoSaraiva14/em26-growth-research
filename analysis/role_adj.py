import warnings; warnings.filterwarnings('ignore')
import numpy as np,pandas as pd
D='../export'; G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
a=pd.read_csv(G+'attrs-24783-2027-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
print(a[['main','second','igl','entry']].apply(lambda c:c.value_counts().head(8).to_dict()).to_string()[:600])
def cls(r):
    if r.igl==1: return 'IGL'
    if r.main=='AWPer': return 'AWPer'
    s=str(r.second)
    if s in('Lurker','Support'): return s
    if r.entry==1: return 'Entry'
    return 'Rifler'
a['role']=a.apply(cls,axis=1)
pm=pd.read_csv(D+'/player_maps.csv',usecols=['date','map_rec','nick','team','rounds','kills','deaths','assists','damage','kast_rounds']); mp=pd.read_csv(D+'/maps.csv',usecols=['map_rec','tournament']).drop_duplicates('map_rec'); tr=pd.read_csv(D+'/tournaments.csv',usecols=['tournament','f4']).drop_duplicates('tournament').rename(columns={'f4':'tier'})
d=pm.merge(mp,on='map_rec').merge(tr,on='tournament'); d=d[d.date<'2028-01-01']
g=d.groupby(['tournament','nick','team']).agg(maps=('map_rec','size'),rounds=('rounds','sum'),k=('kills','sum'),dth=('deaths','sum'),a=('assists','sum'),dmg=('damage','sum'),kast=('kast_rounds','sum'),tier=('tier','first')).reset_index(); g=g[g.maps>=6]
kpr=g.k/g.rounds;dpr=g.dth/g.rounds;apr=g.a/g.rounds;imp=2.13*kpr+0.42*apr-0.41
g['rating']=0.0073*100*g.kast/g.rounds+0.3591*kpr-0.5329*dpr+0.2372*imp+0.0032*g.dmg/g.rounds+0.1587
g['role']=g.nick.map(a.role); g=g[g.role.notna()]
# role effect controlling for player skill: rating vs role among players, within tier groups
g['skill']=g.nick.map(a.Skill)
import numpy.linalg as la
X=pd.get_dummies(g.role); X['skill']=g.skill-g.skill.mean(); X['c']=1.0; X=X.drop(columns=['Rifler']); y=g.rating.values
w=la.lstsq(X.values.astype(float),y,rcond=None)[0]; print('role offsets vs Rifler at equal Skill (rating pts):',{c:round(v,3) for c,v in zip(X.columns,w) if c not in('skill','c')},'skill slope',round(w[list(X.columns).index('skill')],4))
print('raw means:',g.groupby('role').rating.agg(['mean','size']).round(3).to_dict('index'))
off={'IGL':-0.031,'Support':-0.042,'AWPer':0.022,'Lurker':0.035,'Rifler':0,'Entry':0.022}
g=g[g.tier<=1]; g['adj']=g.rating-g.role.map(off).fillna(0)
for lab,col in (('raw','rating'),('role-adjusted','adj')):
    q=g[g[col]>=1.23]; print(f'{lab}: elite events >=1.23 by role (share of qualifying vs share of all):',{r:(round((q.role==r).mean(),2),round((g.role==r).mean(),2)) for r in ('IGL','Support','Lurker','AWPer','Entry','Rifler')})
st=g.groupby('role').rating.agg(['mean','std']); print(st.round(3).to_dict('index'))
m0,s0=g.rating.mean(),g.rating.std(); g['z']=m0+(g.rating-g.role.map(st['mean']))/g.role.map(st['std'])*s0
q=g[g.z>=1.23]; print('z-adjusted shares:',{r:(round((q.role==r).mean(),2),round((g.role==r).mean(),2)) for r in ('IGL','Support','Lurker','AWPer','Entry','Rifler')}, 'n',len(q),'vs raw',(g.rating>=1.23).sum())
