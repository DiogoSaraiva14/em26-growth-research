import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
fs={y:pd.read_csv(G+f'attrs-24783-{y}-01-01.csv',sep=';') for y in range(2026,2031)}
rows=[]
for y in range(2026,2030):
    A=fs[y].drop_duplicates('id').set_index('id'); B=fs[y+1].drop_duplicates('id').set_index('id')
    j=A[['age','team','rank','play','grow','held','stars','potential','Skill','Productivity']].join(B[['stars','potential','Skill']],rsuffix='_b',how='inner')
    j['dstars']=j.stars_b-j.stars; j['dpot']=j.potential_b-j.potential; j['dskill']=j.Skill_b-j.Skill; j['gap']=j.potential-j.stars; j['yr']=y; rows.append(j)
d=pd.concat(rows); d['ab']=pd.cut(d.age,[14,17,19,21,23,25,28,32,45])
print('n',len(d)); print(d.groupby('ab').agg(n=('dstars','size'),dstars=('dstars','mean'),dpot=('dpot','mean'),gap=('gap','mean'),dskill=('dskill','mean')).round(3))
print('\nshare of players whose potential fell >0.1 / rose >0.1 in a year:'); print(d.groupby('ab').apply(lambda g: pd.Series({'pot_down':(g.dpot<-0.1).mean(),'pot_up':(g.dpot>0.1).mean()})).round(2))
print('\nBy play (1=full..5=none?) age 19-25: dstars,dpot,dskill'); x=d[(d.age>=19)&(d.age<25)]; print(x.groupby('play').agg(n=('dstars','size'),dstars=('dstars','mean'),dpot=('dpot','mean'),dskill=('dskill','mean')).round(3))
print('\nBy grow category:'); print(x.groupby('grow').agg(n=('dstars','size'),dstars=('dstars','mean'),dpot=('dpot','mean'),dskill=('dskill','mean')).round(3))
print('\nstars gap (pot-stars) vs dstars, age 19-25, by gap band:'); x['gb']=pd.cut(x.gap,[-9,0.2,0.5,1,2,5]); print(x.groupby('gb').agg(n=('dstars','size'),dstars=('dstars','mean'),dpot=('dpot','mean')).round(3))
print(fs[2028].grow.value_counts().sort_index().to_dict(), fs[2028].play.value_counts().sort_index().to_dict())
