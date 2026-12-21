import numpy as np,pandas as pd,json,time,sys
import arcvec as V
from tune import BIAS,TARGET,BANDS
th={**V.DEFAULT,**json.load(open('../export/theta_v5.json'))}
out=[]; P=lambda *a: (print(*a,flush=True),out.append(' '.join(str(x) for x in a)))
def bands(mode,t,seeds=range(30),years=8,popmod=None):
    rs=[V.sim(mode,t,years=years,seed=s,popmod=popmod) for s in seeds]; d=pd.concat(rs); b=d[d.year<years]
    return b[BANDS].mean().to_numpy()+BIAS, pd.concat([r[r.year==years] for r in rs]).mean(), pd.concat([r[r.year==0] for r in rs]).mean()
t0=time.time()
P('## 1. long horizon (20 years, 30 seeds): inflation / stability')
rs=[V.sim('patched',th,years=20,seed=s) for s in range(30)]; d=pd.concat(rs).groupby('year')[['mean_st','top50','top50_age','mean_age']].mean().round(2)
P(d.iloc[[0,1,2,4,6,8,10,12,15,18,20]].to_string())
rb=[V.sim('baseline',None,years=20,seed=s) for s in range(30)]; P('baseline 20y mean_st/top50:',pd.concat(rb).groupby('year')[['mean_st','top50']].mean().round(2).iloc[[0,5,10,15,20]].to_dict('list'))
P('\n## 2. parameter sensitivity: each parameter +-25%, change in the 21-24 and 24-27 bands, top50 drift, mean-stars drift')
base,e8,e0=bands('patched',th,range(12),8)
rows=[]
for k in [k for k in th if k not in('age_rate_old',) and abs(th[k])>1e-6]:
    for f in (0.75,1.25):
        t=dict(th); t[k]=th[k]*f; b,e8_,e0_=bands('patched',t,range(12),8); rows.append((k,f,*(b-base)[[0,2,3,4]].round(3),round(e8_.top50-e8.top50,3),round(e8_.mean_st-e8.mean_st,3)))
S=pd.DataFrame(rows,columns=['param','x','d<=17','d19-21','d21-24','d24-27','top50','mean']); S['impact']=S[['d<=17','d19-21','d21-24','d24-27']].abs().sum(axis=1)+S[['top50','mean']].abs().sum(axis=1)
P(S.sort_values('impact',ascending=False).head(14).round(3).to_string(index=False))
P('max |impact| over all:',round(S.impact.max(),3),' (a robust model has no single parameter moving a band by more than ~0.05)')
P('\n## 3. different starting worlds (resampled populations)')
for nm,mod in(('older (+2y)',lambda p:p.assign(age=p.age+2)),('younger (-2y, floor 15)',lambda p:p.assign(age=(p.age-2).clip(lower=15))),('weaker staff (co*0.6)',lambda p:p.assign(co=p.co*0.6)),('strong staff (co 0.9)',lambda p:p.assign(co=0.9))):
    b,e8_,e0_=bands('patched',th,range(10),8,popmod=mod); P(f'{nm:24s} bands',b.round(3).tolist(),f' top50 {e0_.top50:.2f}->{e8_.top50:.2f} mean_st {e0_.mean_st:.2f}->{e8_.mean_st:.2f}')
P('\n## 4. academy scenario: ages 16-19, best staff vs worst staff, tier-2 competition (rel 0, 90 maps/yr), 5 years')
def acad(co,det,amb,maps,rel):
    def m(p):
        p=p[p.age<=19].copy(); p['co']=co; p['det']=det; p['amb']=amb; p['maps']=maps; p['rel']=rel; p['ach']=0.2; p['achtop']=0.0; return p
    return m
for nm,args in(('best staff, plays a lot',(0.95,0.7,0.7,120,0.0)),('best staff, benched',(0.95,0.7,0.7,5,0.0)),('worst staff, plays a lot',(0.1,0.7,0.7,120,0.0)),('avg staff, low determination',(0.5,0.15,0.5,90,0.0))):
    rs=[V.sim('patched',th,years=3,seed=s,popmod=acad(*args)) for s in range(40)]; d=pd.concat(rs); P(f'  {nm:30s} stars/yr age<=19 {d[d.year<3]["d_0-17"].mean():+.3f}/{d[d.year<3]["d_17-19"].mean():+.3f}   mean stars after 3y {d[d.year==3].mean_st.mean():.2f}')
P('\n## 5. baseline (mod today) in the same academy scenarios, for contrast')
for nm,args in(('best staff, plays a lot',(0.95,0.7,0.7,120,0.0)),('worst staff, plays a lot',(0.1,0.7,0.7,120,0.0))):
    rs=[V.sim('baseline',None,years=3,seed=s,popmod=acad(*args)) for s in range(40)]; d=pd.concat(rs); P(f'  {nm:30s} stars/yr age<=19 {d[d.year<3]["d_0-17"].mean():+.3f}/{d[d.year<3]["d_17-19"].mean():+.3f}   mean stars after 3y {d[d.year==3].mean_st.mean():.2f}')
P(f'\ntotal {time.time()-t0:.0f}s')
open('../export/robustness_report.txt','w').write('\n'.join(out))
