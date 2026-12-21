"""Fast vectorised arc-level population sim. mode 'baseline' = replica of the mod; 'patched' = design rules with parameters theta."""
import numpy as np,pandas as pd,sys,warnings; warnings.filterwarnings('ignore')
import arcpop as A0
from arcsim import G
AB=A0.AB; arcs=A0.arcs; pop0=A0.pop0.reset_index(drop=True)
POOL={ab:{k:g[k].to_numpy(float) for k in ['LogG','Tau','D','Sl','TF','A','Room','Bs','Q','Shift','Job','Shape']} for ab,g in arcs.groupby('ab')}
SP=np.zeros((6,4,4))
for ab in range(6):
    for sb in range(4):
        p=A0.shape_p.get((ab,sb)); 
        if p is None:
            c=[A0.shape_p[k] for k in A0.shape_p if k[0]==ab]; p=np.mean(c,axis=0)
        SP[ab,sb]=p
DEFAULT=dict(riser_k=2.5,fader_k=2.5,fader_young=0.35,head_w=1.2,young_lim=24.0,fa_start=26.0,fa_scale=6.0,fa_floor=0.05,old_riser=0.2,sl_young=0.6,A_min=27.0,A_amb=1.5,
             te_base=0.35,te_slope=0.65,cap_pot=0.25,q0=0.45,speed_lg=1.0,age_rate=0.0204,age_rate_old=0.0102,qshift=0.0,young_riser_boost=0.0,prime_riser=0.0,q_gain=0.0,te_prime=0.0,d_mult=1.0,age2_start=31.0,job_lift=0.25,ev_ach=0.5,auto_q0=0.0,q_off=0.152)
def qvec(maps,rel,co,ach,th):
    pt=1-np.exp(-maps/70); ev=1/(1+np.exp(-(rel+1.5)/2.5)); ev=(1-th['ev_ach'])*ev+th['ev_ach']*(1-np.exp(-ach/2.0)); return 0.45*pt+0.30*co+0.25*ev+th['qshift']
def draw(age,st,pot,maps,rel,co,det,amb,mode,th,rng,Qover=None,ach=None,qbar=None,qshift_live=0.0):
    n=len(age); ab=np.minimum(np.digitize(age,[17,19,21,24,27],right=True),5); sb=np.digitize(st,[1.5,2.5,3.5])
    p=SP[ab,sb].copy(); out={k:np.empty(n) for k in POOL[0]}
    for a in range(6):
        m=ab==a; k=m.sum()
        if k:
            idx=rng.integers(len(POOL[a]['LogG']),size=k)
            for key in out: out[key][m]=POOL[a][key][idx]
    speed=np.ones(n)
    if mode=='patched':
        pt=1-np.exp(-maps/70); ev=1/(1+np.exp(-(rel+1.5)/2.5)); ev=(1-th['ev_ach'])*ev+th['ev_ach']*(1-np.exp(-ach/2.0)) if ach is not None else ev; q=0.45*pt+0.30*co+0.25*ev
        if Qover is not None: q=Qover(q,pt,co,ev)
        q=q+th['qshift']+qshift_live; q0=(qbar-th['q_off']) if (th['auto_q0'] and qbar is not None) else th['q0']
        speed=0.75+0.5*(0.6*det+0.4*amb); head=np.maximum(0,pot-st)
        young=age<=th['young_lim']
        wy=np.stack([p[:,0],p[:,1]*np.exp(th['riser_k']*(q-q0))*(1+th['head_w']*head)*(1+th['young_riser_boost']*(age<=19))+th['prime_riser']*(q>th['q0'])*head,p[:,2]*np.exp(-th['fader_k']*(q-q0))*th['fader_young'],p[:,3]],1)
        fa=np.clip((age-th['fa_start'])/th['fa_scale'],th['fa_floor'],0.9)
        wo=np.stack([p[:,0]*(1-fa)*0.5+0.02,p[:,1]*th['old_riser'],fa*np.exp(-1.5*(q-q0))+0.02,p[:,3]*th['old_riser']],1)
        p=np.where(young[:,None],wy,wo)
        out['Sl']=out['Sl']*np.where(young,th['sl_young'],1.0); out['A']=np.maximum(out['A'],th['A_min']+th['A_amb']*(amb-0.5)); out['LogG']=out['LogG']+th['speed_lg']*np.log(speed)+th['q_gain']*(q-q0)
        out['Q']=np.clip((q-q0)/0.25,-1,1)
    p=p/p.sum(1,keepdims=True); u=rng.random(n)[:,None]; out['Shape']=(u>np.cumsum(p,1)).sum(1).clip(0,3).astype(float)
    if mode=='patched': out['D']=np.where(out['Shape']==1,out['D']*th['d_mult'],out['D'])
    return out,speed
