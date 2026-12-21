import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np,numpy.linalg as la
E='../export/'
attrs='skill awp rifle pistol grenades creativity clutch tactic leader teamwork morale conflict productivity stress loyalty reaction perception immunity strength endurance'.split()
ps=pd.read_csv(E+'players_snap.csv'); ps=ps[ps.club.notna()&(ps.club!='')].drop_duplicates(['snapshot','nick'])
pm=pd.read_csv(E+'player_maps.csv',usecols=['date','map_rec','nick','rounds','kills','deaths','damage','assists','entry_k','entry_d','clutch_att','clutch_won','win'])
pm['date']=pd.to_datetime(pm.date)
snaps=sorted(ps.snapshot.unique()); dts={s:pd.Timestamp(s) for s in snaps}
rows=[]
for a,b in zip(snaps[::2],snaps[2::2]):
    A=ps[ps.snapshot==a].set_index('nick')[attrs]; B=ps[ps.snapshot==b].set_index('nick')[attrs]; M=(A+B)/2
    w=pm[(pm.date>a)&(pm.date<=b)]
    g=w.groupby('nick').agg(maps=('map_rec','size'),rounds=('rounds','sum'),k=('kills','sum'),d=('deaths','sum'),dmg=('damage','sum'),ek=('entry_k','sum'),ed=('entry_d','sum'),ca=('clutch_att','sum'),cw=('clutch_won','sum'),win=('win',lambda s:(s==0).mean()))
    g=g[g.maps>=30]; j=g.join(M,how='inner'); rows.append(j)
d=pd.concat(rows).dropna(subset=attrs); print('player-windows',len(d))
d['kpr']=d.k/d.rounds; d['adr']=d.dmg/d.rounds; d['dpr']=d.d/d.rounds; d['entry']=d.ek/(d.ek+d.ed).clip(lower=1); d['clutchrate']=d.cw/d.ca.clip(lower=1)
d=d.replace([np.inf,-np.inf],np.nan).dropna(); Z=(d[attrs]-d[attrs].mean())/d[attrs].std()
for tgt in ['kpr','adr','dpr','entry','clutchrate','win']:
    X=np.c_[np.ones(len(d)),Z]; y=d[tgt].values; b=la.lstsq(X,y,rcond=None)[0]; r=y-X@b; R2=1-(r**2).sum()/((y-y.mean())**2).sum()
    se=np.sqrt(np.diag(la.inv(X.T@X))*(r**2).sum()/(len(d)-X.shape[1])); t=b/se
    top=sorted([(abs(t[i+1]),attrs[i],b[i+1]/y.std()) for i in range(len(attrs))],reverse=True)[:8]
    print(f'\n{tgt}: R2={R2:.2f}  standardized effect (per 1 SD of attribute, in SDs of outcome), top by |t|:')
    print('  '+'  '.join(f'{n} {e:+.2f}(t={tt:.0f})' for tt,n,e in top))
# skill alone vs full model
for tgt in ['kpr','adr']:
    c=d[tgt].corr(d.skill); print(f'{tgt}: corr with Skill alone r={c:.2f} (R2 {c*c:.2f})')
