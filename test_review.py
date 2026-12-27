from pathlib import Path
import unittest,tempfile
import review

def record(path,n,drop=False):
    points=['elapsed_s,weight_g,dose_g']
    for i in range(150*n):
        w=(i//150)*50+min(100,i%150)*.5
        points.append(f'{i/10},{w},15')
    if drop:
        for i in range(20):points.append(f'{15*n+i/10},0,15')
    path.write_text('\n'.join(points),'ascii')

class TestReview(unittest.TestCase):
    def test_records(self):
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder)
            p=d/'20250102-110000-1.csv'
            record(p,5,True)
            record(d/'20250102-100000-2.csv',3)
            record(d/'20250101-100000-3.csv',1)
            record(d/'20250103-100000-4.csv',0)
            (d/'20250103-100000-5.csv').write_text('bad\nrecord')
            self.assertEqual(review.cup(p,set()).split()[3],'1')
            (d/'review-lifts.txt').write_text(p.stem)
            review.build(d,d)
            rows=(d/'review.dat').read_text().splitlines()
            self.assertEqual(len(rows),3)
            self.assertEqual([x.split()[5] for x in rows],['5','3','1'])
            self.assertEqual(rows[0].split()[3],'2')
            self.assertEqual(rows[1].split()[3],'0')
            self.assertEqual(list(map(float,rows[0].split()[8:12])),[50,50,5,5])
            self.assertAlmostEqual(float(rows[0].split()[51]),4.9)
    def test_empty(self):
        self.assertIsNone(review.analyze([(i*.1,0) for i in range(90)]))
        self.assertIsNone(review.analyze([(i*.1,55 if i>5 else 0) for i in range(90)]))
if __name__=='__main__':unittest.main()
