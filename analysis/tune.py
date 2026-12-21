import numpy as np,pandas as pd,json,sys,time
import arcvec as V
BANDS=['d_0-17','d_17-19','d_19-21','d_21-24','d_24-27','d_27-50']
REAL=np.array([0.112,0.048,-0.010,-0.078,-0.126,-0.210])
TARGET=np.array([0.16,0.10,0.06,0.03,-0.03,-0.18])      # design: growth to ~24, peak 24-26, decline after
def agg(mode,th,seeds):
    rs=[V.sim(mode,th,years=8,seed=s) for s in seeds]; d=pd.concat(rs); body=d[d.year<8]
    return body[BANDS].mean().to_numpy(),pd.concat([r[r.year==8] for r in rs]).mean(),pd.concat([r[r.year==0] for r in rs]).mean()
t0=time.time(); b,b8,b0=agg('baseline',None,range(30)); BIAS=REAL-b
print('baseline sim',b.round(3),'bias',BIAS.round(3),f'({time.time()-t0:.1f}s)')
LO=dict(riser_k=1,fader_k=1,fader_young=.1,head_w=0,young_lim=22,fa_start=24,fa_scale=3,old_riser=0,sl_young=.2,A_min=24,te_base=.2,te_slope=.3,cap_pot=0,age_rate=0,age_rate_old=0,qshift=-.1,young_riser_boost=0,prime_riser=0,q_gain=0,speed_lg=0,te_prime=0,d_mult=1,age2_start=28,job_lift=0.1,ev_ach=0.2)
HI=dict(riser_k=8,fader_k=8,fader_young=1,head_w=3,young_lim=27,fa_start=30,fa_scale=10,old_riser=.6,sl_young=1,A_min=30,te_base=.6,te_slope=2,cap_pot=.5,age_rate=0.08,age_rate_old=0.08,qshift=.15,young_riser_boost=3,prime_riser=1,q_gain=4,speed_lg=6,te_prime=2,d_mult=2.5,age2_start=36,job_lift=0.6,ev_ach=0.8)
def loss(th,seeds=range(4)):
    p,e8,e0=agg('patched',th,seeds); pred=p+BIAS
    L=100*np.sum(np.array([1,1,2,3,3,1.5])*(pred-TARGET)**2)
    L+=40*max(0,abs(e8.top50-e0.top50)-0.12)+20*max(0,abs(e8.mean_st-e0.mean_st)-0.10)+2*max(0,e8.top50_age-26.5)+2*max(0,24-e8.top50_age)
    return L,pred,e8,e0
EFF_T={'pt':0.15,'co':0.09,'ev':0.08,'det':0.05,'amb':0.03}
def effects(th,seeds=range(5)):
    def cf(**kw):
        def m(P):
            for k,v in kw.items(): P[k]=v
            return P
        rs=[V.sim('patched',th,years=5,seed=s,popmod=m) for s in seeds]; d=pd.concat(rs); d=d[d.year<5]
        return d[['d_17-19','d_19-21','d_21-24','d_24-27']].mean().mean()
    return {'pt':cf(maps=200.0)-cf(maps=0.0),'co':cf(co=0.9)-cf(co=0.1),'ev':cf(rel=3.0,achtop=4.0,ach=0.0)-cf(rel=-3.0,achtop=0.0,ach=0.0),'det':cf(det=0.9)-cf(det=0.1),'amb':cf(amb=0.9)-cf(amb=0.1)}
def full_loss(th):
    L,pred,e8,e0=loss(th,range(4)); e=effects(th)
    L+=60*sum((e[k]-EFF_T[k])**2 for k in EFF_T)*10+20*max(0,e['co']-e['pt'])+20*max(0,e['det']-e['co'])+10*max(0,e['amb']-e['det'])
    return L,e
def fl(th): return full_loss(th)[0]
def rnd(rng,center=None,scale=1.0):
    th={}
    for k in LO:
        if center is None: th[k]=rng.uniform(LO[k],HI[k])
        else: th[k]=float(np.clip(center[k]+rng.normal(0,scale*(HI[k]-LO[k])*0.1),LO[k],HI[k]))
    return th
if __name__=='__main__':
    rng=np.random.default_rng(7); best=[]; t0=time.time()
    from multiprocessing import Pool
    pool=Pool(max(1,(__import__('os').cpu_count() or 4)-1))
    cands=[rnd(rng) for _ in range(400)]
    L1=pool.map(fl,cands); sc=sorted([(l,i) for i,l in enumerate(L1)]); print('stage1 best',[round(x[0],2) for x in sc[:5]],f'{time.time()-t0:.0f}s',flush=True)
    cur=cands[sc[0][1]]; curL=sc[0][0]
    for rnd_i in range(12):   # local refinement, shrinking steps
        cs=[rnd(rng,cur,scale=1.0/(1+rnd_i*0.5)) for _ in range(120)]; ls=pool.map(fl,cs); j=int(np.argmin(ls))
        if ls[j]<curL: cur,curL=cs[j],ls[j]
        print('refine',rnd_i,round(curL,3),f'{time.time()-t0:.0f}s',flush=True)
    json.dump(cur,open('../export/theta_v5.json','w'),indent=1)
    print(json.dumps({k:round(v,3) for k,v in cur.items()}))
