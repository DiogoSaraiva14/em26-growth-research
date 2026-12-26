"""Whole-data compare, no-loan (v0911) vs loan (v0912) runs, day 1 to Jan 2028: py -3 -I analysis/full6.py"""
import pandas as pd, sys, re, gc, collections
sys.path.insert(0,'sim'); import mp
R=[f'run-v0911-{n}' for n in (1,2,3)]+[f'run-v0912-{n}' for n in (1,2,3)]
ld=lambda d,y: pd.read_csv(f'{d}/attrs-55890-{y}-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
tsv=lambda f: pd.read_csv(f,sep='\t')
lines=lambda f: open(f,encoding='utf-8',errors='replace').read().splitlines()
free=lambda x: x.team.isna()|x.team.astype(str).str.strip().isin(['','-','nan'])
b=ld(R[0],2026)
clubs=b[~free(b)].groupby('team').stars.apply(lambda s:s.nlargest(5).mean()).sort_values(ascending=False)
top30=list(clubs.index[:30]); mid=list(clubs.index[50:150])
def save(d):
    o=mp.dec(open(d+'/SlotData.mpack','rb').read(),0); return o[0] if isinstance(o,tuple) else o
S={}
def metrics(d):
    o={}; e=ld(d,2028); c=e[~free(e)]
    m=tsv(d+'/aimoves-55890.tsv'); m=m[m.date<'2028-01-01']; paid=m[(m.fee>0)&(m.loan==0)]
    o['moves']=len(m); o['paid transfers']=len(paid); o['fees total M']=paid.fee.sum()/1e6; o['fee median k']=paid.fee.median()/1e3; o['fee max M']=paid.fee.max()/1e6
    o['free signings']=((m.fee==0)&(m.loan==0)).sum(); o['loans']=(m.loan==1).sum()
    o['buyouts']=len(lines(d+'/buyouts-55890.txt')); o['free exits']=len(lines(d+'/freeexits-55890.tsv')); o['precontracts open']=len(lines(d+'/precontracts-55890.tsv'))
    o['primes']=len(lines(d+'/growthv2-primes-55890.tsv')); o['debuts']=len(lines(d+'/debuts-55890.tsv'))
    o['players']=len(e); o['free agents']=free(e).sum(); o['free 3+']=(free(e)&(e.stars>=3)).sum()
    o['benched']=(e['slot']=='bench').sum(); o['benched 3+']=((e['slot']=='bench')&(e.stars>=3)).sum()
    n5=c[c['slot']=='five'].groupby('team').size(); o['clubs five<5']=(n5.reindex(c.team.unique()).fillna(0)<5).sum(); o['clubs squad>7']=(c.groupby('team').size()>7).sum()
    for k in ('3+','4+','4.5+'): o[k]=(e.stars>=float(k[:-1])).sum()
    five=c[c['slot']=='five']
    for nm,g in (('top30',top30),('51-150',mid)):
        f=five[five.team.isin(g)]; o[nm+' five stars']=f.stars.mean(); o[nm+' five age']=f.age.mean(); o[nm+' IGL stars']=f[f.igl==1].stars.mean() if 'igl' in f else float('nan')
        o[nm+' morale']=f.Morale.mean()
    o['morale bench']=e[e['slot']=='bench'].Morale.mean(); o['morale five']=five.Morale.mean(); o['bench morale<10']=((e['slot']=='bench')&(e.Morale<10)).sum()
    o['4+ in top30']=((c.stars>=4)&c.team.isin(top30)).sum()
    i=tsv(d+'/growthv2-interest-55890.tsv'); i=i[(i.kind=='deal')&(i.date<'2028-01-01')]
    o['deals logged']=len(i); o['deals willing<0.3']=(i.willingness<.3).mean(); o['moves down 50+ places']=((i.to_place-i.from_place)>=50).sum()
    g=lines(d+'/LogOutput.log'); o['log errors']=sum('[Error' in l for l in g)
    s=save(d); T=[t for t in s[10] if not t[46]]
    o['clubs alive']=len(T); o['neg budget']=sum(t[9]<0 for t in T); o['emergency fund']=sum(bool(t[42]) for t in T)
    o['clubs 1-4 players']=sum(0<len(t[15] or [])<5 for t in T); o['budget total M']=sum(t[9] for t in T)/1e6
    o['top30 budget median M']=pd.Series([t[9] for t in T if t[0] in top30]).median()/1e6; o['51-150 budget median k']=pd.Series([t[9] for t in T if t[0] in mid]).median()/1e3
    o['top30 budget share']=sum(t[9] for t in T if t[0] in top30)/sum(t[9] for t in T)
    o['wants transfer']=sum(bool(p[40]) for p in s[9] if not p[43])
    z=mp.dec(open(d+'/DataTournament/Tournaments_2027.mpack','rb').read(),0); z=z[0] if isinstance(z,tuple) else z; o['events 2027']=len(z)
    S[d]=dict(rank=c[c['slot']=='five'].groupby('team').stars.mean().nlargest(10),moves=paid.nlargest(5,'fee')[['date','nick','stars','to','fee']],m=m); del s; gc.collect()
    return o
t=pd.DataFrame({d[4:]:metrics(d) for d in R}).astype(float)
t['no-loan']=t.iloc[:,:3].mean(axis=1); t['loans']=t.iloc[:,3:6].mean(axis=1)
# differs = the two groups do not overlap
a,c=t.iloc[:,:3],t.iloc[:,3:6]; t['differs']=((a.max(axis=1)<c.min(axis=1))|(c.max(axis=1)<a.min(axis=1))).map({True:'*',False:''})
pd.options.display.float_format=lambda v:f'{v:.2f}'; print(t.to_string())
e=ld(R[0],2026); c=e[~free(e)]
print('\n== day 1: players',len(e),'free',free(e).sum(),'benched',(e['slot']=='bench').sum(),'3+',(e.stars>=3).sum(),'4+',(e.stars>=4).sum(),'morale five',round(c[c['slot']=='five'].Morale.mean(),2),'bench',round(e[e['slot']=='bench'].Morale.mean(),2),'top30 age',round(c[(c['slot']=='five')&c.team.isin(top30)].age.mean(),2))
print('\n== top clubs on 1 Jan 2028');print(pd.DataFrame({d[4:]:[f'{n} {v:.2f}' for n,v in S[d]['rank'].items()] for d in R}).to_string())
for d in R: print('\n==',d,'biggest fees\n'+S[d]['moves'].to_string(index=False)); print(S[d]['m'].path.value_counts().head(12).to_string()) if d in (R[0],R[3]) else None
