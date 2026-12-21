"""Leader supply core (v6). cfg keys: gate 'hard'|'soft', selfteach bool, tactic bool. Defaults = tuned v5 math."""
import json,random,statistics as st,collections,os
D=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'igl_input.json')))
pl=[dict(club=a[0],age=a[1],L=a[2],L0=a[2],T=a[3],T0=a[3],sk=a[4],nat=a[2]>=15) for a in D['pl']]
coachT=D['coachT']; insight=D['insight']
YP=[p for p in pl if p['age']<19]; base=[p['L'] for p in YP if p['L']<15]; YT=[p['T'] for p in YP]; YS=[p['sk'] for p in YP]
clubs=collections.defaultdict(list)
for i,p in enumerate(pl): clubs[p['club']].append(i)
TAIL=[15,16,17,18,19,20]; TW=[0.34,0.26,0.18,0.12,0.07,0.03]
def retire_p(age,L,shift):
    a=age-(shift if L>=15 else 0)
    return 0 if a<29 else min(1,0.05+0.07*(a-29))
def run(seed,cfg=None,target=6,years=30):
    cfg=cfg or {}; gate=cfg.get('gate','hard'); selft=cfg.get('selfteach',False); tact=cfg.get('tactic',False)
    rng=random.Random(seed); pop=[dict(p) for p in pl]; q=0.002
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
                    ok=(p['T']>=10) if gate=='hard' else True
                    gf=1.0 if gate=='hard' else min(1.0,p['T']/10)
                    if p['age']<=36 and ok and p['L']<17:
                        cap=min(17,p['L']+min(4,0.5*max(0,M-p['L'])))
                        if p['L']<cap: p['L']=min(cap,p['L']+gf*(1.0 if act else 1/3)*(1.0 if p['age']<=30 else 0.5))
                    if selft and act and 20<=p['age']<=34 and not p['nat']:
                        p['L']=min(17,min(p['L0']+2,14) if p['L']<14 else p['L'],p['L']+0.25) if p['L']<min(p['L0']+2,14) else p['L']
                    if p['nat'] and act and 24<=p['age']<=36:
                        p['L']=min(min(20,p['L0']+2),p['L']+0.4)
                    if tact and act and p['age']<=36:
                        tcap=max(p['T0'],min(16,13+0.25*max(0,M-13)))
                        if p['T']<tcap: p['T']=min(tcap,p['T']+0.3)
            for p in pop: p['age']+=1
            keep=[];ret=[]
            for p in pop: (ret if rng.random()<retire_p(p['age'],p['L'],4) else keep).append(p)
            cur=sum(p['L']>=18 for p in keep)+0.7*sum(1 for p in keep if p['nat'] and p['age']<28 and 15<=p['L']<18)
            q=min(0.01,max(0.0005,q*((target+0.5)/(cur+0.5))**0.35))
            for p in ret:
                if p['L']>=15 and rng.random()<0.5:
                    c=rng.choice(MK); C[c]=dict(T=p['T'],lead=max(p['L'],p['T']),ins=insight[int(rng.random()*(len(insight)-1))],ex=True)
            for _ in range(len(ret)):
                nat=rng.random()<q; L=rng.choices(TAIL,TW)[0] if nat else rng.choice(base)
                keep.append(dict(club=rng.choice(MK),age=rng.uniform(15,18),L=L,L0=L,T=rng.choice(YT) if not nat else max(rng.choice(YT),11),T0=0,sk=rng.choice(YS),nat=nat))
            for p in keep:
                if not p['T0']: p['T0']=p['T']
            pop=keep
        # weak-club active IGLs
        by=collections.defaultdict(list)
        for p in pop: by[p['club']].append(p)
        weak=[max(g,key=lambda p:p['L']) for c,g in by.items() if c in cq and cq[c]<0.5]
        wl=[p['L'] for p in weak]; wt=[p['T'] for p in weak]
        res.append(dict(l13=sum(p['L']>=13 for p in pop),l15=sum(p['L']>=15 for p in pop),l17=sum(p['L']>=17 for p in pop),l18=sum(p['L']>=18 for p in pop),
                        wL=st.mean(wl) if wl else 0,wT=st.mean(wt) if wt else 0,w12=sum(x>=12 for x in wl)/max(1,len(wl)),
                        wdev=st.mean(p['L']-p['L0'] for p in weak) if weak else 0))
    return res
