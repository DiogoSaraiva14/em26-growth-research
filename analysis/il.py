import sys,dnfile
from dncil.cil.body import CilMethodBody
from dncil.cil.error import MethodBodyFormatError
from dncil.clr.token import Token
from dn import pe,T,meths
class R:
    def __init__(s,pe): s.pe=pe
    def read_method_body(s,m):  # DnfileMethodBodyReader-like
        pass
from dncil.cil.body.reader import CilMethodBodyReaderBase
class Rd(CilMethodBodyReaderBase):
    def __init__(s,pe,row): s.pe=pe; s.row=row; s.offset=pe.get_offset_from_rva(row.Rva)
    def read(s,n): d=s.pe.get_data(s.pe.get_rva_from_offset(s.offset),n); s.offset+=n; return d
    def tell(s): return s.offset
    def seek(s,o): s.offset=o; return o
    def resolve(s,tok):
        t=Token(tok); 
        try:
            o=s.pe.net.mdtables.get_row(t) if hasattr(s.pe.net.mdtables,'get_row') else None
        except Exception: o=None
        return o
def name_of(tok):
    t=Token(tok); tab=t.table; rid=t.rid
    md=pe.net.mdtables
    try:
        if t.table==dnfile.enums.MetadataTables.MethodDef.value: m=md.MethodDef.rows[rid-1]; return f'{owner(rid-1)}::{m.Name}'
        if t.table==dnfile.enums.MetadataTables.MemberRef.value: m=md.MemberRef.rows[rid-1]; cl=m.Class.row; return f'{getattr(cl,"TypeName",getattr(cl,"Name",""))}::{m.Name}'
        if t.table==dnfile.enums.MetadataTables.Field.value: f=md.Field.rows[rid-1]; return f'fld {f.Name}'
        if t.table==dnfile.enums.MetadataTables.MethodSpec.value: ms=md.MethodSpec.rows[rid-1]; m=ms.Method.row; return f'{getattr(m,"Name","?")}<>'
        if t.table==dnfile.enums.MetadataTables.TypeRef.value: return f'type {md.TypeRef.rows[rid-1].TypeName}'
        if t.table==dnfile.enums.MetadataTables.TypeDef.value: return f'type {md.TypeDef.rows[rid-1].TypeName}'
    except Exception as e: return f'<{tok:x}>'
    return f'<{tok:x}>'
_own={}
for ns,n,ml in T:
    for i in ml: _own[i]=n
def owner(i): return _own.get(i,'?')
def disasm(i):
    m=meths[i]
    if not m.Rva: return ['<no body>']
    rd=Rd(pe,m)
    try: body=CilMethodBody(rd)
    except Exception as e: return [f'<err {e}>']
    out=[]
    for ins in body.instructions:
        op=ins.opcode.name; v=ins.operand
        if isinstance(v,Token): v=v.value
        if op=='ldstr':
            try: v=repr(pe.net.user_strings.get(v&0xffffff).value)
            except Exception: v=f'<str {v}>'
        elif op in('call','callvirt','newobj','ldfld','stfld','ldsfld','stsfld','ldftn','ldtoken','castclass','isinst','newarr','ldflda','ldsflda') or (isinstance(v,int) and v>0x01000000 and op not in('ldc.i4','ldc.i8')):
            v=name_of(v) if isinstance(v,int) else v
        elif op.startswith('br') or op in('beq','bne.un','bge','bgt','ble','blt','switch','leave','brtrue','brfalse') or op.endswith('.s'):
            pass
        out.append(f'{ins.offset:04x} {op} {v if v is not None else ""}')
    return out
def find(cls,meth=None):
    for ns,n,ml in T:
        if n==cls:
            return [(i,str(meths[i].Name)) for i in ml if meth is None or str(meths[i].Name)==meth]
if __name__=='__main__':
    cls=sys.argv[1]; meth=sys.argv[2] if len(sys.argv)>2 else None
    for i,n in find(cls,meth):
        print(f'### {cls}::{n} [{i}]'); print('\n'.join(disasm(i)))
