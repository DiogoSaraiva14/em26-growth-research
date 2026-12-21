import warnings; warnings.filterwarnings('ignore')
import numpy as np,pandas as pd
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
a=pd.read_csv(G+'attrs-24783-2029-01-01.csv',sep=';').drop_duplicates('nick').set_index('nick')
cap=pd.read_csv(G+'growth-leadcap-b305f5fd6d949e1b.tsv',sep='\t',header=None,names=['nick','cap']).drop_duplicates('nick').set_index('nick').cap
a['cap']=a.index.map(cap); a['cap']=a.cap.fillna(a.Leader.clip(lower=12)).clip(lower=a.Leader); P=a[['age','Leader','igl','stars','cap']].dropna()
AB=[0,17,19,21,24,27,50]; sc={'unpatched (K1ck yr2)':[0.128,0.070,0.013,-0.086,-0.129,-0.221],'mixture patch (yr2)':[0.123,0.080,0.043,-0.026,-0.007,-0.240],'strong patch (yr1)':[0.71,0.41,0.29,0.11,0.016,-0.208]}
new=P[P.age<=18]
def run(means,seed,years=10,ment=0.0):
    rng=np.random.default_rng(seed); age=P.age.values.copy(); L=P.Leader.values.copy(); igl=P.igl.values.copy(); cp=P.cap.values.copy(); out=[]
    for y in range(years+1):
        out.append((int((L>=15).sum()),int((L>=18).sum()),int((L>=19).sum())))
        ab=np.clip(np.digitize(age,AB[1:-1],right=True),0,5); dS=np.array(means)[ab]+rng.normal(0,0.35,len(age))
        S=np.clip(rng.beta(2,2,len(age)),0,1); dL=np.where((igl==1)&(age<=27),2.6*dS,0.0)+np.where(age<=30,ment*S*np.clip((cp-L)/4,0,1)*np.where(igl==1,1.0,0.5),0.0)+np.where(age>=31,-1.0,0.0)+np.where(age>=31,0,0)
        L=np.minimum(cp,np.maximum(1,L+dL)); age=age+1
        ret=rng.random(len(age))<np.select([age<29,age<32,age<35],[0.02,0.10,0.35],0.8); k=ret.sum()
        if k:
            s=rng.choice(len(new),size=k); age[ret]=new.age.values[s]; L[ret]=new.Leader.values[s]; igl[ret]=new.igl.values[s]; cp[ret]=new.cap.values[s]
    return np.array(out)
print('leaders (>=15/>=18/>=19) at year 0,3,6,10, unpatched growth, mentoring m (max +m Leader/yr for IGLs <=30 at the best staff):')
for m in (0.0,1.0,1.5,2.0,3.0):
    R=np.median([run(sc['unpatched (K1ck yr2)'],sd,ment=m) for sd in range(40)],axis=0).astype(int); print(f' m={m}:',[tuple(R[i]) for i in (0,3,6,10)])
