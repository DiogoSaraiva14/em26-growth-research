import pandas as pd,numpy as np
E='../export/'
s=pd.read_csv(E+'staff_snap.csv',low_memory=False)
print(s.columns.tolist()); print(s[s.snapshot=='2027-09-22'].club.replace('',np.nan).notna().mean(), len(s[s.snapshot=='2027-09-22']))
x=s[(s.snapshot=='2027-09-22')&s.club.notna()&(s.club!='')]
print(x.groupby('club').size().describe())
print(x[['physio','fitness','playerability','evaluation','scouting','psychology','analysis','insight','tactic','skill','leadership']].notna().mean().round(2).to_dict())
print(x.iloc[0].dropna().to_dict())
