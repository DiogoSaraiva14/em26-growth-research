import sys,pickle,datetime,struct,os
sys.path.insert(0,'../sim'); sys.setrecursionlimit(10000)
import mp
def load(d):
    b=open(f'../night/snapshots/{d}/SlotData.mpack','rb').read()
    v,_=mp.dec(b)
    def at(r):
        for x in r:
            if isinstance(x,list) and x and isinstance(x[0],dict): return {k:q[0][0] for k,q in x[0].items() if q and q[0]}
    def born(r):
        x=r[10]
        if isinstance(x,tuple) and x[0]=='ext' and len(x[1])==5 and x[1][0]==0xff:
            return datetime.datetime.fromtimestamp(struct.unpack('>I',x[1][1:])[0],datetime.timezone.utc)
    pl=[]
    for r in v[9]:
        a=at(r)
        if a and born(r): pl.append((r[1],r[5],r[6],born(r).timestamp(),a))
    st=[]
    for r in v[21]:
        a=at(r)
        if a: st.append((r[1] if len(r)>1 else None,r[5] if len(r)>5 else None,a))
    pickle.dump((pl,st),open(f'{d}.pkl','wb'))
    return d,len(pl),len(st)
if __name__=='__main__':
    from multiprocessing import Pool
    ds=sys.argv[1:]
    with Pool(4) as p:
        for x in p.imap_unordered(load,ds): print(x,flush=True)
