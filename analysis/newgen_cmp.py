import pandas as pd
G='D:/Games/Esports Manager 2026/BepInEx/emskin/'
def ld(s,y): return pd.read_csv(G+f'attrs-{s}-{y}-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
for lab,s,last in (('K1ck unpatched',24783,2030),('replicate',11279,2028),('ours',55890,2030),('ours',55890,2028),('ours',55890,2031)):
    base=ld(s,2026); e=ld(s,last); n=e[~e.index.isin(base.index)].copy()
    first=pd.Series(dtype=float)
    for y in range(2027,last+1):
        d=ld(s,y); x=d[~d.index.isin(base.index)].potential; first=first.combine_first(x)
    rise=n.potential-first.reindex(n.index)
    print(f'{lab:15s} {last}: newgens {len(n)} stars>=3.5 {(n.stars>=3.5).sum()} >=4 {(n.stars>=4).sum()} | PA>=3.5 {(n.potential>=3.5).sum()} >=4 {(n.potential>=4).sum()} >=4.5 {(n.potential>=4.5).sum()} | PA at first sight >=4 {(first>=4).sum()} >=4.5 {(first>=4.5).sum()} | PA rose>0.5: {(rise>0.5).sum()}')
    o=base; j=o[o.age<=19][['potential']].join(e[['potential','stars']],rsuffix='_e',how='inner'); print(f'{"":15s} original U20 (n={len(j)}): PA mean rise {(j.potential_e-j.potential).mean():+.2f}, stars>=4 at end {(j.stars>=4).sum()}')
