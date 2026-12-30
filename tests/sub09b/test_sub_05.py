import os
"""S01-S03 and X01-X03 checks on the candidate tree."""
import sys,unittest
from pathlib import Path
from scipy import stats
ROOT=Path(os.environ.get("SUB_TEST_RELEASE", Path(__file__).resolve().parents[2]/"src/micropython/SUB09B"))
sys.path.insert(0,str(ROOT))
import TCAL,TSCORE,TSREP,DESUM5

class Acceptance(unittest.TestCase):
    def test_s01_temporal_axis(self):
        origin,factor=TCAL.axis(0,6,1)
        self.assertEqual((origin,factor),(2.5,1))
        self.assertEqual([(i-origin)*factor for i in range(6)],[-2.5,-1.5,-.5,.5,1.5,2.5])
    def test_s02_moving(self):
        y=(1,2,3,4,5,6)
        self.assertEqual(TSCORE.moving(y,3),([2.,3.,4.,5.],[None,2.,3.,4.,5.,None]))
        simple,centered=TSCORE.moving(y,4)
        self.assertEqual(simple,[2.5,3.5,4.5])
        self.assertEqual(centered,[None,None,3.,4.,None,None])
    def test_s03_distinct_hypotheses(self):
        f={'F':3.,'crit':4.,'gl1':2,'gl2':12,'p':.1}
        for method,phrase in [('anova','medias'),('dummy','efectos')]:
            lines=TSREP.season(method,[5,5,5],f,[],.05,False)
            self.assertTrue(any(phrase in line for line in lines))
            self.assertIn('No inferir independencia de la p',lines)
    def test_x01_dca_and_x02_factorial_summaries(self):
        sc=22.486666667*2
        d=DESUM5.reconstruct(18,[('Trat',sc,2)],'SSE',15)
        self.assertAlmostEqual(d['rows'][0][4]['F'],22.486666667)
        self.assertAlmostEqual(d['rows'][0][4]['p'],stats.f.sf(22.486666667,2,15),places=7)
        f=DESUM5.reconstruct(18,[('A',87.44444,2),('B',.77778,2),('AB',26.55556,4)],'SST',151.778)
        self.assertAlmostEqual(f['SSE'],37.00022,places=5)
        self.assertEqual(f['df'],9)
        self.assertAlmostEqual(f['rows'][0][4]['F'],10.63507,places=4)
        self.assertIn('sin residuos',f['warning'])
    def test_x03_incompatible_summary(self):
        with self.assertRaises(ValueError):DESUM5.reconstruct(6,[('Trat',10.,2)],'SST',5.)
        with self.assertRaises(ValueError):DESUM5.reconstruct(3,[('Trat',1.,2)],'SSE',1.)

if __name__=='__main__':unittest.main(verbosity=2)
