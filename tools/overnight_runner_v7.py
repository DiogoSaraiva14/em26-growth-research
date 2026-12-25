"""Overnight runner v2: uses the game's own skip-ahead (CalendarController.ClickContinue(true), via the EM26.ClickLogger plugin's call.req)
and falls back to the driver's single-day 'continue' when a skip makes no progress. Snapshots every 28 game days (census + copy of the latest autosave).
Stops on: STOP file, game closed, MAX_DAYS, 3 stalls in a row. Read-only apart from advancing time."""
import time,os,re,shutil,json,sys,ctypes,subprocess,datetime
BEP='D:/Games/Esports Manager 2026/BepInEx/'; REQ=BEP+'shots/cmd.req'; CALL=BEP+'shots/call.req'; LOG=BEP+'LogOutput.log'
SAVES='C:/Users/USER/AppData/LocalLow/NeuronaGames/EsportsManager/Save/'
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=HERE+'/snapshots_v4/'; os.makedirs(OUT,exist_ok=True)
MAX_DAYS=int(sys.argv[1]) if len(sys.argv)>1 else 100000; SNAP_EVERY=28; END=datetime.date.fromisoformat(os.environ.get('RUN_END','2028-01-01'))
ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)
def log(m):
    s=f"{datetime.datetime.now():%H:%M:%S} {m}"; print(s,flush=True); open(HERE+'/runner_v4.log','a',encoding='utf-8').write(s+'\n')
def game_up(): return 'EsportsManager.exe' in subprocess.run(['tasklist'],capture_output=True,text=True).stdout
def wait_gone(p,t=60):
    t0=time.time()
    while os.path.exists(p) and time.time()-t0<t: time.sleep(0.2)
def send(c): open(REQ,'w').write(c+'\n'); wait_gone(REQ)
def skip(): open(CALL,'w').write('CalendarController|ClickContinue|true\n'); wait_gone(CALL,10)
def tail(n=600): return open(LOG,encoding='utf-8',errors='ignore').read().split('\n')[-n:]
def state():
    send('state'); time.sleep(0.5)
    for l in reversed(tail(200)):
        if 'cmd: state - ' in l:
            m=re.search(r'(\d{4}-\d\d-\d\d)',l); return (datetime.date.fromisoformat(m.group(1)) if m else None),('day running' in l),l
    return None,False,''
def cmdlog(prefix,wait=6):
    send(prefix); time.sleep(wait)
    for l in reversed(tail(300)):
        if 'cmd: '+prefix.split()[0] in l: return l
def latest_slot():
    best=None
    for d in os.listdir(SAVES):
        p=SAVES+d+'/SlotData.mpack'
        if os.path.exists(p) and (best is None or os.path.getmtime(p)>os.path.getmtime(best)): best=p
    return best
def last_autosave_date():
    for l in reversed(tail(400)):
        m=re.search(r'autosave: saved.*game date (\d{4}-\d\d-\d\d)',l)
        if m: return m.group(1)
def game_mem():
    try:
        import subprocess
        return subprocess.run(['powershell','-NoProfile','-Command',"'{0:n1}' -f ((Get-Process EsportsManager).PrivateMemorySize64/1GB)"],capture_output=True,text=True,timeout=20).stdout.strip()+' GB'
    except Exception: return '?'
def snapshot(d):
    sd=OUT+str(d)+'/'; os.makedirs(sd,exist_ok=True)
    open(sd+'census.txt','w',encoding='utf-8').write('\n'.join(filter(None,[cmdlog('growth census'),cmdlog('staffcensus',8)]))+'\n')
    time.sleep(6)   # let a background autosave finish
    s=latest_slot()
    if s and shutil.disk_usage(HERE).free>8e9:
        shutil.copy2(s,sd+'SlotData.mpack'); open(sd+'autosave_date.txt','w').write(f'career date at snapshot {d}; latest autosave game date {last_autosave_date()}\n')
    log(f'snapshot {d} done (latest autosave {last_autosave_date()}), game memory {game_mem()}')
