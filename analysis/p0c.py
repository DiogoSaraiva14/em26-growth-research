import pandas as pd,numpy as np
cols='nick Chap T0 Last Shape Age0 L0 LogG Tau D Sl TF A Room Bs Te Walk Sag Q Shift Job Role NewRole NewSince Called Held Zr JobCh Learned Row2 AimU'.split()
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
d=pd.read_csv(G+'growth-path-24783.tsv',sep='\t',header=None)
print(d.shape,len(cols)); d.columns=cols[:d.shape[1]]
print(d.Shape.value_counts().sort_index().to_dict(),'(0..3 -> steady,riser,fader,late per Report order, unverified)')
d['ab']=pd.cut(d.Age0,[0,17,19,21,24,27,50])
print(d.groupby('ab').apply(lambda g:pd.Series({'n':len(g),**{f'shape{k}':round((g.Shape==k).mean(),2) for k in range(4)},'L0':g.L0.mean(),'LogG':g.LogG.mean(),'Tau':g.Tau.mean(),'Sag':g.Sag.mean()})).round(2).to_string())
print(d[['L0','LogG','Tau','D','Sl','TF','A','Room','Bs','Te','Walk','Sag','Q','Shift']].describe().round(2).T.to_string())
print('\nQ (coach signal, -1..1): share at floor -1:',round((d.Q<=-0.999).mean(),2),' share > -0.5:',round((d.Q>-0.5).mean(),2),' share >0:',round((d.Q>0).mean(),2))
a=pd.read_csv(G+'attrs-24783-2029-01-01.csv',sep=';').drop_duplicates('nick')[['nick','team','rank','play','grow','held','age','Skill','Productivity']]
j=d.merge(a,on='nick'); print('matched',len(j))
s=pd.read_csv('../export/staff_snap.csv',low_memory=False); s=s[(s.snapshot=='2029-09-15')&s.club.notna()&(s.club!='')]
cs=s.groupby('club').agg(cskill=('skill','max'),ctac=('tactic','max'))
j=j.merge(cs,left_on='team',right_index=True,how='left')
print('corr(Q, coach skill)',round(j.Q.corr(j.cskill),3),' corr(Q, coach tactic)',round(j.Q.corr(j.ctac),3),' corr(Q, team rank)',round(j.Q.corr(j['rank']),3),' corr(Q, play)',round(j.Q.corr(j.play),3))
print(j.groupby('play').Q.mean().round(2).to_dict())
print('Shape by play:',j.groupby('play').apply(lambda g:(g.Shape==2).mean()).round(2).to_dict())
print('mean Q by age band:',j.groupby(pd.cut(j.age,[14,19,22,25,28,45]),observed=True).Q.mean().round(2).to_dict())
