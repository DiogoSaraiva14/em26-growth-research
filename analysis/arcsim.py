import numpy as np,pandas as pd
cols='nick Chap T0 Last Shape Age0 L0 LogG Tau D Sl TF A Room Bs Te Walk Sag Q Shift Job Role NewRole NewSince Called Held Zr JobCh Learned Row2 AimU'.split()
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
def own(r,Te,t,age,G_=None,tau=None):
    """stars displacement of an arc: Own() as decompiled (rise/slide/aging); branch merges for shape 0/2 partly inferred."""
    G_=np.exp(r.LogG+0.12*r.Q) if G_ is None else G_; tau=r.Tau/(1+0.1*r.Q) if tau is None else tau
    rise=G_*(1-np.exp(-Te/tau)) if r.Shape in(1,3) else 0.0
    slide=0.0
    if r.Shape==2: slide=min(2,-r.Sl*min(t,r.TF)+min(max(0,r.Job),0.25*t))
    age_=age-r.Shift
    aging=0.0204*(np.clip(age_-r.A,0,t)+0.5*np.clip(age_-31,0,t))
    return rise+slide-aging
if __name__=='__main__':
    d=pd.read_csv(G+'growth-path-24783.tsv',sep='\t',header=None); d.columns=cols
    a=pd.read_csv(G+'attrs-24783-2030-01-01.csv',sep=';').drop_duplicates('nick')[['nick','age','stars','potential']]
    j=d.merge(a,on='nick'); j['t']=(j.Last-j.T0)/365.25
    j['pred']=[own(r,r.Te,r.t,r.age) for r in j.itertuples()]
    j['act']=j.stars-j.L0/4
    print(len(j),'corr pred vs actual stars change since chapter start:',round(j.pred.corr(j.act),3),' mean pred',round(j.pred.mean(),3),' mean act',round(j.act.mean(),3))
    for s in range(4):
        x=j[j.Shape==s]; print('shape',s,len(x),'pred',round(x.pred.mean(),3),'actual',round(x.act.mean(),3),'corr',round(x.pred.corr(x.act),2),'t',round(x.t.mean(),2))
    j['pred2']=j.pred+j.Walk-j.Sag
    print('with Walk-Sag: corr',round(j.pred2.corr(j.act),3),'mean',round(j.pred2.mean(),3))
    for s in range(4):
        x=j[j.Shape==s]; print(' shape',s,'pred2',round(x.pred2.mean(),3),'corr',round(x.pred2.corr(x.act),2))
    import numpy.linalg as la
    X=np.c_[np.ones(len(j)),j.pred,j.Walk,j.Sag]; b=la.lstsq(X,j.act,rcond=None)[0]; print('OLS act ~ pred,walk,sag',b.round(2),'R2',round(1-((j.act-X@b)**2).sum()/((j.act-j.act.mean())**2).sum(),3))
