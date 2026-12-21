exec(open('an.py').read().split("print('== growth")[0])
import numpy as np
res=collections.defaultdict(lambda:collections.defaultdict(list))
for a,b in zip(D,D[1:]):
    cl=collections.defaultdict(list)
    for p in idx[a].values():
        if p[2] and 0 in p[4]: cl[p[2]].append(p[4][0])
    lvl={c:np.mean(sorted(v,reverse=True)[:5]) for c,v in cl.items() if len(v)>=5}
    qs=np.quantile(list(lvl.values()),[.25,.5,.75]); n=len(lvl)
    for k,p in idx[a].items():
        q=idx[b].get(k)
        if not q or p[2] not in lvl or 0 not in p[4] or 0 not in q[4]: continue
        t=int(np.searchsorted(qs,lvl[p[2]]))  # 0 weakest..3 strongest
        ag=int(age(p[3],a)); band='15-17' if ag<=17 else '18-20' if ag<=20 else '21-24' if ag<=24 else '25-28' if ag<=28 else '29+'
        res[band][t].append(q[4][0]-p[4][0])
print('clubs',n,'quartile cutoffs (top5 mean skill)',[round(x,1) for x in qs])
print('mean skill change/yr by age band x club-level quartile (0=weakest..3=strongest), n')
for band in ['15-17','18-20','21-24','25-28','29+']:
    print(band,'  '.join(f'Q{t}: {np.mean(res[band][t]):+.2f} (n={len(res[band][t])})' for t in range(4)))
# within-age control: player skill rel. to club level vs growth (players below club mean grow more?)
print('--- same, growth vs player own skill rank (regression-to-mean check), age 21-24')
rows=[]
for a,b in zip(D,D[1:]):
    for k,p in idx[a].items():
        q=idx[b].get(k)
        if q and p[2] and q[2] and 0 in p[4] and 0 in q[4] and 21<=age(p[3],a)<25: rows.append((p[4][0],q[4][0]-p[4][0]))
r=np.array(rows)
for lo,hi in[(0,6),(6,9),(9,12),(12,15),(15,21)]:
    m=(r[:,0]>=lo)&(r[:,0]<hi); print(f'skill {lo}-{hi}: {r[m,1].mean():+.2f} n={m.sum()}')
