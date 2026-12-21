"""Arc-level population sim: BASELINE (empirical replica of the mod's arcs) vs PATCHED (design rules). Stars scale 0.25-5."""
import numpy as np,pandas as pd,sys,json
from arcsim import cols,G,own
rng0=np.random.default_rng(1)
E='../export/'
arcs=pd.read_csv(G+'growth-path-24783.tsv',sep='\t',header=None); arcs.columns=cols
arcs=arcs[arcs.Shape.isin([0,1,2,3])]
AB=[0,17,19,21,24,27,50]
arcs['ab']=pd.cut(arcs.Age0,AB,labels=False)
arcs['sb']=pd.cut(arcs.L0/4,[0,1.5,2.5,3.5,6],labels=False)
shape_p=arcs.groupby(['ab','sb']).Shape.apply(lambda s:np.bincount(s,minlength=4)/len(s)).to_dict()
pool={k:g for k,g in arcs.groupby('ab')}
# ---- population from the real run at 2029-01-01
a=pd.read_csv(G+'attrs-24783-2029-01-01.csv',sep=';').drop_duplicates('nick')
pm=pd.read_csv(E+'player_maps.csv',usecols=['date','nick']); pm=pm[(pm.date>='2028-01-01')&(pm.date<'2029-01-01')]
maps=pm.groupby('nick').size()
g2=pd.read_csv(E+'player_year_growth2.csv',usecols=['nick','win','rel']); g2=g2[g2.win==g2.win.max()].drop_duplicates('nick').set_index('nick').rel
s=pd.read_csv(E+'staff_snap.csv',low_memory=False); s=s[(s.snapshot=='2028-09-18')&s.club.notna()&(s.club!='')]
co=s.groupby('club').agg(a=('skill','max'),b=('tactic','max')).mean(axis=1)/20
a['maps']=a.nick.map(maps).fillna(0); a['rel']=a.nick.map(g2); a['rel']=a.rel.fillna(a.rel.median()); a['co']=a.team.map(co).fillna(co.median())
a['det']=(a.Productivity/20).clip(0,1); a['amb']=np.clip(0.5+0.3*(a.det-0.5)+rng0.normal(0,0.2,len(a)),0,1)
T=pd.read_csv(E+'team_tournament_results.csv'); T=T[(T.date>='2028-01-01')&(T.date<'2029-01-01')]
ach=T.groupby('team').ach.sum(); achtop=T[T.tier<=1].groupby('team').ach.sum()
a['ach']=a.team.map(ach).fillna(0.0); a['achtop']=a.team.map(achtop).fillna(0.0)
pop0=a[(a.age<=36)&a.stars.notna()].copy(); print('population',len(pop0),'age',round(pop0.age.mean(),1),'stars',round(pop0.stars.mean(),2),file=sys.stderr)
def clip01(x): return float(np.clip(x,0,1))
def qidx(r):
    pt=1-np.exp(-r['maps']/70); ev=1/(1+np.exp(-(r['rel']+1.5)/2.5)); return 0.45*pt+0.30*r['co']+0.25*ev
def draw_arc(age,stars,pot,r,mode,rng):
    ab=int(np.digitize(age,AB[1:-1]+[50],right=True)); ab=min(ab,5); sb=int(np.digitize(stars,[1.5,2.5,3.5]))
    p=np.array(shape_p.get((ab,sb),shape_p.get((ab,2),[.5,.2,.3,0])),float)
    row=pool[ab].iloc[rng.integers(len(pool[ab]))].copy(); speed=1.0
    if mode=='patched':
        q=qidx(r); S=0.75+0.5*(0.6*r['det']+0.4*r['amb']); speed=S; head=max(0,pot-stars)
        if age<=24:   # growth phase: risers favoured by headroom + quality, faders suppressed until the decline phase
            w=np.array([p[0],p[1]*np.exp(2.5*(q-0.45))*(1+1.2*head),p[2]*np.exp(-2.5*(q-0.45))*0.35,p[3]],float)
        else:         # decline phase starts 27: physical ageing; quality mitigates
            fa=np.clip((age-26)/6,0.05,0.9)
            w=np.array([p[0]*(1-fa)*0.5+0.02,p[1]*0.2,fa*np.exp(-1.5*(q-0.45))+0.02,p[3]*0.2],float)
        p=w/w.sum()
        row['Sl']*= (1.0 if age>24 else 0.6); row['A']=max(row['A'],27.0+1.5*(r['amb']-0.5)); row['LogG']+=np.log(speed)
        row['Q']=np.clip((q-0.45)/0.25,-1,1)   # re-centred coach/quality signal
    shape=int(rng.choice(4,p=p/p.sum())); row['Shape']=shape; row['Sl']=row['Sl']; return row,speed
