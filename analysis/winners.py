import sys,collections,pandas as pd; sys.path.insert(0,'../sim'); sys.setrecursionlimit(10000); import mp
S='C:/Users/USER/AppData/LocalLow/NeuronaGames/EsportsManager/Save/55890/DataTournament/'
import os
W=collections.defaultdict(collections.Counter); tiers=collections.Counter(); mvp=collections.Counter(); maj=[]
for f in sorted(os.listdir(S)):
    if not f.startswith('Tourn'): continue
    y=f.split('_')[1][:4]
    for r in mp.dec(open(S+f,'rb').read())[0].values():
        if not r[16]: continue
        w=[x for x in r[16] if x[1]==1]
        if not w: continue
        tiers[r[22]]+=1
        if str(r[22]).startswith('T1') or r[5]>=3.3: W[y][w[0][0]]+=1; mvp[r[18]]+=1
        if 'Major' in r[1] and r[6]>=1000000: maj.append((y,r[1],w[0][0]))
print(tiers)
for y in W: print(y,'big events',sum(W[y].values()),W[y].most_common(5))
print('majors',maj); print('MVPs',mvp.most_common(10))
