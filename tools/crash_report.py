"""Read the newest Windows crash dump of EsportsManager.exe and print a short report (needs: pip install minidump).
Usage: py -3 crash_report.py [dump] -> writes crash_report.txt next to this script."""
import sys,os,glob,struct,datetime
from minidump.minidumpfile import MinidumpFile
D=os.path.expandvars(r'%LOCALAPPDATA%\CrashDumps'); LOG=r'D:\Games\Esports Manager 2026\BepInEx\LogOutput.log'
dump=sys.argv[1] if len(sys.argv)>1 else max(glob.glob(D+r'\EsportsManager*.dmp'),key=os.path.getmtime)
m=MinidumpFile.parse(dump); out=[]; P=lambda *a: out.append(' '.join(str(x) for x in a))
mods=sorted([(x.baseaddress,x.baseaddress+x.size,x.name.split('\\')[-1]) for x in m.modules.modules])
def which(a):
    for lo,hi,n in mods:
        if lo<=a<hi: return f'{n}+0x{a-lo:x}'
ex=m.exception.exception_records[0]; e=ex.ExceptionRecord
P('dump:',dump,datetime.datetime.fromtimestamp(os.path.getmtime(dump)).strftime('%H:%M:%S'))
P('exception:',e.ExceptionCode,'at',which(e.ExceptionAddress) or hex(e.ExceptionAddress))
th=[t for t in m.threads.threads if t.ThreadId==ex.ThreadId][0]; ctx=th.ContextObject
rd=m.get_reader().get_buffered_reader(); rd.move(ctx.Rsp); data=b''
try: data=rd.read(0x8000)
except Exception: 
    for n in (0x4000,0x2000,0x1000,0x400):
        try: rd.move(ctx.Rsp); data=rd.read(n); break
        except Exception: pass
frames=[]
for i in range(0,len(data)-8,8):
    w=which(struct.unpack_from('<Q',data,i)[0])
    if w and not w.lower().startswith(('ntdll','kernel')) and (not frames or frames[-1]!=w): frames.append(w)
P('call chain (return addresses on the faulting thread, deepest first):'); P('  '+' <- '.join(frames[:40]))
names={f.split('+')[0].lower() for f in frames}
P('involved modules:',', '.join(sorted(names)))
P('reading:','JIT compiler crashed (clrjit/coreclr) while compiling managed code' if 'clrjit.dll' in names else 'native crash outside the JIT',
  '| managed regex code on the stack' if 'system.text.regularexpressions.dll' in names else '','| game (il2cpp) code below' if 'gameassembly.dll' in names else '')
P('\nloaded non-system modules of interest:',', '.join(sorted({n for _,_,n in mods if any(k in n.lower() for k in('bepinex','harmony','mono','emskin','il2cpp','doorstop','winhttp'))}))[:300])
if os.path.exists(LOG):
    P('\nlast BepInEx log lines:'); P(''.join(open(LOG,encoding='utf-8',errors='replace').readlines()[-8:]))
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'crash_report.txt'),'w',encoding='utf-8').write('\n'.join(out)); print('\n'.join(out))