def sim(mode,years=10,seed=0):
    rng=np.random.default_rng(seed); P=pop0.copy().reset_index(drop=True)
    P['pot']=P.potential; P['st']=P.stars; P['age_']=P.age; P['arc']=None; P['t']=0.0; P['prev']=0.0; P['Te']=0.0
    out=[]
    newg=pop0[pop0.age<=18]
    for y in range(years+1):
        # record
        top=P.sort_values('st',ascending=False).head(50)
        out.append(dict(year=y,n=len(P),mean_age=P.age_.mean(),mean_st=P.st.mean(),top50_st=top.st.mean(),top50_age=top.age_.mean(),
          **{f'd_{lo}-{hi}':np.nan for lo,hi in zip(AB,AB[1:])}))
        if y==years: break
        d={f'd_{lo}-{hi}':[] for lo,hi in zip(AB,AB[1:])}; pr=[]
        for i,r in P.iterrows():
            arc=r['arc']
            if arc is None or r['t']>=arc['D']:
                arc,speed=draw_arc(r['age_'],r['st'],r['pot'],r,mode,rng); P.at[i,'arc']=arc; P.at[i,'t']=0.0; P.at[i,'prev']=0.0; P.at[i,'Te']=0.0; r=P.loc[i]
            playf=0.25+0.75*min(1,r['maps']/(25*4)) if mode=='baseline' else 1.0
            dTe=0.5*playf; t=r['t']+1; Te=r['Te']+dTe
            if mode=='patched': Te=r['Te']+1.0*(0.35+0.65*(1-np.exp(-r['maps']/70)))
            val=own(arc,Te,t,r['age_']+1)+arc['Bs']*rng.normal()
            dl=val-r['prev']; newst=r['st']+dl
            cap=r['pot']+0.25 if mode=='patched' else 5.2
            newst=float(np.clip(newst,0.25,max(cap,r['st'])))
            for lo,hi in zip(AB,AB[1:]):
                if lo<r['age_']<=hi: d[f'd_{lo}-{hi}'].append(newst-r['st'])
            P.at[i,'st']=newst; P.at[i,'prev']=val; P.at[i,'t']=t; P.at[i,'Te']=Te; P.at[i,'age_']=r['age_']+1
        out[-1].update({k:(np.mean(v) if v else np.nan) for k,v in d.items()})
        # retirement + newgens (keep population stable)
        pr=np.where(P.age_<28,0.01,np.clip(0.05+0.09*(P.age_-28),0,1)); keep=rng.random(len(P))>pr
        n_new=int((~keep).sum()); P=P[keep].reset_index(drop=True)
        if n_new:
            nn=newg.sample(n_new,replace=True,random_state=int(rng.integers(1e9))).copy(); nn['pot']=nn.potential; nn['st']=nn.stars; nn['age_']=nn.age; nn['arc']=None; nn['t']=0.0; nn['prev']=0.0; nn['Te']=0.0
            P=pd.concat([P,nn],ignore_index=True)
    return pd.DataFrame(out)
if __name__=='__main__':
    res={}
    for mode in ('baseline','patched'):
        runs=[sim(mode,years=8,seed=sd) for sd in range(3)]
        res[mode]=pd.concat(runs).groupby('year').mean().round(3)
        print('\n==',mode); print(res[mode].to_string())
    res['baseline'].to_csv('../export/sim_baseline.csv'); res['patched'].to_csv('../export/sim_patched.csv')
