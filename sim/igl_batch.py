import sys,time,json,statistics as st,multiprocessing as mp,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import igl_core
VARIANTS={'V0 hard gate (v5 math)':{},'V1 soft gate':{'gate':'soft'},'V2 soft + self-teaching':{'gate':'soft','selfteach':True},'V3 soft + self-teaching + Tactic growth':{'gate':'soft','selfteach':True,'tactic':True}}
def work(a):
    wid,deadline,names=a; out=[]; k=0
    while time.time()<deadline:
        name=names[(wid+k)%len(names)] if len(names)>1 else names[0]
        out.append((name,igl_core.run(wid*100000+k,VARIANTS[name]))); k+=1
    return out
if __name__=='__main__':
    mode,secs,workers=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); deadline=time.time()+secs
    names=['V0 hard gate (v5 math)'] if mode=='A' else list(VARIANTS)
    with mp.Pool(workers) as pool: parts=pool.map(work,[(w,deadline,names) for w in range(workers)])
    runs=[r for p in parts for r in p]
    json.dump(runs,open(f'batch_{mode}.json','w'))
    by={}
    for n,r in runs: by.setdefault(n,[]).append(r)
    for n,rs in by.items():
        print(f"\n{n}: {len(rs)} runs x 30 years")
        e=[r[y]['l18'] for r in rs for y in range(5,31)]; s=sorted(e); N=len(s)
        print(f"  exceptional (L>=18) yrs 5-30: p5 {s[N//20]}  p25 {s[N//4]}  median {st.median(e)}  p75 {s[3*N//4]}  p95 {s[19*N//20]}  max {s[-1]} | years with 0: {sum(x==0 for x in e)/N:.1%}, <3: {sum(x<3 for x in e)/N:.1%}")
        print(f"  runs that never hit 0 in yrs 5-30: {sum(all(r[y]['l18']>0 for y in range(5,31)) for r in rs)/len(rs):.0%}; end (yr30) L>=15 median {st.median(r[30]['l15'] for r in rs)}, L>=17 median {st.median(r[30]['l17'] for r in rs)}")
        print('  weak-club active IGLs  year: meanLeader meanTactic share L>=12 avg(L-L0)')
        for y in (0,5,10,20,30): print(f"    {y:2d}: {st.mean(r[y]['wL'] for r in rs):5.2f} {st.mean(r[y]['wT'] for r in rs):5.2f} {st.mean(r[y]['w12'] for r in rs):5.1%} {st.mean(r[y]['wdev'] for r in rs):+.2f}")
