import sys,struct
from minidump.minidumpfile import MinidumpFile
f=sys.argv[1]; m=MinidumpFile.parse(f)
print('modules',len(m.modules.modules))
mods=sorted([(x.baseaddress,x.baseaddress+x.size,x.name.split('\\')[-1]) for x in m.modules.modules])
def which(a):
    for lo,hi,n in mods:
        if lo<=a<hi: return f'{n}+0x{a-lo:x}'
ex=m.exception.exception_records[0] if m.exception and m.exception.exception_records else None
if ex:
    e=ex.ExceptionRecord; print('exception code',hex(e.ExceptionCode.value if hasattr(e.ExceptionCode,'value') else int(str(e.ExceptionCode)) if str(e.ExceptionCode).isdigit() else 0)+' '+str(e.ExceptionCode),'addr',hex(e.ExceptionAddress),which(e.ExceptionAddress),'thread',ex.ThreadId)
    print('params',[hex(x) for x in e.ExceptionInformation[:3]])
tid=ex.ThreadId if ex else None
th=[t for t in m.threads.threads if t.ThreadId==tid][0]
ctx=th.ContextObject
print('RIP',hex(ctx.Rip),which(ctx.Rip),'RSP',hex(ctx.Rsp))
# registers that point into modules
for r in ['Rax','Rbx','Rcx','Rdx','Rsi','Rdi','R8','R9','R10','R11','R12','R13','R14','R15']:
    v=getattr(ctx,r); w=which(v); print(' ',r,hex(v),w or '')
rdr=m.get_reader()
try:
    sp=ctx.Rsp; data=rdr.read(sp,0x4000) if hasattr(rdr,'read') else None
except Exception as e: data=None; print('stack read fail',e)
if data is None:
    seg=[s for s in m.memory_segments_64.memory_segments if s.start_virtual_address<=ctx.Rsp<s.start_virtual_address+s.size][0]
    off=ctx.Rsp-seg.start_virtual_address
    import mmap
    with open(f,'rb') as fh: fh.seek(seg.start_file_address+off); data=fh.read(0x6000)
print('--- return-address scan of the faulting thread stack (module+offset):')
seen=0
for i in range(0,len(data)-8,8):
    v=struct.unpack_from('<Q',data,i)[0]; w=which(v)
    if w and not w.startswith(('ntdll','KERNEL','kernel')): print(f'  [{i//8:4d}] {w}'); seen+=1
    if seen>45: break
