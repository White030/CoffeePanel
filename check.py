import tempfile,csv
import bridge as b
from pathlib import Path
def frame(w,m):
 return b'\x01\x02'+f'{w:+07d}'.encode()+b' g'+m.encode()+b'xyz\x95\r\n'
with tempfile.TemporaryDirectory() as d:
 b.LOG=b.SKIN=Path(d)
 s=b.Session()
 assert b.decode(b'bad') is None
 assert b.decode(frame(-1250,'C'))[0]==-12.5
 for i in range(51):s.packet(None,frame(i*50,'R'),i*.1+10)
 assert abs(s.flow-5)<.01 and s.battery()=='69'
 s.packet(None,frame(2500,'S'),16)
 assert s.seconds(20)==6
 s.packet(None,frame(2500,'R'),21)
 assert s.seconds(23)==8
 s.packet(None,frame(2500,'S'),23)
 s.packet(None,frame(2500,'C'),24)
 assert s.seconds(25)==0 and not s.file
 rows=list(csv.reader(next(b.LOG.glob('*.csv')).open(encoding='utf-8-sig')))
 assert len(rows)==55 and rows[-1][1]=='8.0'
 b.publish('live',s)
 print((b.SKIN/'status.dat').read_text(),len(rows),'rows')
import asyncio
async def run():
    global sent
    sent=[]
    class Scanner:
        def __init__(self,callback):self.callback=callback
        async def __aenter__(self):
            from types import SimpleNamespace as Obj
            self.callback(Obj(name='FELICITA',address='fake'),Obj(local_name='FELICITA',service_uuids=['0000ffe0-xxx']))
        async def __aexit__(self,*a):pass
    class Client:
        def __init__(self,*a,**kw):self.services=self;self.is_connected=True
        async def __aenter__(self):return self
        async def __aexit__(self,*a):pass
        def get_service(self,x):return self
        def get_characteristic(self,x):return self
        async def start_notify(self,ch,cb):self.cb=cb;cb(None,frame(8120,'C'))
        async def write_gatt_char(self,ch,cmd,response):
            sent.append(cmd)
            self.cb(None,frame(0,'C' if cmd==b'T' else cmd.decode()))
    b.BleakScanner=Scanner
    b.BleakClient=Client
    with tempfile.TemporaryDirectory() as d:
        b.LOG=b.SKIN=Path(d)
        (b.SKIN/'pulse').touch()
        task=asyncio.create_task(b.main())
        await asyncio.sleep(1.55)
        for cmd in 'TRCSCro':
            (b.SKIN/'request').write_text(cmd)
            await asyncio.sleep(.26)
        assert sent==[b'T',b'R',b'S',b'C'],sent
        (b.SKIN/'request').write_text('off')
        await asyncio.sleep(.45)
        assert ' off ' in (b.SKIN/'status.dat').read_text()
        (b.SKIN/'pulse').unlink()
        await asyncio.wait_for(task,1)
        print('mock commands, reset guard, disconnect OK')
asyncio.run(run())
