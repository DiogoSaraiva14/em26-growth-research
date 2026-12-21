import sys,dnfile
from dncil.cil.body import CilMethodBody
from dncil.clr.token import Token
from il import pe,Rd,meths,owner,T,find
md=pe.net.mdtables
def sigblob(tok):
    t=Token(tok); 
    try:
        if t.table==dnfile.enums.MetadataTables.MethodDef.value: r=md.MethodDef.rows[t.rid-1]; b=r.Signature
        elif t.table==dnfile.enums.MetadataTables.MemberRef.value: r=md.MemberRef.rows[t.rid-1]; b=r.Signature
        elif t.table==dnfile.enums.MetadataTables.MethodSpec.value:
            r=md.MethodSpec.rows[t.rid-1]; m=r.Method.row; b=m.Signature
        else: return None
        b=b.value if hasattr(b,'value') else b
        return bytes(b)
    except Exception: return None
def sig(tok):
    b=sigblob(tok)
    if not b: return (0,False,True)
    hasthis=bool(b[0]&0x20); i=1
    if b[0]&0x10: i+=1  # generic param count
    n=b[i]; i+=1
    void=(b[i]==0x01)
    return (n,hasthis,void)
def nm(tok):
    from il import name_of
    return name_of(tok)
def decompile(i):
    m=meths[i]; body=CilMethodBody(Rd(pe,m)); st=[]; out=[]; labels=set()
    ins=list(body.instructions)
    for x in ins:
        if x.opcode.name.startswith('b') or x.opcode.name in('leave','leave.s','switch'):
            v=x.operand
            if isinstance(v,int): labels.add(v)
    BIN={'add':'+','sub':'-','mul':'*','div':'/','rem':'%','and':'&','or':'|','xor':'^','shl':'<<','shr':'>>'}
    CMP={'blt':'<','blt.s':'<','ble':'<=','ble.s':'<=','bgt':'>','bgt.s':'>','bge':'>=','bge.s':'>=','beq':'==','beq.s':'==','bne.un':'!=','bne.un.s':'!=','blt.un':'<','bgt.un':'>','bge.un':'>=','ble.un':'<='}
    def pop(): return st.pop() if st else '?'
    for x in ins:
        op=x.opcode.name; v=x.operand
        if isinstance(v,Token): v=v.value
        if x.offset in labels: out.append(f'L{x.offset:x}:')
        e=None
        if op.startswith('ldc.r'): st.append(f'{float(v):.6g}')
        elif op.startswith('ldc.i4'):
            if op=='ldc.i4.m1': v=-1
            elif op[7:].isdigit() if len(op)>7 else False: v=int(op[7:])
            st.append(str(v))
        elif op=='ldc.i8': st.append(str(v))
        elif op=='ldstr':
            try: st.append(repr(pe.net.user_strings.get(v&0xffffff).value))
            except Exception: st.append('"?"')
        elif op.startswith('ldloc'): st.append('l'+(op.split('.')[-1] if op.split('.')[-1].isdigit() else f'{getattr(v,"index",v)}' ))
        elif op.startswith('ldarg'): st.append('a'+(op.split('.')[-1] if op.split('.')[-1].isdigit() else f'{getattr(v,"index",v)}'))
        elif op.startswith('stloc'):
            n=op.split('.')[-1] if op.split('.')[-1].isdigit() else f'{getattr(v,"index",v)}'; out.append(f'  l{n} = {pop()}')
        elif op.startswith('starg'): out.append(f'  a{getattr(v,"index",v)} = {pop()}')
        elif op in('ldloca.s','ldloca'): st.append(f'&l{getattr(v,"index",v)}')
        elif op in('ldarga.s','ldarga'): st.append(f'&a{getattr(v,"index",v)}')
        elif op in BIN: b=pop(); a=pop(); st.append(f'({a} {BIN[op]} {b})')
        elif op=='neg': st.append(f'-{pop()}')
        elif op in('conv.r4','conv.r8','conv.i4','conv.i','conv.u','conv.i8','conv.u1','conv.u2','conv.u4','conv.r.un'): pass
        elif op=='dup': st.append(st[-1] if st else '?')
        elif op=='pop': pop()
        elif op=='ldnull': st.append('null')
        elif op=='ldfld': o=pop(); st.append(f'{o}.{nm(v).replace("fld ","")}')
        elif op=='ldflda': o=pop(); st.append(f'&{o}.{nm(v).replace("fld ","")}')
        elif op=='ldsfld': st.append(nm(v).replace('fld ','S.'))
        elif op=='stfld': val=pop(); o=pop(); out.append(f'  {o}.{nm(v).replace("fld ","")} = {val}')
        elif op=='stsfld': out.append(f'  {nm(v).replace("fld ","S.")} = {pop()}')
        elif op in('call','callvirt','newobj'):
            n,ht,void=sig(v); args=[pop() for _ in range(n+(1 if ht and op!='newobj' else 0))][::-1]
            name=nm(v); call=f'{name}({", ".join(args)})'
            if op=='newobj': st.append('new '+call)
            elif void: out.append('  '+call)
            else: st.append(call)
        elif op=='ret': out.append(f'  return {pop() if st else ""}')
        elif op in('br','br.s','leave','leave.s'): out.append(f'  goto L{v:x}')
        elif op in('brtrue','brtrue.s'): out.append(f'  if ({pop()}) goto L{v:x}')
        elif op in('brfalse','brfalse.s'): out.append(f'  if (!{pop()}) goto L{v:x}')
        elif op in CMP: b=pop(); a=pop(); out.append(f'  if ({a} {CMP[op]} {b}) goto L{v:x}')
        elif op in('ceq','clt','cgt','clt.un','cgt.un'): b=pop(); a=pop(); st.append(f'({a} {dict(ceq="==",clt="<",cgt=">")[op.split(".")[0]]} {b})')
        elif op.startswith('ldelem'): i_=pop(); a=pop(); st.append(f'{a}[{i_}]')
        elif op.startswith('stelem'): val=pop(); i_=pop(); a=pop(); out.append(f'  {a}[{i_}] = {val}')
        elif op=='newarr': n=pop(); st.append(f'new[{n}]')
        elif op=='ldind.r4' or op.startswith('ldind'): st.append(f'*{pop()}')
        elif op.startswith('stind'): val=pop(); a=pop(); out.append(f'  *{a} = {val}')
        elif op in('nop','endfinally','volatile.','constrained.'): pass
        elif op in('castclass','isinst','box','unbox.any','initobj'): 
            if op=='initobj': pop()
        elif op=='ldlen': st.append(f'{pop()}.Length')
        else: out.append(f'  // {op} {v}')
    return out
if __name__=='__main__':
    cls=sys.argv[1]
    for mi,n in find(cls):
        if len(sys.argv)>2 and n not in sys.argv[2:]: continue
        print(f'### {cls}::{n}'); print('\n'.join(decompile(mi)))
