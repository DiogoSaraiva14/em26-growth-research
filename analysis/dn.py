import dnfile,sys,re,pickle
pe=dnfile.dnPE('D:/Games/Esports Manager 2026/BepInEx/emskin/EMSkinCore.dll')
t=pe.net.mdtables; meths=t.MethodDef.rows; tds=t.TypeDef.rows
T=[]
for td in tds:
    ml=[m.row_index-1 for m in td.MethodList]
    T.append((str(td.TypeNamespace),str(td.TypeName),ml))
if __name__=='__main__':
    kw=re.compile(sys.argv[1],re.I)
    for ns,n,ml in T:
        names=[str(meths[i].Name) for i in ml]
        if kw.search(n) or any(kw.search(x) for x in names):
            print(f'{ns}.{n} ({len(names)}): '+', '.join(x for x in names if kw.search(x) or kw.search(n))[:500])
