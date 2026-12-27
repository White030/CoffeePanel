"""Simulate the full UI message path without radio or installed skin."""
import asyncio, tempfile, csv
from pathlib import Path
import bridge as b
from types import SimpleNamespace as NS
class Scanner:
    def __init__(self,cb):self.cb=cb
    async def __aenter__(self):
        self.cb(NS(name='FELICITA',address='test'),NS(local_name='FELICITA',service_uuids=['0000ffe0-example']))
    async def __aexit__(self,*a):pass
class Client:
    def __init__(self,*a,**k):
        self.is_connected=True
        self.services=self
    def get_service(self,*a):return self
    get_characteristic=get_service
    async def __aenter__(self):return self
    async def __aexit__(self,*a):self.is_connected=False
    async def start_notify(self,ch,cb):sim.cb=cb
    async def write_gatt_char(self,ch,cmd,response):
        sim.commands.append(cmd)
        if cmd==b'T':sim.w=0
        elif cmd==b'R':sim.mode='R'
sim=NS(w=0,mode='C',commands=[],cb=None)
async def play():
    while not sim.cb:await asyncio.sleep(.1)
    async def feed(n,delta=0):
        for _ in range(n):
            sim.w+=delta
            sim.cb(None,b'\x01\x02'+f'{sim.w:+07d}'.encode()+b' g'+sim.mode.encode()+b'xyz\x95\r\n')
            await asyncio.sleep(.1)
    await feed(9)
    sim.w=1250
    await feed(14)
    old=(b.SKIN/'status.dat').read_text().split()
    assert old[1]=='confirm' and old[8]=='125'
    sim.w=1500
    await feed(14)
    fields=(b.SKIN/'status.dat').read_text().split()
    assert fields[1]=='confirm' and fields[8]=='150' and not sim.commands
    assert old[7]!=fields[7]
    (b.SKIN/'request').write_text(f'ok:{old[7]}:125')
    await feed(4)
    assert not sim.commands and ' confirm ' in (b.SKIN/'status.dat').read_text()
    (b.SKIN/'request').write_text(f'ok:{fields[7]}:150')
    await feed(16)
    def status():return (b.SKIN/'status.dat').read_text()
    assert ' armed ' in status() and status().endswith(' dose=150')
    await feed(10,50)
    assert sim.commands==[b'T',b'R']
    assert ' R ' in status() and status().endswith(' dose=150')
    sim.mode='S'
    await feed(5)
    assert ' S ' in status() and status().endswith(' dose=150')
    sim.mode='C'
    await feed(5)
    assert ' C ' in status() and ' dose=' not in status()
    (b.SKIN/'pulse').unlink()
async def run():
    b.BleakScanner=Scanner;b.BleakClient=Client
    with tempfile.TemporaryDirectory() as d:
        b.SKIN=b.LOG=Path(d)
        (b.SKIN/'pulse').touch()
        await asyncio.wait_for(asyncio.gather(play(),b.main()),17)
        with next(b.LOG.glob('*.csv')).open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
        assert rows[-1]['timer']=='S' and float(rows[-1]['dose_g'])==15 and float(rows[0]['weight_g'])<1
        print('native protocol OK',sim.commands,len(rows))
if __name__=='__main__':asyncio.run(run())
