import warnings; warnings.filterwarnings('ignore')
import sys; sys.path.insert(0,'../sim'); sys.setrecursionlimit(10000)
import mp,struct,datetime,numpy as np,pandas as pd,numpy.linalg as la
R='C:/Users/USER/AppData/LocalLow/NeuronaGames/EsportsManager/Save/24783/DataTournament/'
rows=[]
for y in range(2026,2031):
    v,_=mp.dec(open(R+f'Tournaments_{y}.mpack','rb').read())
    for k,t in v.items():
        st=t[16]; d=t[12]
        if not st or not isinstance(d,tuple): continue
        d=datetime.datetime.fromtimestamp(struct.unpack('>I',d[1][1:])[0],datetime.timezone.utc).strftime('%Y-%m-%d')
        n=len(st)
        for r in st: rows.append(dict(tournament=k,date=d,tier=t[4],weight=float(t[5]),prize_t=t[6],n=n,team=r[0],place=r[1],prize=r[2]))
T=pd.DataFrame(rows); print('team-tournament rows',len(T),'tournaments',T.tournament.nunique())
def sfac(p,n):
    return np.select([p==1,p==2,p<=4,p<=8,p<=16],[1.0,0.8,0.6,0.4,0.25],0.1)
T['w']=np.minimum(1,T.weight/4.3); T['ach']=T.w*sfac(T.place,T.n)
T.to_csv('../export/team_tournament_results.csv',index=False)
print(T.groupby('tier').agg(n=('team','size'),w=('w','mean'),ach=('ach','mean')).round(3))
