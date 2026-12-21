"""usage: py -3 tourn_export.py <slot save dir> <out csv> -> id, name, series, tier, weight, date_end"""
import sys,struct,datetime,glob,csv; sys.path.insert(0,'../sim'); sys.setrecursionlimit(10000)
import mp
src,out=sys.argv[1],sys.argv[2]; rows=[]
for f in sorted(glob.glob(src+'/DataTournament/Tournaments_*.mpack')):
    v,_=mp.dec(open(f,'rb').read())
    for k,t in v.items():
        d=t[12]; d=datetime.datetime.fromtimestamp(struct.unpack('>I',d[1][1:])[0],datetime.timezone.utc).strftime('%Y-%m-%d') if isinstance(d,tuple) else ''
        rows.append(dict(tournament=k,name=t[1],series=t[21],f4=t[4],f5=round(t[5],3),prize=t[6],date_end=d))
with open(out,'w',newline='',encoding='utf-8') as fh:
    w=csv.DictWriter(fh,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows),'tournaments ->',out)
