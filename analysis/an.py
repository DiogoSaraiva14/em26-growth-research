import pickle,collections,statistics as st,datetime
D=['2026-09-07','2027-09-22','2028-09-18','2029-09-15']
def L(d): return pickle.load(open(d+'.pkl','rb'))
def yr(d): return datetime.date.fromisoformat(d)
def age(b,d): return (datetime.datetime.combine(yr(d),datetime.time()).timestamp()-b)/31557600
S={d:L(d)[0] for d in D+['2029-12-20']}
idx={d:{(p[0],int(p[3])):p for p in S[d]} for d in S}
print('== growth by age (Skill/Leader/Tactic mean delta per year, share growing skill)')
rows=collections.defaultdict(lambda:[[],[],[],[]])
for a,b in zip(D,D[1:]):
    for k,p in idx[a].items():
        q=idx[b].get(k)
        if not q: continue
        g=int(age(p[3],a)); 
        for i,key in enumerate((0,8,7)): 
            if key in p[4] and key in q[4]: rows[g][i].append(q[4][key]-p[4][key])
        if 0 in p[4] and 0 in q[4]: rows[g][3].append(q[4][0]>p[4][0])
for g in sorted(rows):
    r=rows[g]
    if len(r[0])>=30: print(f'age {g}: n={len(r[0])} skill {st.mean(r[0]):+.2f} leader {st.mean(r[1]):+.2f} tactic {st.mean(r[2]):+.2f} up {100*st.mean(r[3]):.0f}%')
print('== retirements per year (disappeared players), by age')
for a,b in zip(D,D[1:]):
    gone=[age(p[3],a) for k,p in idx[a].items() if k not in idx[b]]
    new=[p for k,p in idx[b].items() if k not in idx[a]]
    ages=collections.Counter(int(x) for x in gone)
    print(a,'->',b,'gone',len(gone),'mean age',round(st.mean(gone) if gone else 0,1),'age>=29:',sum(x>=29 for x in gone),'| new',len(new),'mean age',round(st.mean([age(p[3],b) for p in new] or [0]),1))
    print('  gone by age',sorted(ages.items()))
print('== newgens (new in 2029-09-15 vs 2028-09-18)')
new=[p for k,p in idx['2029-09-15'].items() if k not in idx['2028-09-18']]
c=collections.Counter(p[1] for p in new); print(len(new),c.most_common(15))
base=collections.Counter(p[1] for p in idx['2026-09-07'].values()); tot=sum(base.values())
print('top nations in base:',[(n,round(100*v/tot,1)) for n,v in base.most_common(8)])
rare=sum(v for n,v in c.items() if base[n]/tot<0.005); print('newgens from nations <0.5% of base:',rare,round(100*rare/len(new)),'%')
for key,name in((0,'skill'),(8,'leader'),(7,'tactic')):
    print(name,'newgen mean',round(st.mean(p[4][key] for p in new if key in p[4]),1),'pop(age<24) mean',round(st.mean(p[4][key] for p in idx['2029-09-15'].values() if key in p[4] and age(p[3],'2029-09-15')<24),1))
print('newgen age',round(st.mean(age(p[3],'2029-09-15') for p in new),1),'leader>=15:',sum(p[4].get(8,0)>=15 for p in new))
print('== leader supply by snapshot (L>=15, >=18, among players)')
for d in D+['2029-12-20']:
    ls=[p[4][8] for p in S[d] if 8 in p[4]]; print(d,sum(x>=15 for x in ls),sum(x>=18 for x in ls),'>=19:',sum(x>=19 for x in ls))
print('== cohort born>=2009 skill change per year of age 17-21 (young decline check)')
print('== count/club of 33+ players, and club values')
for d in D+['2029-12-20']:
    o=[p for p in S[d] if age(p[3],d)>=33]; print(d,len(S[d]),'33+',len(o),'club None/empty',sum(1 for p in o if not p[2]), collections.Counter(p[2] for p in o if not isinstance(p[2],str) or len(p[2])<12).most_common(3))
