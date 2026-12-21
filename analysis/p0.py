import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
fs={y:pd.read_csv(G+f'attrs-24783-{y}-01-01.csv',sep=';') for y in range(2026,2031)}
a=fs[2028]; print(a.shape); print(a.columns.tolist()[:20]); print(a[['nick','age','team','play','grow','held','stars','potential','Skill']].head(8).to_string())
print(a[['play','grow','held','stars','potential','Skill']].describe().round(2).to_string())
print('\nSkill vs potential by age (2028):')
a['ab']=pd.cut(a.age,[14,17,19,21,23,25,28,32,45])
print(a.groupby('ab').agg(n=('Skill','size'),skill=('Skill','mean'),pot=('potential','mean'),stars=('stars','mean'),play=('play','mean'),grow=('grow','mean'),held=('held','mean')).round(2))
