import sys,struct,datetime,collections; sys.path.insert(0,'../sim'); sys.setrecursionlimit(10000)
import mp
S='C:/Users/diogo/AppData/LocalLow/NeuronaGames/EsportsManager/Save/'
def at(r):
    for x in r:
        if isinstance(x,list) and x and isinstance(x[0],dict): return {k:q[0][0] for k,q in x[0].items() if q and q[0]}
def born(r):
    x=r[10]
    if isinstance(x,tuple) and x[0]=='ext' and len(x[1])==5 and x[1][0]==0xff: return datetime.datetime.fromtimestamp(struct.unpack('>I',x[1][1:])[0],datetime.timezone.utc)
names=['Karrigan','FalleN','apEX','Krabeni','Aleksib','chopper','Twistzz','magixx','dupreeh','NiKo']
for slot in (44260,48136):
    v,_=mp.dec(open(S+f'{slot}/SlotData.mpack','rb').read())
    # save date: newest date field is hard; use max birth-based age with reference = file mtime? use autosave date from SlotMeta if present
    rows=[]
    for r in v[9]:
        a=at(r); b=born(r)
        if a and b and 8 in a: rows.append((r[1],r[6] or '',b,a[8],a.get(7,0)))
    act=[x for x in rows if x[1]]
    L=[x[3] for x in act]
    print(f'== slot {slot}: players {len(rows)} active(club) {len(act)}  Leader>=15: {sum(l>=15 for l in L)}  >=17: {sum(l>=17 for l in L)}  >=18: {sum(l>=18 for l in L)}  >=19: {sum(l>=19 for l in L)}  >=20: {sum(l>=20 for l in L)}')
    d={x[0]:x for x in rows}; print('  named:',' '.join(f'{n}:{d[n][3]:.0f}' for n in names if n in d))
    top=sorted(act,key=lambda x:-x[3])[:10]; print('  top leaders:',[(x[0],round(x[3],1),x[1]) for x in top])
