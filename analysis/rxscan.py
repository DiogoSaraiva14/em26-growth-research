import sys,dnfile
from dncil.cil.body import CilMethodBody
from dncil.cil.body.reader import CilMethodBodyReaderBase
from dncil.clr.token import Token
p=sys.argv[1]; pe=dnfile.dnPE(p); md=pe.net.mdtables
class Rd(CilMethodBodyReaderBase):
    def __init__(s,row): s.row=row; s.o=pe.get_offset_from_rva(row.Rva)
    def read(s,n): d=pe.get_data(pe.get_rva_from_offset(s.o),n); s.o+=n; return d
    def tell(s): return s.o
    def seek(s,o): s.o=o; return o
own={}
for td in md.TypeDef.rows:
    for m in td.MethodList: own[m.row_index-1]=str(td.TypeName)
for i,m in enumerate(md.MethodDef.rows):
    if not m.Rva: continue
    try: body=CilMethodBody(Rd(m))
    except Exception: continue
    hits=[]
    for ins in body.instructions:
        if ins.opcode.name in('call','callvirt','newobj') and isinstance(ins.operand,Token):
            t=ins.operand
            if t.table==dnfile.enums.MetadataTables.MemberRef.value:
                r=md.MemberRef.rows[t.rid-1]; cl=getattr(r.Class.row,'TypeName',None)
                if cl and 'Regex' in str(cl): hits.append(f'{cl}::{r.Name}')
    # constants near: RegexOptions values
    if hits: print(f'{own.get(i)}::{m.Name} -> {sorted(set(hits))}')
