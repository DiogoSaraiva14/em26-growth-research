import numpy as np,pandas as pd,json,sys
import arcvec as V
from tune import BIAS,TARGET,BANDS,agg
def cf(th,label,mod,seeds=range(20)):
    """mean stars change/yr for ages 17-27 and all, under a population modification"""
    rs=[V.sim('patched',th,years=6,seed=s,popmod=mod) for s in seeds]; d=pd.concat(rs); d=d[d.year<6]
    return d[['d_17-19','d_19-21','d_21-24','d_24-27']].mean().mean()
def effects(th):
    def setcol(**kw):
        def m(P):
            for k,v in kw.items(): P[k]=v
            return P
        return m
    out={}
    out['playing time (0 vs 200 maps)']=cf(th,'',setcol(maps=200.0))-cf(th,'',setcol(maps=0.0))
    out['coaching (0.9 vs 0.1)']=cf(th,'',setcol(co=0.9))-cf(th,'',setcol(co=0.1))
    out['environment (rel +3 vs -3)']=cf(th,'',setcol(rel=3.0))-cf(th,'',setcol(rel=-3.0))
    out['determination (0.9 vs 0.1)']=cf(th,'',setcol(det=0.9))-cf(th,'',setcol(det=0.1))
    out['ambition (0.9 vs 0.1)']=cf(th,'',setcol(amb=0.9))-cf(th,'',setcol(amb=0.1))
    return out
if __name__=='__main__':
    th={**V.DEFAULT,**json.load(open(sys.argv[1]))} if len(sys.argv)>1 else V.DEFAULT
    p,e8,e0=agg('patched',th,range(40)); pred=p+BIAS
    print('bands (real units):',dict(zip(BANDS,pred.round(3)))); print('targets          :',dict(zip(BANDS,TARGET)))
    print('top50 start/end',round(e0.top50,2),round(e8.top50,2),'age end',round(e8.top50_age,1),'| mean stars',round(e0.mean_st,2),round(e8.mean_st,2))
    for k,v in effects(th).items(): print(f'  {k}: {v:+.3f} stars/yr (ages 17-27)')
