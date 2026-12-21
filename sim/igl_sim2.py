"""Leader supply v2. Mentor M = 0.7*coach Tactic + 0.3*analyst Insight. Mentoring caps at 17 (only natural leaders reach 18+).
Newgen Leader = empirical base + a 'natural leader' tail whose rate is steered each year toward a target count of exceptional IGLs (L>=18).
IGLs also play longer (Leader is never lost with age): retirement shift for L>=15."""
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
    if a and b and isinstance(r[6],str): pl.append(dict(club=r[6],age=2027.5-b,L=a[8],T=a[7],sk=a[0]))
coachT=sorted(a[7] for a in (at(r) for r in S) if a and 0 in a and 7 in a and 26 not in a)
insight=sorted(a[27] for a in (at(r) for r in S) if a and 27 in a)
YP=[p for p in pl if p['age']<19]; base=[p['L'] for p in YP if p['L']<15]; YT=[p['T'] for p in YP]; YS=[p['sk'] for p in YP]
clubs=collections.defaultdict(list)
for i,p in enumerate(pl): clubs[p['club']].append(i)
print('start pool:',len(pl),'| Leader>=15:',sum(p['L']>=15 for p in pl),'>=17:',sum(p['L']>=17 for p in pl),'>=18:',sum(p['L']>=18 for p in pl))
TAIL=[15,16,17,18,19,20]; TW=[0.34,0.26,0.18,0.12,0.07,0.03]   # shape of the natural-leader tail
def retire_p(age,L,shift):
    a=age-(shift if L>=15 else 0)
    return 0 if a<29 else min(1,0.05+0.07*(a-29))
def run(seed,mentor_on,thermo,q0,target18,shift,years=30,step=4,abs_cap=17):
    rng=random.Random(seed); pop=[dict(p) for p in pl]; q=q0
    cs={c:st.mean(pop[i]['sk'] for i in ix) for c,ix in clubs.items() if c}; order=sorted(cs,key=cs.get); cq={c:k/(len(order)-1) for k,c in enumerate(order)}
    def mentor(c):
        qq=min(1,max(0,rng.random()*0.2+cq[c]*0.8)); T=coachT[int(qq*(len(coachT)-1))]; I=insight[int(rng.random()*(len(insight)-1))]
        return 0.7*T+0.3*I
    M={c:mentor(c) for c in cq}; MK=list(M); res=[]
    for y in range(years+1):
        if y>0:
            by=collections.defaultdict(list)
            for i,p in enumerate(pop): by[p['club']].append(i)
            if mentor_on:
                for c,ix in by.items():
                    if c not in M: continue
                    if rng.random()<0.25: M[c]=mentor(c)
                    igl=max(ix,key=lambda i:pop[i]['L'])
                    for i in ix:
                        p=pop[i]
                        if p['age']<=28 and p['T']>=10 and p['L']<abs_cap:
                            cap=min(abs_cap,p['L']+min(step,0.5*max(0,M[c]-p['L'])))
                            if p['L']<cap: p['L']=min(cap,p['L']+(1.0 if i==igl else 1/3))
            for p in pop: p['age']+=1
            keep=[];ret=0
            for p in pop:
                if rng.random()<retire_p(p['age'],p['L'],shift): ret+=1
                else: keep.append(p)
            if thermo:
                cur=sum(p['L']>=18 for p in keep)
                q=min(0.02,max(0.0002,q*((target18+0.5)/(cur+0.5))**0.5))
            for _ in range(ret):
                L=rng.choices(TAIL,TW)[0] if rng.random()<q else rng.choice(base)
                keep.append(dict(club=rng.choice(MK),age=rng.uniform(15,18),L=L,T=rng.choice(YT),sk=rng.choice(YS)))
            pop=keep
        res.append((sum(p['L']>=15 for p in pop),sum(p['L']>=17 for p in pop),sum(p['L']>=18 for p in pop),round(q,4)))
    return res
def summarize(name,**kw):
    runs=[run(s,**kw) for s in range(8)]
    print('\n',name)
    for y in (0,5,10,20,30):
        print(f"  year {y:2d}: L>=15 {st.mean(r[y][0] for r in runs):5.1f} | >=17 {st.mean(r[y][1] for r in runs):4.1f} | >=18 {st.mean(r[y][2] for r in runs):4.1f}  (tail rate {st.mean(r[y][3] for r in runs):.4f})")
    e=[r[y][2] for r in runs for y in range(5,31)]
    print(f"  exceptional (L>=18) over years 5-30, all runs: min {min(e)}  median {st.median(e)}  max {max(e)}  share of years with >=3: {sum(x>=3 for x in e)/len(e):.0%}")
summarize('A. today: no mentoring, no tail control, normal retirement',mentor_on=False,thermo=False,q0=0.0,target18=6,shift=0)
summarize('B. mentoring only (Tactic+Insight)',mentor_on=True,thermo=False,q0=0.0,target18=6,shift=0)
summarize('C. B + IGLs play 4 yrs longer',mentor_on=True,thermo=False,q0=0.0,target18=6,shift=4)
summarize('D. C + steered natural-leader tail (target 6 exceptional in the whole pool)',mentor_on=True,thermo=True,q0=0.002,target18=6,shift=4)
