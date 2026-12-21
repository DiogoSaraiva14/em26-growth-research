"""Long tables of every player's and staff member's attributes at each snapshot -> players_snap.csv, staff_snap.csv, teams_snap.csv"""
import sys,os,csv,datetime,struct
sys.path.insert(0,'../sim'); sys.setrecursionlimit(10000)
import mp
from multiprocessing import Pool
SN='../night/snapshots/'
NAMES='skill awp rifle pistol grenades creativity clutch tactic leader teamwork morale conflict productivity stress loyalty reaction perception immunity strength endurance physio fitness playerability evaluation scouting psychology analysis insight pr finance legal contract events communication finlit leadership vision delegation publicimage'.split()
def at(r):
    for x in r:
        if isinstance(x,list) and x and isinstance(x[0],dict): return {k:q[0][0] for k,q in x[0].items() if q and q[0]}
def born(r):
    x=r[10]
    if isinstance(x,tuple) and x[0]=='ext' and len(x[1])==5 and x[1][0]==0xff:
        return datetime.datetime.fromtimestamp(struct.unpack('>I',x[1][1:])[0],datetime.timezone.utc).date()
def one(d):
    v=mp.dec(open(SN+d+'/SlotData.mpack','rb').read())[0]; snap=datetime.date.fromisoformat(d); P=[];S=[];T=[]
    for r in v[9]:
        a=at(r); b=born(r)
        if not a or not b: continue
        o=dict(snapshot=d,nick=r[1],nat=r[5],club=r[6] or '',born=b,age=round((snap-b).days/365.25,2))
        o.update({NAMES[k]:round(x,2) for k,x in a.items() if isinstance(k,int) and k<len(NAMES)}); P.append(o)
    for r in v[21]:
        a=at(r)
        if not a: continue
        o=dict(snapshot=d,nick=r[1],nat=r[5],club=r[6] or '')
        b=born(r); o['born']=b or ''
        o.update({NAMES[k]:round(x,2) for k,x in a.items() if isinstance(k,int) and k<len(NAMES)}); S.append(o)
    for r in v[10]: T.append(dict(snapshot=d,team=r[0],country=r[3]))
    return P,S,T
def w(name,rows):
    cols=[]; 
    for r in rows:
        for k in r:
            if k not in cols: cols.append(k)
    with open(name,'w',newline='',encoding='utf-8') as fh:
        c=csv.DictWriter(fh,fieldnames=cols); c.writeheader(); c.writerows(rows)
    print(name,len(rows),flush=True)
if __name__=='__main__':
    ds=sorted(x for x in os.listdir(SN) if os.path.exists(SN+x+'/SlotData.mpack'))
    P=[];S=[];T=[]
    with Pool(3) as p:
        for a,b,c in p.imap(one,ds): P+=a;S+=b;T+=c
    w('players_snap.csv',P); w('staff_snap.csv',S); w('teams_snap.csv',T)
