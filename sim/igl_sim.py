"""Offline check: does coach-mentored Leader growth flood the game with IGLs?
Start population = real save (slot 44260). Assumptions are flagged ASSUME."""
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
REF=2027.5
pl=[]
for r in P:
    a=at(r); b=born(r)
    if a and b and isinstance(r[6],str): pl.append(dict(club=r[6],age=REF-b,L=a[8],T=a[7],sk=a[0]))
coachT=[a[7] for a in (at(r) for r in S) if a and 0 in a and 7 in a and 26 not in a]
insight=[a[27] for a in (at(r) for r in S) if a and 27 in a]
psy=[a[25] for a in (at(r) for r in S) if a and 25 in a]
YP=[p for p in pl if p['age']<19]
young=[p['L'] for p in YP]   # newgen-like Leader distribution (empirical)
YT=[p['T'] for p in YP]; YS=[p['sk'] for p in YP]
sortedT=sorted(coachT); sortedI=sorted(insight); sortedP=sorted(psy)
print(f"pop {len(pl)}  coaches {len(coachT)}  young Leader sample {len(young)}, share >=11: {sum(x>=11 for x in young)/len(young):.1%}, >=15: {sum(x>=15 for x in young)/len(young):.1%}")
clubs=collections.defaultdict(list)
for i,p in enumerate(pl): clubs[p['club']].append(i)
def retire_p(age):  # ASSUME: game only says min age 29; chance rises ~7pt/yr
    return 0 if age<29 else min(1,0.05+0.07*(age-29))
def mentor(topbias,rng,club_q):
    # club_q in 0..1 = club strength rank; topbias mixes quality of coach with club strength
    q=min(1,max(0,rng.random()*(1-topbias)+club_q*topbias))
    T=sortedT[int(q*(len(sortedT)-1))]; I=sortedI[int(rng.random()*(len(sortedI)-1))]; Ps=sortedP[int(rng.random()*(len(sortedP)-1))]
    return 0.6*T+0.2*I+0.2*Ps
def run(rule,topbias,retired_coaches,seed,years=15,cap_step=5,abs_cap=17,rate=1.0):
    rng=random.Random(seed); pop=[dict(p) for p in pl]
    # club strength rank by mean skill
    cs={c:st.mean(pop[i]['sk'] for i in ix) for c,ix in clubs.items() if c}
    order=sorted(cs,key=cs.get); cq={c:k/(len(order)-1) for k,c in enumerate(order)}
    M={c:mentor(topbias,rng,cq[c]) for c in cq}
    MK=list(M); out=[]
    for y in range(years+1):
        if y>0:
            # ageing, mentoring, retirement, newgens
            by=collections.defaultdict(list)
            for i,p in enumerate(pop): by[p['club']].append(i)
            for c,ix in by.items():
                if c not in M: continue
                igl=max(ix,key=lambda i:pop[i]['L']) # ASSUME: highest-Leader player is the active caller
                if rng.random()<0.25: M[c]=mentor(topbias,rng,cq[c])   # coach change / player move diffusion
                for i in ix:
                    p=pop[i]
                    if rule and p['age']<=28 and p['T']>=10:
                        cap=min(abs_cap,p['L']+min(cap_step,0.5*max(0,M[c]-p['L'])))
                        r_=rate*(1.0 if i==igl else 1/3)
                        p['L']=min(cap,p['L']+r_) if p['L']<cap else p['L']
            retired=[]
            for p in pop: p['age']+=1
            keep=[]
            for p in pop:
                if rng.random()<retire_p(p['age']): retired.append(p)
                else: keep.append(p)
            for p in retired:
                if retired_coaches and p['L']>=15 and rng.random()<0.5:  # ASSUME half of retiring 15+ leaders become coaches
                    c=rng.choice(MK); M[c]=max(M[c],0.6*p['L']+0.4*p['T'])
                clubk=rng.choice(MK)
                keep.append(dict(club=clubk,age=rng.uniform(15,18),L=rng.choice(young),T=rng.choice(YT),sk=rng.choice(YS)))
            pop=keep
        act=sorted(pop,key=lambda p:-p['sk'])[:1000]   # "active pros" = top 1000 by skill
        out.append((sum(p['L']>=13 for p in act),sum(p['L']>=15 for p in act),sum(p['L']>=17 for p in act),sum(p['L']>=15 for p in pop)))
    return out
def avg(rule,topbias,rc,n=12,**k):
    runs=[run(rule,topbias,rc,s,**k) for s in range(n)]
    return [tuple(round(st.mean(r[y][j] for r in runs),1) for j in range(4)) for y in range(len(runs[0]))]
sc={'A current game (no mentoring)':(False,0.5,False),
    'B mentoring, coaches random':(True,0.0,False),
    'C mentoring, best coaches at best clubs':(True,0.8,False),
    'D = C + retired IGLs become coaches':(True,0.8,True)}
print('\ncolumns per year: top-1000 pros with Leader >=13 / >=15 / >=17 | whole pool >=15')
res={}
for n,(rule,tb,rc) in sc.items():
    res[n]=avg(rule,tb,rc)
    print(f"\n{n}")
    for y in (0,5,10,15): print(f"  year {y:2d}: {res[n][y]}")
print('\nsensitivity (scenario C): cap step / rate')
for cs_,rt in ((3,0.5),(5,1.0),(5,1.5)):
    r=avg(True,0.8,False,n=8,cap_step=cs_,rate=rt); print(f"  cap+{cs_} rate {rt}/yr  year15:",r[15])
