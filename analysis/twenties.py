import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
A=['Skill','Awp','Rifle','Pistol','Grenades','Creativity','Clutch','Tactic','Leader','Teamwork','Morale','Conflict','Productivity','StressResistance','Loyalty','Reaction','Eyesight','Immunity','Strength','Endurance']
runs={'baseline K1ck':(24783,(2026,2027,2028,2029,2030)),'unpatched replicate':(11279,(2026,2027,2028)),'strong patch':(46208,(2026,2027)),'mixture patch':(19055,(2026,2027,2028))}
rows=[]
for lab,(slot,ys) in runs.items():
    for y in ys:
        try: d=pd.read_csv(G+f'attrs-{slot}-{y}-01-01.csv',sep=';')
        except Exception: continue
        at=[c for c in A if c in d.columns]; m=d[at]
        n20=(m>=19.95).sum(axis=1); top=d.stars>=3.5
        rows.append(dict(run=lab,year=y,n=len(d),players_with_any_20=round((n20>0).mean()*100,1),mean_20s_per_player=round(n20.mean(),2),total_20s=int((m>=19.95).sum().sum()),players_3plus_20s=int((n20>=3).sum()),players_5plus_20s=int((n20>=5).sum()),max_20s=int(n20.max())))
print(pd.DataFrame(rows).to_string(index=False))
d=pd.read_csv(G+'attrs-19055-2028-01-01.csv',sep=';'); at=[c for c in A if c in d.columns]
print('\nmixture patch 2028: share at 20 by attribute (%):',(d[at]>=19.95).mean().mul(100).round(1).to_dict())
b=pd.read_csv(G+'attrs-24783-2028-01-01.csv',sep=';'); print('baseline 2028 by attribute (%):',(b[at]>=19.95).mean().mul(100).round(1).to_dict())
print('\nmixture 2028 players with >=5 twenties (nick, age, stars, potential, n20, which):')
n20=(d[at]>=19.95).sum(axis=1)
for _,r in d[n20>=5].sort_values('stars',ascending=False).head(12).iterrows(): print(' ',r.nick,round(r.age,1),r.stars,r.potential,int((r[at]>=19.95).sum()),[c for c in at if r[c]>=19.95][:8])
print('hidden-attr 20s share (Morale/Conflict/Productivity/Stress/Loyalty) mixture 2028:',(d[['Morale','Conflict','Productivity','StressResistance','Loyalty']]>=19.95).mean().mul(100).round(1).tolist(),'baseline:',(b[['Morale','Conflict','Productivity','StressResistance','Loyalty']]>=19.95).mean().mul(100).round(1).tolist())