attempts={}
def settled_count(): return open(LOG,encoding='utf-8',errors='ignore').read().count('growthv2: stop settled')
def unblock(d):
    """Continue is OFF and the date is not moving: pressing Continue makes the mod open whatever holds it (the log says 'Continue held by X').
    If it is an email, answer it with the open email's main button."""
    n=attempts.get(d,0)
    if n>=5: return False
    attempts[d]=n+1
    send('continue'); time.sleep(3)
    holder=next((m.group(1) for l in reversed(tail(80)) for m in [re.search(r'Continue held by (\w+)',l)] if m),'?')
    if holder=='Email':
        send('mailview'); time.sleep(0.8)
        subj=next((l.split('subject ')[1][:60] for l in reversed(tail(60)) if 'cmd: mailview' in l and 'subject' in l),'?')
        send('mailpress'); time.sleep(3)
        pressed=next((l.split('cmd: mailpress - ')[1][:60] for l in reversed(tail(40)) if 'cmd: mailpress' in l),'?')
        log(f'unblocked {d} (try {n+1}): held by Email {subj} -> {pressed}')
    else:
        log(f'blocked at {d} (try {n+1}): held by {holder} - closing popups')
        for c in ('closepre','closepost','closematch'): send(c); time.sleep(2.5)
    return True
d0,_,_=state(); start=d0; last_snap=d0; jumps=0; stalls=0; log(f'v2 start {d0}, max {MAX_DAYS} game days')
while True:
    if os.path.exists(HERE+'/STOP'): log('STOP file found - ending'); break
    if not game_up(): log('game not running - ending'); break
    d,running,line=state()
    if d is None: time.sleep(5); continue
    if d>=END: log(f'reached {END} ({d}) - ending'); break
    if (d-start).days>=MAX_DAYS: log(f'reached {MAX_DAYS} days ({d})'); break
    if running: time.sleep(1.0); continue
    if 'continue OFF' in line:
        # may just be the skip loop still working: give it 5 s before treating it as a block
        t=time.time(); moved=False
        while time.time()-t<5:
            time.sleep(1.5); dd,rr,ll=state()
            if dd!=d or 'continue OFF' not in ll: moved=True; break
        if moved: continue
        if unblock(d): time.sleep(2); continue
    if (d-last_snap).days>=SNAP_EVERY:
        try: snapshot(d)
        except Exception as e: log(f'snapshot {d} FAILED: {e!r} - carrying on')
        last_snap=d
    n0=settled_count(); skip(); t=time.time(); advanced=False
    while time.time()-t<45:
        time.sleep(1.0); d2,r2,l2=state()
        if d2 and d2!=d:
            # wait until the skip loop settles (date stable and not running for 3 polls)
            stable=0; last=d2
            # this plugin reports when the mod is done after a stop: wait for that line; without it, the old 3 quiet polls
            while n0 and settled_count()<=n0 and time.time()-t<600: time.sleep(0.5)
            while not n0 and stable<3 and time.time()-t<600:
                time.sleep(1.0); d3,r3,_=state()
                if d3==last and not r3: stable+=1
                else: stable=0; last=d3 or last
            advanced=True; break
    if not advanced:
        send('continue'); time.sleep(20)   # fall back to a single day
        d4,r4,_=state()
        if d4 and d4!=d: advanced=True
    jumps+=1; cur,_,_=state()
    json.dump(dict(date=str(cur),days_done=((cur or d)-start).days,jumps=jumps,time=str(datetime.datetime.now())),open(HERE+'/status_v4.json','w'))
    if jumps%25==0: log(f'jump {jumps}: {cur} ({((cur or d)-start).days} days done)')
    if advanced: stalls=0
    else:
        stalls+=1; send('shot'); log(f'STALL #{stalls} at {d}: {line[:160]}')
        if stalls>=3: log('3 stalls in a row - ending'); break
        time.sleep(120)
log('runner v2 ended')
