import sys,re
f,names=sys.argv[1],sys.argv[2:]
cur=None; d={}
for l in open(f,encoding='utf-8'):
    if l.startswith('### '): cur=l.split('::')[1].split(' ')[0]; d[cur]=[]
    elif cur: d[cur].append(l.rstrip())
for n in names:
    L=d.get(n,[]); 
    strs=[re.sub(r'^\S+ ldstr ','',x) for x in L if ' ldstr ' in x]
    calls=[]; 
    for x in L:
        m=re.match(r'\S+ (call|callvirt|newobj) (.*)',x)
        if m and m.group(2) not in calls: calls.append(m.group(2))
    flds=sorted({x.split(' ',2)[2] for x in L if re.search(r' (ldfld|ldsfld|stfld|stsfld) ',x)})
    print(f'## {n} ({len(L)} ins)\n strings: {strs[:40]}\n calls: {calls[:60]}\n fields: {flds[:40]}\n')
