exec(open('an.py').read().split("print('== growth")[0])
print('== club->none transitions by age (retire proxy, players >=27)')
for a,b in zip(D,D[1:]):
    t=collections.Counter(int(age(p[3],a)) for k,p in idx[a].items() if p[2] and k in idx[b] and not idx[b][k][2])
    act=collections.Counter(int(age(p[3],a)) for p in idx[a].values() if p[2])
    print(a,{g:f'{t[g]}/{act[g]}' for g in range(27,40) if act[g]})
print('== active (clubbed) players growth by age, skill delta / up%')
rows=collections.defaultdict(list)
for a,b in zip(D,D[1:]):
    for k,p in idx[a].items():
        q=idx[b].get(k)
        if q and p[2] and q[2] and 0 in p[4] and 0 in q[4]: rows[int(age(p[3],a))].append(q[4][0]-p[4][0])
print({g:f'{st.mean(v):+.2f}' for g,v in sorted(rows.items()) if len(v)>=40})
print('== newgen cohort born 2011-2012 tracked: mean skill by snapshot age')
for d in D+['2029-12-20']:
    c=[p for p in S[d] if 2011<=datetime.datetime.fromtimestamp(p[3]).year<=2012 and 0 in p[4]]
    print(d,len(c),'mean skill',round(st.mean(p[4][0] for p in c),2),'mean age',round(st.mean(age(p[3],d) for p in c),1))
print('== top-30 players by skill at 2029-12-20 (nick,age,skill,leader,club)')
for p in sorted([p for p in S['2029-12-20'] if 0 in p[4] and p[2]],key=lambda p:-p[4][0])[:15]: print(p[0],round(age(p[3],'2029-12-20'),1),p[4][0],p[4].get(8),p[2])
print('top-skill age mean per snapshot (top 50 skill):')
for d in D+['2029-12-20']:
    t=sorted([p for p in S[d] if 0 in p[4] and p[2]],key=lambda p:-p[4][0])[:50]; print(d,round(st.mean(age(p[3],d) for p in t),1),round(st.mean(p[4][0] for p in t),1))
s=pickle.load(open('2029-12-20.pkl','rb'))[1]
print('staff n',len(s),'retired-player staff (nick matches player w/ no club):',sum(1 for x in s if x[0] and any(p[0]==x[0] and not p[2] for p in S['2029-12-20'][:0])))
