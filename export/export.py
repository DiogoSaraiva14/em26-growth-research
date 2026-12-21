"""Flatten EM26 K1ck career data into CSVs. Usage: py -3 export.py <slot dir>  (default Save/24783). Output next to this script."""
import sys,os,csv,glob,struct,datetime,pickle
sys.path.insert(0,'../sim'); sys.setrecursionlimit(10000)
import mp
from multiprocessing import Pool
SAVE=sys.argv[1] if len(sys.argv)>1 else 'C:/Users/USER/AppData/LocalLow/NeuronaGames/EsportsManager/Save/24783'
OUT='.'
def ts(x):
    if isinstance(x,tuple) and x[0]=='ext' and len(x[1])==5 and x[1][0]==0xff:
        return datetime.datetime.fromtimestamp(struct.unpack('>I',x[1][1:])[0],datetime.timezone.utc).strftime('%Y-%m-%d')
def dec(f): return mp.dec(open(f,'rb').read())[0]
def g(x,i,d=None):
    try: return x[i]
    except Exception: return d
def pm(rec,nick,team,opp,win,date,mid):
    """one player-map row from a MapRecord list (field order verified on kills/deaths/damage/KAST)."""
    r=rec; rounds=len(g(r,22,[]) or []) or int(g(r,10,[0,0])[1])
    ent=g(r,5,[{}])[0]; trd=g(r,6,[{}])[0]; mk=g(r,7,{}) or {}; cl=g(r,8,{}) or {}
    k,d,a,hs,dmg=(g(r,i,0) for i in (14,15,16,17,18))
    ttk=g(r,19,[0,0]); ttd=g(r,20,[0,0]); bank=g(r,13,[0,0]); kast=g(r,21,0)
    return dict(date=date,map_rec=mid,map=g(r,0),nick=nick,team=team,opp=opp,win=win,rounds=rounds,kills=k,deaths=d,assists=a,hs=hs,damage=dmg,kast_rounds=kast,
      adr=round(dmg/rounds,2) if rounds else '',kpr=round(k/rounds,3) if rounds else '',
      entry_k=sum(v[0] for v in ent.values()) if isinstance(ent,dict) else '',entry_d=sum(v[1] for v in ent.values()) if isinstance(ent,dict) else '',
      trade_k=sum(v[0] for v in trd.values()) if isinstance(trd,dict) else '',trade_d=sum(v[1] for v in trd.values()) if isinstance(trd,dict) else '',
      k2=mk.get(2,0),k3=mk.get(3,0),k4=mk.get(4,0),k5=mk.get(5,0),
      clutch_att=sum(v[0] for v in cl.values()) if isinstance(cl,dict) else '',clutch_won=sum(v[1] for v in cl.values()) if isinstance(cl,dict) else '',
      plants=g(r,11,0),defuses=g(r,12,0),avg_bank=round(bank[0]/bank[1],0) if bank and bank[1] else '',ttk=round(ttk[0]/ttk[1],2) if ttk and ttk[1] else '',ttd=round(ttd[0]/ttd[1],2) if ttd and ttd[1] else '')
def do_mapfile(a):
    f,dates=a; v=dec(f); rows=[]; maps=[]
    for mid,rec in v.items():
        info=dates.get(mid)
        date,tour=(info if info else ('',''))
        ts_=rec[2]; names=list(ts_)
        if len(names)<2: continue
        t=[(n,ts_[n]) for n in names[:2]]
        for i,(n,tv) in enumerate(t):
            opp=t[1-i][0]
            maps.append(dict(date=date,tournament=tour,map_rec=mid,map=rec[1],team=n,opp=opp,result=tv[0],score=tv[1],tech_loss=tv[2],avg_round_s=round(tv[5],1) if len(tv)>5 else ''))
        for nick,pr in (rec[4] or {}).items():
            team=next((n for n,tv in t if nick in (tv[6] if len(tv)>6 else [])),'')
            opp=next((n for n,_ in t if n!=team),'')
            win=next((tv[0] for n,tv in t if n==team),'')
            rows.append(pm(pr,nick,team,opp,win,date,mid))
    return maps,rows
def main():
    ms=sorted(glob.glob(SAVE+'/DataMatch/Matches_*.mpack')); dates={}; mrows=[]
    for f in ms:
        for mid,m in dec(f).items():
            d=ts(g(m,8)); 
            mrows.append(dict(match=g(m,0),date=d,team1=g(m,1),team2=g(m,2),score1=g(m,3),score2=g(m,4),tournament=g(m,5),series=g(m,6),type=g(m,7),over=g(m,10),mvp=g(m,13),tech=g(m,14),veto=str(g(m,16)),viewers_peak=g(m,18),viewers_total=g(m,19),n_maps=len(g(m,11,[]) or [])))
            for x in (g(m,11,[]) or []): dates[x]=(d,g(m,5))
    print('matches',len(mrows),'mapstat ids',len(dates),flush=True)
    def w(name,rows):
        if not rows: return
        with open(name,'w',newline='',encoding='utf-8') as fh:
            c=csv.DictWriter(fh,fieldnames=list(rows[0])); c.writeheader(); c.writerows(rows)
        print(name,len(rows),flush=True)
    w('matches.csv',mrows)
    files=sorted(glob.glob(SAVE+'/MapOverallRecord/MapStats_*.mpack'))
    maps=[];pms=[]
    with Pool(4) as p:
        for a,b in p.imap(do_mapfile,[(f,dates) for f in files]): maps+=a; pms+=b
    w('maps.csv',maps); w('player_maps.csv',pms)
if __name__=='__main__': main()
