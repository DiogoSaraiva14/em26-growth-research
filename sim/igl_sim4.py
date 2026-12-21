"""Leader supply v4 - full proposal. Start population = real save (slot 44260).
Fixes: (1) mentoring to age 36 (half speed after 30), M = 0.7*coachLead + 0.3*analyst Insight, mentored cap 17;
(2) experience growth for natural leaders who call (+0.5/yr, cap min(20,L0+3), age 24-36);
(3) IGLs retire 4 years later; (4) retired IGLs (L>=15, 50%) become coaches carrying their Leader; coaches stay ~12 years;
(5) natural-leader tail steered to a target of exceptional (L>=18) players; (6) Tactic no longer decays after 30.
ASSUMED: retirement chance 5%+7%/yr from 29; highest-Leader player on a club is its active IGL; newgens join random clubs."""
import pickle,sys,random,struct,datetime,statistics as st,collections
sys.stdout.reconfigure(encoding='utf-8')
v=pickle.load(open('slot.pkl','rb')); P=v[9]; S=v[21]
def at(r):
    for x in r:
        if isinstance(x,list) and x and isinstance(x[0],dict): return {k:q[0][0] for k,q in x[0].items()}
def born(r):
    x=r[10]
    if isinstance(x,tuple) and x[0]=='ext' and len(x[1])==5 and x[1][0]==0xff:
        return datetime.datetime.fromtimestamp(struct.unpack('>I',x[1][1:])[0],datetime.timezone.utc).year+0.5
pl=[]
for r in P:
    a=at(r); b=born(r)
    if a and b and isinstance(r[6],str): pl.append(dict(club=r[6],age=2027.5-b,L=a[8],L0=a[8],T=a[7],sk=a[0],nat=a[8]>=15))
coachT=sorted(a[7] for a in (at(r) for r in S) if a and 0 in a and 7 in a and 26 not in a)
insight=sorted(a[27] for a in (at(r) for r in S) if a and 27 in a)
YP=[p for p in pl if p['age']<19]; base=[p['L'] for p in YP if p['L']<15]; YT=[p['T'] for p in YP]; YS=[p['sk'] for p in YP]
clubs=collections.defaultdict(list)
for i,p in enumerate(pl): clubs[p['club']].append(i)
TAIL=[15,16,17,18,19,20]; TW=[0.34,0.26,0.18,0.12,0.07,0.03]
def retire_p(age,L,shift):
    a=age-(shift if L>=15 else 0)
    return 0 if a<29 else min(1,0.05+0.07*(a-29))
def run(seed,fixes,target=6,years=30):
    rng=random.Random(seed); pop=[dict(p) for p in pl]; q=0.002 if fixes else 0.0
    cs={c:st.mean(pop[i]['sk'] for i in ix) for c,ix in clubs.items() if c}; order=sorted(cs,key=cs.get); cq={c:k/(len(order)-1) for k,c in enumerate(order)}
    def newcoach(c):
        qq=min(1,max(0,rng.random()*0.2+cq[c]*0.8)); T=coachT[int(qq*(len(coachT)-1))]
        return dict(T=T,lead=T,ins=insight[int(rng.random()*(len(insight)-1))],ex=False)
    C={c:newcoach(c) for c in cq}; MK=list(C); res=[]
    for y in range(years+1):
        if y>0:
            by=collections.defaultdict(list)
            for i,p in enumerate(pop): by[p['club']].append(i)
            for c,ix in by.items():
                if c not in C: continue
                if rng.random()<(0.06 if C[c]['ex'] else 0.12): C[c]=newcoach(c)
                igl=max(ix,key=lambda i:pop[i]['L'])
                M=0.7*C[c]['lead']+0.3*C[c]['ins']
                for i in ix:
                    p=pop[i]; act=(i==igl)
                    if fixes:
                        if p['age']<=36 and p['T']>=10 and p['L']<17:
                            cap=min(17,p['L']+min(4,0.5*max(0,M-p['L'])))
                            if p['L']<cap: p['L']=min(cap,p['L']+(1.0 if act else 1/3)*(1.0 if p['age']<=30 else 0.5))
                        if p['nat'] and act and 24<=p['age']<=36:
                            p['L']=min(min(20,p['L0']+3),p['L']+0.5)
                    if (not fixes) and p['age']>30: p['T']=max(1,p['T']-0.25)
            for p in pop: p['age']+=1
            keep=[];ret=[]
            for p in pop:
                (ret if rng.random()<retire_p(p['age'],p['L'],4 if fixes else 0) else keep).append(p)
            if fixes:
                cur=sum(p['L']>=18 for p in keep); q=min(0.02,max(0.0002,q*((target+0.5)/(cur+0.5))**0.5))
                for p in ret:
                    if p['L']>=15 and rng.random()<0.5:
                        c=rng.choice(MK); C[c]=dict(T=p['T'],lead=max(p['L'],p['T']),ins=insight[int(rng.random()*(len(insight)-1))],ex=True)
            for _ in range(len(ret)):
                nat=rng.random()<q
                L=rng.choices(TAIL,TW)[0] if nat else rng.choice(base)
                keep.append(dict(club=rng.choice(MK),age=rng.uniform(15,18),L=L,L0=L,T=rng.choice(YT) if not nat else max(rng.choice(YT),11),sk=rng.choice(YS),nat=nat))
            pop=keep
        res.append(dict(l13=sum(p['L']>=13 for p in pop),l15=sum(p['L']>=15 for p in pop),l17=sum(p['L']>=17 for p in pop),l18=sum(p['L']>=18 for p in pop),
                        old=sum(p['L']>=15 and p['age']>=30 for p in pop),excoach=sum(c['ex'] and c['lead']>=15 for c in C.values()),q=q))
    return res
def report(name,fixes,n=10):
    runs=[run(s,fixes) for s in range(n)]
    print('\n'+name)
    print('  year |  L>=13  L>=15  L>=17  L>=18 (min-max over 10 runs) | IGLs 15+ aged 30+ | ex-IGL coaches | tail rate')
    for y in (0,5,10,15,20,25,30):
        g=lambda k:[r[y][k] for r in runs]
        print(f"  {y:4d} | {st.mean(g('l13')):6.1f} {st.mean(g('l15')):6.1f} {st.mean(g('l17')):6.1f} {st.mean(g('l18')):5.1f} ({min(g('l18'))}-{max(g('l18'))})            | {st.mean(g('old')):6.1f}            | {st.mean(g('excoach')):5.1f}          | {st.mean(g('q')):.4f}")
    e=[r[y]['l18'] for r in runs for y in range(5,31)]
    print(f"  exceptional (L>=18), years 5-30 over all runs: min {min(e)}, 10th pct {sorted(e)[len(e)//10]}, median {st.median(e)}, 90th pct {sorted(e)[9*len(e)//10]}, max {max(e)}; years with >=3: {sum(x>=3 for x in e)/len(e):.0%}")
report('GAME AS IS (no mentoring, no tail, Tactic decays after 30)',False)
report('ALL FIXES (mentoring to 36, experience, longevity, ex-IGL coaches, steered tail)',True)
