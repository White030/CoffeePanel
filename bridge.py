"""CoffeePanel 1.4. Local BLE reader and operator, no network."""
import sys,asyncio,time,os,csv,statistics
from pathlib import Path
from collections import deque
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'vendor'))
from assist import Assist
from bleak import BleakClient,BleakScanner

SKIN=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'CoffeePanel'/'@Resources'
LOG=ROOT/'records'
def decode(b):
    if len(b)!=18 or b[:2]!=b'\x01\x02' or b[-2:]!=b'\r\n' or b[2] not in (43,45) or not b[3:9].isdigit() or b[9:11]!=b' g':return
    return int(b[2:9])/100,chr(b[11]),b[15]

class Session:
    def __init__(self):
        self.a=Assist()
        self.samples=deque(maxlen=20)
        self.bat=deque(maxlen=25)
        self.last=0
        self.w=self.flow=self.elapsed=0
        self.mode='-'
        self.file=None
        self.pending=''
        self.issue=''
        self.origin=None
    def close(self):
        if self.file:self.file.close()
        self.file=None
    def packet(self,_,b,now=None):
        v=decode(b)
        if v is None:return
        t=time.monotonic() if now is None else now
        w,m,bat=v
        if m not in 'RSC':m='-'
        if 100<=bat<=200:self.bat.append(bat)
        if self.last and (t-self.last>1 or w-self.w < -1 or abs(w-self.w)>max(6,45*(t-self.last))):
            self.samples.clear()
        self.w,self.last=w,t
        self.samples.append((t,w))
        while self.samples and self.samples[0][0]<t-.85:self.samples.popleft()
        a=self.samples
        self.flow=0
        if t-a[0][0]>.20 and max(x[1] for x in list(a)[-4:])-min(x[1] for x in list(a)[-4:])>.05:
            mt=sum(x[0] for x in a)/len(a)
            self.flow=max(0,sum((s-mt)*(g-w) for s,g in a)/sum((s-mt)**2 for s,g in a))
        self.a.sample(t,w,m)
        self.a.cache(t,w,self.flow)
        was=self.mode
        if m!=was:
            if was=='R':self.elapsed+=t-self.start
            if m=='C':
                self.close()
                self.elapsed=0
                self.origin=None
            if m=='R':
                self.start=t
                if self.origin is None:
                    self.origin=t
                    try:
                        LOG.mkdir(exist_ok=True)
                        self.file=(LOG/(time.strftime('%Y%m%d-%H%M%S')+'-'+str(time.time_ns()%1000000)+'.csv')).open('x',newline='',encoding='utf-8-sig')
                        self.writer=csv.writer(self.file)
                        self.writer.writerow(['timestamp_ms','elapsed_s','weight_g','flow_g_s','timer','dose_g','dose_source','bean_g'])
                        self.a.prelude(self.writer,t)
                        self.flush=t
                    except OSError:self.issue='disk'
            self.mode=m
        if self.file and (m=='R' or was=='R'):
            try:
                self.writer.writerow([int(time.time()*1000),round(self.seconds(t)+self.a.delta,3),w,round(self.flow,2),m,*self.a.fields()])
                if m!='R' or t-self.flush>=1:self.file.flush();self.flush=t
            except OSError:self.issue='disk';self.close()
        if (self.pending=='T' and abs(w)<.11) or (self.pending==m and m in 'RSC'):
            self.pending=''
    def seconds(self,t):
        return self.elapsed+(t-self.start if self.mode=='R' else 0)
    def battery(self):
        if not self.bat:return '-'
        return str(max(0,min(100,round((statistics.median(self.bat)-129)*100/29))))

