"""Loan pass runs (v0912) vs same settings without it (v0911): py -3 -I analysis/loans.py"""
import pandas as pd
ld=lambda d,y: pd.read_csv(f'{d}/attrs-55890-{y}-01-01.csv',sep=';').drop_duplicates('id').set_index('id')
tsv=lambda f: pd.read_csv(f,sep='\t')
new=[f'run-v0912-{n}' for n in (1,2,3)]; old=[f'run-v0911-{n}' for n in (1,2,3)]
club=lambda s: s.fillna('').astype(str).str.strip()
for d in new:
    m=tsv(d+'/aimoves-55890.tsv'); m=m[m.date<'2028-01-01']; l=m[m.loan==1]; p=tsv(d+'/growthv2-loanpass-55890.tsv')
    print(f'\n== {d}: loan moves by year {l.date.str[:4].value_counts().sort_index().to_dict()}, players {l.player.nunique()}, paths {l.path.value_counts().to_dict()}')
    print('  age',p.age.describe()[['mean','min','max']].round(1).to_dict(),'| stars median',p.stars.median(),'3+:',(p.stars>=3).sum(),'| from_place median',p.from_place.median(),'to',p.to_place.median())
    for y in (2027,2028):
        e=ld(d,y); q=p[p.date<f'{y}-01-01']; q=q[q.date>=f'{y-1}-01-01'].drop_duplicates('player',keep='last')
        t=club(e.drop_duplicates('nick').set_index('nick').team.reindex(q.player))
        where=['at borrower' if a==b else 'back at owner' if a==c else 'free' if a in('','-','nan') else 'elsewhere' for a,b,c in zip(t,q.to,q['from'])]
        print(f'  lent in {y-1}, on 1 Jan {y}:',pd.Series(where).value_counts().to_dict())
    r=tsv(d+'/growthv2-loans-55890.tsv'); print('  loans.tsv cols',list(r.columns),len(r)); print(r.head(3).to_string())
# same players, same day-1 save: stars gained with loans vs without
b=ld(new[0],2026)
ids={}
for d in new:
    m=tsv(d+'/aimoves-55890.tsv'); ids[d]=set(m[(m.loan==1)&(m.date<'2027-01-01')].player)
def gain(d,who,y): e=ld(d,y); w=[i for i in who if i in b.index and i in e.index]; return (e.stars[w]-b.stars[w]).mean(), len(w)
for y in (2027,2028):
    print(f'\nstar gain to {y} of players lent in 2026 (same ids in the no-loan runs)')
    for d in new:
        a,n=gain(d,ids[d],y); c=sum(gain(o,ids[d],y)[0] for o in old)/3; print(f'  {d}: with {a:+.3f}  without {c:+.3f}  n={n}')
pr=b[(b.age<=20)&(b.potential>=b.stars+.5)]
def bust(d):
    e=ld(d,2028).reindex(pr.index); h=e.stars.notna(); q,s=e[h],pr[h]; g=(q.stars-s.stars)/(s.potential-s.stars)
    return {'gone':(~h).sum(),'gap<25%':(g<.25).mean().round(3),'gap 50%+':(g>=.5).mean().round(3),'went down':(q.stars<s.stars-.05).mean().round(3),'no club':(club(q.team).isin(['','-','nan'])).mean().round(3),
            'benched':(q['slot']=='bench').mean().round(3)}
def world(d):
    e=ld(d,2028); return {'3+':(e.stars>=3).sum(),'4+':(e.stars>=4).sum(),'4.5+':(e.stars>=4.5).sum(),'benched':(e['slot']=='bench').sum()}
for name,f in (('prospects (%d) on 1 Jan 2028'%len(pr),bust),('world 1 Jan 2028',world)):
    t=pd.DataFrame({d[4:]:f(d) for d in old+new}); t['mean no-loan']=t.iloc[:,:3].mean(axis=1).round(3); t['mean loans']=t.iloc[:,3:6].mean(axis=1).round(3); print(f'\n== {name}\n'+t.to_string())
print('\n== lent in 2026: share with no club, same ids, with vs without loans')
for y in (2027,2028):
    for d in new:
        def free(x): e=ld(x,y); w=[i for i in ids[d] if i in e.index]; return club(e.team[w]).isin(['','-','nan']).mean(), (e['slot'][w]=='bench').mean()
        a=free(d); c=[free(o) for o in old]
        print(y,d,f'no club {a[0]:.0%} vs {sum(x[0] for x in c)/3:.0%} | bench {a[1]:.0%} vs {sum(x[1] for x in c)/3:.0%}')
print('\n== lent in 2026, matched by id: where and which slot on 1 Jan')
for d in new:
    m=tsv(d+'/aimoves-55890.tsv'); m=m[m.loan==1]
    q=tsv(d+'/growthv2-loanpass-55890.tsv').merge(m[['date','nick','to','player']],on=['date','nick'] if False else None) if False else None
    p=tsv(d+'/growthv2-loanpass-55890.tsv').rename(columns={'player':'nick'}).merge(m[['date','nick','to','player']],on=['date','nick','to'])
    p=p[p.date<'2027-01-01'].drop_duplicates('player',keep='last')
    for y,mo in ((2027,None),):
        e=ld(d,y).reindex(p.player)
        where=['at borrower' if a==b else 'at owner' if a==c else 'free' if a in('','-','nan') else 'elsewhere' for a,b,c in zip(club(e.team),p.to,p['from'])]
        print(d,len(p),'of 66',pd.crosstab(pd.Series(where),e['slot'].fillna('none').values).to_dict('index'))
