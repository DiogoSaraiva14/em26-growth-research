import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np,sys
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
AB=[0,17,19,21,24,27,50]; slots={'baseline K1ck (mod today)':24783,'baseline replicate (unpatched, run 2)':11279,'strong patch (run 1, 1 year)':46208,'mixture patch (new)':int(sys.argv[1]) if len(sys.argv)>1 else 19055}
def load(slot,y): return pd.read_csv(G+f'attrs-{slot}-{y}-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
for lab,slot in slots.items():
    print('==',lab,slot)
    prev=None
    for y in (2026,2027,2028):
        try: a=load(slot,y)
        except Exception: continue
        t=a.stars.nlargest(50)
        print(f' {y}: n {len(a)} mean {a.stars.mean():.3f} top10 {a.stars.nlargest(10).mean():.2f} top50 {t.mean():.2f} top100 {a.stars.nlargest(100).mean():.2f} >=4.5 {(a.stars>=4.5).sum()} >=4 {(a.stars>=4).sum()} >=3.5 {(a.stars>=3.5).sum()} age top50 {a.loc[t.index].age.mean():.1f} | mean potential {a.potential.mean():.2f} stars>pot+.05 {(a.stars>a.potential+0.05).mean():.3f}')
        if prev is not None:
            j=prev[['age','stars']].join(a[['stars']],rsuffix='_b',how='inner'); j['d']=j.stars_b-j.stars; j['ab']=pd.cut(j.age,AB)
            print('    dstars by age band:',j.groupby('ab',observed=True).d.mean().round(3).tolist(),' growing share:',j.groupby('ab',observed=True).d.apply(lambda s:(s>0.05).mean()).round(2).tolist(),f' (n {len(j)})')
        prev=a