def publish(state,s=None):
    t=time.monotonic()
    if s:
        if s.pending and t>s.deadline:
            s.pending='';s.issue='failed'
            if s.mode=='C':s.a.cancel()
        if state=='live':
            state={'armed':'armed','trigger':'armed','zero':'zero','starting':'starting'}.get(s.a.phase,s.a.note or state)
        state=s.issue or ('busy' if s.pending else state)
        msg=f'{state} {s.w:.1f} {s.flow:.1f} {int(s.seconds(t))} {s.mode} {s.battery()}'
        if state=='confirm' and s.a.dialog:msg+=s.a.dialog.fields()
        elif s.a.dose!='':msg+=f' dose={round(s.a.dose*10)}'
    else:msg=f'{state} - - 0 - -'
    if msg==getattr(publish,'last',None) and t-publish.at<4:return
    tmp=SKIN/'status.tmp'
    try:
        tmp.write_text(str(int(time.time()))+' '+msg,encoding='ascii')
        os.replace(tmp,SKIN/'status.dat')
        publish.last=msg;publish.at=t
    except OSError:pass

def alive():
    try:return time.time()-(SKIN/'pulse').stat().st_mtime<16
    except OSError:return False

def command():
    p=SKIN/'request'
    try:
        raw=p.read_text('ascii').strip()
        if not raw:return ''
        age=time.time()-p.stat().st_mtime
        p.unlink()
        return raw if age<3 or raw in ('off','on') else ''
    except OSError:return ''

async def main():
    enabled=True
    state='scan'
    while alive():
        cmd=command()
        if cmd=='off':enabled=False
        if cmd=='on':enabled=True
        if not enabled:
            publish('off')
            while alive():
                await asyncio.sleep(.3)
                if not (SKIN/'status.dat').exists() or time.time()-(SKIN/'status.dat').stat().st_mtime>6:publish('off')
                if command()=='on':enabled=True;break
            continue
        publish(state)
        s=Session()
        try:
            found={}
            def discover(d,a):
                if (a.local_name or d.name)=='FELICITA' and any(x.startswith('0000ffe0-') for x in a.service_uuids):found[d.address]=d
            async with BleakScanner(discover) as scanner:
                for i in range(20):
                    await asyncio.sleep(.2)
                    if command()=='off':enabled=False;break
                    if not alive():return
                    if found and i>=5:break
            if not enabled:continue
            if len(found)!=1:
                state='many' if found else 'scan'
                for _ in range(16):
                    if command()=='off':enabled=False;break
                    await asyncio.sleep(.25)
                continue
            publish('link')
            async with BleakClient(next(iter(found.values())),timeout=8) as c:
                ch=c.services.get_service('ffe0').get_characteristic('ffe1')
                await c.start_notify(ch,s.packet)
                since=time.monotonic()
                state='scan'
                while c.is_connected and alive():
                    t=time.monotonic()
                    cmd=command()
                    if cmd=='off':enabled=False;break
                    if t-(s.last or since)>3:break
                    if not s.last or t-s.last>1:
                        if s.mode=='C':s.a.cancel('interrupted')
                        publish('link')
                    else:
                        if not s.pending or cmd=='X':
                            if cmd in ('X','D') and s.issue!='disk':s.issue=''
                            cmd=s.a.action(cmd,t)
                        if cmd in ('T','R','S','C') and not s.pending and not (cmd=='C' and s.mode=='R'):
                            if cmd=='T':s.samples.clear()
                            if s.issue!='disk':s.issue=''
                            s.pending=cmd;s.deadline=t+2
                            await asyncio.wait_for(c.write_gatt_char(ch,cmd.encode(),response=True),2)
                        publish('live',s)
                    await asyncio.sleep(.18)
        except Exception:
            state='retry'
            publish(state)
            await asyncio.sleep(1.2)
        finally:
            s.a.dismiss()
            s.close()
    publish('off')

if __name__=='__main__':
    import ctypes
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateMutexW.restype=ctypes.c_void_p
    lock=k.CreateMutexW(None,False,'Local\\CoffeePanelFelicita1226')
    if lock and ctypes.get_last_error()!=183:asyncio.run(main())

