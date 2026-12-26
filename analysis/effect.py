"""Is the fewer-events effect real? Same day-1 youth, year by year: py -3 -I analysis/effect.py"""
import pandas as pd, numpy as np
R={f'run{n}':f'run-v0910-130-{n}' for n in range(1,6)}
R['mid']='run-v0910-165-1'; R['normal']='run-v0910-2029-normal-events'; R['0.9.9']='backup-55890-2031-10-26/emskin'
ld=lambda l,y: pd.read_csv(f'{R[l]}/attrs-55890-{y}-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
club=lambda x: x.team.notna()&~x.team.astype(str).str.strip().isin(['','-','nan'])
b=ld('run1',2026); rank=b[club(b)].groupby('team').stars.apply(lambda s:s.nlargest(5).mean()).rank(ascending=False,method='first')
y=b[(b.age<22)&club(b)]; r=y.team.map(rank)
groups={'top 150 clubs':y.index[r<=150],'clubs 151+':y.index[r>150],'clubs 151+, potential >= stars+0.5':y.index[(r>150)&(y.potential>=y.stars+.5)]}
E={(l,a):ld(l,a) for l in R for a in (2026,2027,2028)}
ids_all=None
for a,c in ((2026,2027),(2027,2028)):
    for g,ids in groups.items():
        for k,v in E.items(): pass
        common=ids
        for l in R: common=common.intersection(E[l,a].index).intersection(E[l,c].index)   # same players in every run
        print(f'\n== {a} -> {c}, {g}: {len(common)} players present in all {len(R)}')
        t={}
        for l in R:
            p,q=E[l,a].loc[common],E[l,c].loc[common]; d=q.stars-p.stars
            t[l]={'stars':d.mean(),'% up 0.1+':(d>=.1).mean()*100,'% down 0.1+':(d<=-.1).mean()*100,
                  **{n:(q[n]-p[n]).mean() for n in ('Skill','Tactic','Teamwork','Leader')}}
        t=pd.DataFrame(t); f=t[[f'run{n}' for n in range(1,6)]]
        o=pd.DataFrame({'five mean':f.mean(axis=1),'five min':f.min(axis=1),'five max':f.max(axis=1),'mid':t['mid'],'normal':t.normal,'0.9.9':t['0.9.9']})
        print(o.round(3).to_string())
