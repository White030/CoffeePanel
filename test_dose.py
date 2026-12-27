from pathlib import Path
import csv,tempfile,unittest
import bridge as b
from assist import Assist
class Popup:
    answer=None
    def __init__(self,w,bean,measured):self.measured=measured
    def close(self):self.closed=True
    def result(self):return self.answer
class TestDose(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        b.LOG=Path(tmp.name)
        self.s=b.Session()
        self.addCleanup(self.s.close)
        self.a=self.s.a=Assist(Popup)
        self.t=100
        self.feed(0,12)
    def feed(self,w,n=1,m='C'):
        for i in range(n):
            self.t+=.1
            self.s.packet(None,b'\x01\x02'+f'{round(w*100):+07d}'.encode()+b' g'+m.encode()+b'xyz\x95\r\n',self.t)
    def act(self,c=''):return self.a.action(c,self.t)
    def accept(self):
        self.feed(15,14)
        self.assertTrue(self.a.dialog.measured)
        self.a.dialog.answer='scale 15'
        self.assertEqual(self.act(),'T')
    def arm(self):
        self.accept()
        self.feed(0,12)
        self.assertEqual(self.a.phase,'armed')
    def test_full_cup(self):
        self.arm()
        for x in (.2,.5,.9,1.4,1.9):self.feed(x)
        self.assertEqual(self.act(),'R')
        self.assertEqual(self.act(),'')
        self.feed(2.3,1,'R')
        self.feed(45,30,'R')
        self.feed(105,30,'R')
        self.feed(165,30,'R')
        self.feed(225,30,'R')
        self.feed(225,2,'S')
        self.feed(225,2,'C')
        with next(b.LOG.glob('*.csv')).open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
        self.assertEqual(rows[-1]['timer'],'S')
        self.assertEqual(float(rows[-1]['weight_g']),225)
        self.assertEqual(float(rows[0]['elapsed_s']),0)
        self.assertTrue(any(float(r['weight_g'])==.5 for r in rows))
        self.assertTrue(all(r['dose_source']=='scale' and float(r['dose_g'])==15 for r in rows))
        self.assertEqual(self.a.dose,'')
    def test_bean_manual(self):
        self.feed(15.1,15)
        self.a.dialog.answer='bean'
        self.assertEqual(self.act(),'')
        self.feed(-25,6)
        self.feed(431,14)
        self.act('D')
        self.assertFalse(self.a.dialog.measured)
        self.a.dialog.answer='manual 14.9'
        self.assertEqual(self.act(),'T')
        self.assertEqual(self.a.fields(),[14.9,'manual',15.1])
    def test_native(self):
        from assist import Dialog
        self.a.factory=Dialog
        self.feed(15.3,15)
        token=self.a.dialog.token
        self.assertEqual(self.a.dialog.fields(),f' {token} 153 1')
        self.assertFalse(self.act('ok:old:153'))
        self.assertFalse(self.act(f'ok:{token}:0'))
        self.assertEqual(self.act(f'ok:{token}:153'),'T')
        self.assertEqual(self.a.fields(),[15.3,'scale',''])
        self.assertFalse(self.act(f'ok:{token}:153'))
    def test_adjust(self):
        from assist import Dialog
        self.a.factory=Dialog
        self.act('D')
        self.assertEqual(self.a.dialog.tenths,150)
        self.assertFalse(self.a.dialog.measured)
        self.assertEqual(self.act(f'ok:{self.a.dialog.token}:152'),'T')
        self.assertEqual(self.a.fields(),[15.2,'manual',''])
    def test_native_ignore(self):
        from assist import Dialog
        self.a.factory=Dialog
        self.feed(14.9,18)
        self.assertFalse(self.act(f'ignore:{self.a.dialog.token}:149'))
        self.assertIsNone(self.a.dialog)
        self.feed(14.9,25)
        self.assertIsNone(self.a.dialog)
    def test_native_bean_and_powder(self):
        from assist import Dialog
        self.a.factory=Dialog
        self.feed(15,15)
        self.assertFalse(self.act(f'bean:{self.a.dialog.token}:150'))
        self.feed(-20,6)
        self.feed(0,16)
        self.feed(14.9,16)
        self.assertEqual(self.act(f'ok:{self.a.dialog.token}:149'),'T')
        self.assertEqual(self.a.fields(),[14.9,'scale',15])
    def test_prompt_range(self):
        for value in (11.9,12,15,20,20.1,25.3):
            with self.subTest(value=value):
                self.a.cancel()
                self.feed(0,15)
                self.feed(value,16)
                self.assertEqual(bool(self.a.dialog),12<=value<=20)
                self.assertEqual(self.act(),'')
    def test_larger_dose_manual(self):
        self.feed(25.3,16)
        self.assertIsNone(self.a.dialog)
        self.act('D')
        self.assertTrue(self.a.dialog.measured)
        self.a.dialog.answer='scale 25.3'
        self.assertEqual(self.act(),'T')
        self.assertEqual(self.a.dose,25.3)
    def test_manual_reopen(self):
        self.a.cancel()
        self.feed(25.3,16)
        self.assertIsNone(self.a.dialog)
        self.act('D')
        self.assertTrue(self.a.dialog.measured)
    def test_rinse(self):
        for i in range(1,200):
            self.feed(i*.25)
            self.assertEqual(self.act(),'')
        self.assertIsNone(self.a.dialog)
    def test_reject(self):
        self.feed(14.9,20)
        self.a.dialog.answer='ignore'
        self.assertFalse(self.act())
        self.feed(14.9,20)
        self.assertIsNone(self.a.dialog)
    def test_stale(self):
        self.feed(15,14)
        d=self.a.dialog
        d.answer='scale 15'
        self.feed(20)
        self.assertTrue(d.closed)
        self.assertFalse(self.act())
    def test_no_zero(self):
        self.accept()
        self.feed(15,40)
        self.assertFalse(self.act())
        self.assertFalse(self.a.phase)
    def test_drift_tap_cancel(self):
        self.arm()
        for y in [.1,.2,.1,0,1.5,1.5,1.5,1.5,1.5,0]:
            self.feed(y)
            self.assertFalse(self.act())
        self.act('X')
        for y in range(8):self.feed(y)
        self.assertFalse(self.act())
    def test_gap(self):
        self.arm()
        self.t+=3
        self.feed(3)
        self.assertFalse(self.a.phase)
    def test_lift(self):
        self.arm()
        self.feed(-70)
        self.assertFalse(self.a.phase)
    def test_no_repeat(self):
        self.arm()
        for y in range(8):self.feed(y)
        self.assertEqual(self.act(),'R')
        self.feed(12,30)
        self.assertFalse(self.act())
        self.assertFalse(self.a.phase)
    def test_manual_only(self):
        self.feed(15,15)
        self.assertEqual(self.act('R'),'R')
        self.assertIsNone(self.a.dialog)
        self.feed(20,8,'R')
        self.assertFalse(self.act('D'))
        self.assertIsNone(self.a.dialog)
    def test_more_powder(self):
        from assist import Dialog
        self.a.factory=Dialog
        self.feed(12.5,15)
        first=self.a.dialog.token
        self.feed(13.4,4)
        self.assertIsNone(self.a.dialog)
        self.feed(14.9,15)
        self.assertIsNotNone(self.a.dialog)
        self.assertNotEqual(first,self.a.dialog.token)
        self.assertEqual(self.a.dialog.tenths,149)
        self.assertEqual(self.act(f'ok:{first}:125'),'')
        self.assertEqual(self.act(f'ok:{self.a.dialog.token}:149'),'T')
    def test_small_topup(self):
        self.feed(14.6,15)
        self.feed(14.9,15)
        self.assertAlmostEqual(self.a.ref,14.9)
        self.assertIsNotNone(self.a.dialog)
    def test_last_moment_motion(self):
        self.feed(14.9,15)
        self.feed(15.1)
        self.feed(14.8)
        self.a.dialog.answer='scale 14.9'
        self.assertEqual(self.act(),'')
        self.feed(15,16)
        self.assertIsNotNone(self.a.dialog)
        self.assertEqual(self.a.ref,15)
    def test_reject_after_reprompt(self):
        self.feed(12.1,15)
        self.feed(15.2,15)
        self.assertIsNotNone(self.a.dialog)
        self.a.dialog.answer='ignore'
        self.act()
        self.feed(16,22)
        self.assertIsNone(self.a.dialog)
        self.feed(0,15)
        self.feed(15,16)
        self.assertIsNotNone(self.a.dialog)
    def test_cancel_and_expiry(self):
        self.feed(15,15)
        self.act('X')
        self.feed(15.2,16)
        self.assertIsNone(self.a.dialog)
        self.feed(0,15)
        self.feed(15,15)
        self.a.until=self.t+.2
        self.feed(15,24)
        self.assertIsNone(self.a.dialog)
    def test_outside_range(self):
        self.feed(13,15)
        self.feed(25.3,18)
        self.assertIsNone(self.a.dialog)
        self.feed(15,18)
        self.assertIsNone(self.a.dialog)
    def test_brief_overshoot(self):
        self.feed(12.1,15)
        self.feed(24,2)
        self.feed(14.9,16)
        self.assertIsNotNone(self.a.dialog)
    def test_rearm_is_not_tare(self):
        self.feed(12.4,14)
        for x in [13.2,14.2,14.9]:
            self.feed(x,15)
            self.assertEqual(self.act(),'')
        self.assertEqual(self.a.phase,'')
        self.assertEqual(self.a.dose,'')
        self.assertIsNotNone(self.a.dialog)
if __name__=='__main__':unittest.main()