def own(o,Te,t,age,th,mode):
    G_=np.exp(o['LogG']+0.12*o['Q']); tau=o['Tau']/(1+0.1*o['Q'])
    rise=np.where(np.isin(o['Shape'],[1,3]),G_*(1-np.exp(-Te/tau)),0.0)
    slide=np.where(o['Shape']==2,np.minimum(2,-o['Sl']*np.minimum(t,o['TF'])+np.minimum(np.maximum(0,o['Job']),th['job_lift']*t)),0.0)
    a_=age-o['Shift']; r=th['age_rate'] if mode=='patched' else 0.0204; r2=th['age_rate_old'] if mode=='patched' else 0.0102
    return rise+slide-(r*np.clip(a_-o['A'],0,t)+r2*np.clip(a_-(th['age2_start'] if mode=='patched' else 31.0),0,t))
def sim(mode,th=None,years=8,seed=0,Qover=None,popmod=None,ret_pop=False):
    th={**DEFAULT,**(th or {})}; rng=np.random.default_rng(seed)
    P=pop0 if popmod is None else popmod(pop0.copy())
    age=P.age.to_numpy(float).copy(); st=P.stars.to_numpy(float).copy(); pot=P.potential.to_numpy(float).copy(); maps=P.maps.to_numpy(float).copy(); rel=P.rel.to_numpy(float).copy(); co=P.co.to_numpy(float).copy(); det=P.det.to_numpy(float).copy(); amb=P.amb.to_numpy(float).copy(); ach=(P.achtop.to_numpy(float)+0.5*P.ach.to_numpy(float)).copy()
    N=len(age); arc=None; t=np.zeros(N); Te=np.zeros(N); walk=np.zeros(N); prev=np.zeros(N); need=np.ones(N,bool); speed=np.ones(N)
    newg=np.where(P.age.to_numpy()<=18)[0]; rows=[]
    for y in range(years+1):
        top=np.argsort(-st)[:50]; r=dict(year=y,mean_st=st.mean(),top50=st[top].mean(),top50_age=age[top].mean(),mean_age=age.mean(),n=len(st))
        if y==years: rows.append(r); break
        if arc is None: arc={k:np.zeros(N) for k in POOL[0]}
        idx=np.where(need)[0]
        if len(idx):
            o,sp=draw(age[idx],st[idx],pot[idx],maps[idx],rel[idx],co[idx],det[idx],amb[idx],mode,th,rng,Qover,ach[idx],float(qvec(maps,rel,co,ach,th).mean()+th.get('_qdrift',0.0)),th.get('_qdrift',0.0))
            for k in arc: arc[k][idx]=o[k]
            speed[idx]=sp; t[idx]=0; Te[idx]=0; walk[idx]=0; prev[idx]=0
            if y==0:   # start mid-arc so chapters are staggered
                t[idx]=np.floor(rng.random(len(idx))*arc['D'][idx]); rate=0.5*(0.25+0.75*np.minimum(1,maps[idx]/100)) if mode=='baseline' else (th['te_base']+th['te_slope']*(1-np.exp(-maps[idx]/70)))
                Te[idx]=t[idx]*rate; sub={k:v[idx] for k,v in arc.items()}; prev[idx]=own(sub,Te[idx],t[idx],age[idx],th,mode)
        t=t+1
        if mode=='baseline': Te=Te+0.5*(0.25+0.75*np.minimum(1,maps/100))
        else: Te=Te+(th['te_base']+th['te_slope']*(1-np.exp(-maps/70)))*(0.85+0.3*speed)*(1+th['te_prime']*((age>19)&(age<=25)))
        walk=walk+arc['Bs']*rng.normal(size=N)
        val=own(arc,Te,t,age+1,th,mode)+walk; d=val-prev
        cap=np.maximum(pot+th['cap_pot'],st) if mode=='patched' else np.full(N,5.2)
        new=np.clip(st+d,0.25,np.maximum(cap,st)); dd=new-st
        for lo,hi in zip(AB,AB[1:]):
            m=(age>lo)&(age<=hi); r[f'd_{lo}-{hi}']=dd[m].mean() if m.any() else np.nan
        r['d_all']=dd.mean(); rows.append(r)
        st=new; prev=val; age=age+1; need=t>=arc['D']
        pr=np.select([age<22,age<26,age<29,age<32],[0.01,0.05,0.12,0.22],0.5); gone=rng.random(N)<pr
        k=gone.sum()
        if k:  # replace retirees with newgens cloned from the youngest template, keep arrays aligned
            src=rng.choice(newg,size=k)
            age[gone]=P.age.to_numpy()[src]; st[gone]=P.stars.to_numpy()[src]; pot[gone]=P.potential.to_numpy()[src]
            for a_,col in ((maps,'maps'),(rel,'rel'),(co,'co'),(det,'det'),(amb,'amb'),(ach,'ach')): a_[gone]=P[col].to_numpy()[src]
            need[gone]=True; t[gone]=0; Te[gone]=0; walk[gone]=0; prev[gone]=0
    return pd.DataFrame(rows)
if __name__=='__main__':
    import time; t0=time.time(); b=sim('baseline'); p=sim('patched'); print(round(time.time()-t0,1),'s for 2 sims'); print(b.round(3).to_string()); print(p.round(3).to_string())
