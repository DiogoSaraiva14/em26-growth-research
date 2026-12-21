from dncil.cil.body import CilMethodBody
from il import pe,Rd,meths,find
def ins(cls,name):
    mi=[i for i,n in find(cls) if n==name][0]; return list(CilMethodBody(Rd(pe,meths[mi])).instructions)
def isf(c,v): return c.opcode.name=='ldc.r4' and abs(c.operand-v)<1e-5
def op(l,i,n): return 0<=i<len(l) and l[i].opcode.name==n
def own(l,i):
    for v,k in((0.0204,'age_rate'),(31,'age2_start'),(0.25,'job_lift'),(0.5,'age2_ratio'),(2,'slide_cap')):
        if isf(l[i],v): return k
def target(l,i):
    if isf(l[i],0.1) and i>0 and isf(l[i-1],1) and i+1<len(l) and l[i+1].opcode.name in('ldloc.s','ldloc.0'): return 'q_tau'
    if isf(l[i],0.12): return 'q_g'
def step(l,i):
    if isf(l[i],1.05) and op(l,i+1,'sub') and i+2<len(l) and isf(l[i+2],0.1): return 'q_center'
    if isf(l[i],0.1) and i>1 and isf(l[i-2],1.05) and op(l,i+1,'div'): return 'q_width'
    if isf(l[i],31) and i+2<len(l) and l[i+1].opcode.name=='blt.s' and isf(l[i+2],1.3): return 'dec_age2'
    if isf(l[i],1.3) and i>1 and isf(l[i-2],31): return 'dec_mult_old'
    if isf(l[i],0.8) and i>2 and isf(l[i-2],1.3): return 'dec_mult_mid'
    if isf(l[i],31) and i+1<len(l) and l[i+1].opcode.name=='blt.un.s': return 'attr_dec_age'
    if isf(l[i],0.04794521): return 'attr_dec_rate'
    if isf(l[i],0.005753425): return 'attr_dec_floor'
    if isf(l[i],0.6) and i>1 and op(l,i-1,'sub') and isf(l[i-2],31): return 'old_extra_slope'
import collections
for cls,name,f in(('GrowthPath','Own',own),('GrowthPath','Target',target),('Growth','Step',step)):
    l=ins(cls,name); c=collections.Counter(f(l,i) for i in range(len(l)) if l[i].opcode.name=='ldc.r4' and f(l,i))
    print(f'{cls}.{name}: {len(l)} ins ->',dict(c))
l=ins('Growth','Step')
for i in range(len(l)):
    if l[i].opcode.name=='ldc.r4' and step(l,i)=='dec_mult_mid': print('dec_mult_mid context:',[ (x.opcode.name,getattr(x.operand,'value',x.operand)) for x in l[i-4:i+2]])
