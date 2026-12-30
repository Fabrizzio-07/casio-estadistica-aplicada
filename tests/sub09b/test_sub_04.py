import os
"""R01-R05 numerical and route guards."""
import sys,unittest
from pathlib import Path
from scipy import linalg
import numpy as np
ROOT=Path(os.environ.get("SUB_TEST_RELEASE", Path(__file__).resolve().parents[2]/"src/micropython/SUB09B"))
sys.path.insert(0,str(ROOT))
import PC4CAL,RGSEL,FDATA,REGMATR,REG7CAL

class Regression(unittest.TestCase):
    def design(self):
        q=[[(-1.)**((i&j).bit_count()) for i in range(16)] for j in range(1,9)]
        x=q[:6]+[[(1+v)/2 for v in q[6]]]
        y=[3+sum((j+1)*x[j][i] for j in range(7))+.25*q[7][i] for i in range(16)]
        return y,x
    def test_r01_seven_and_isolation(self):
        y,x=self.design();m=REG7CAL.fit(y,x,True,7)
        xx=np.array([[1]+[col[i] for col in x] for i in range(16)])
        oracle=linalg.lstsq(xx,np.array(y))[0]
        np.testing.assert_allclose(m['beta'],oracle,atol=1e-9)
        np.testing.assert_allclose(m['inv'],np.linalg.inv(xx.T@xx),atol=1e-9)
        self.assertAlmostEqual(m['SSE'],1.)
        self.assertEqual(m['gl'],8)
        self.assertAlmostEqual(m['MSE'],.125)
        self.assertEqual(REGMATR.MAX_X,4)
        with self.assertRaises(ValueError):PC4CAL.fit(y,x)
        self.assertEqual(len(FDATA.columns('REG',(7,True,tuple((i+1,'x',None) for i in range(7))))),8)
        with self.assertRaises(ValueError):FDATA.columns('SER',(5,4,1,0.,'paso'))
    def test_r02_inverse_and_r03_hlg(self):
        y,x=self.design();m=REG7CAL.fit(y,x,True,7)
        a=REG7CAL.from_inverse(m['n'],7,True,m['inv'],m['XtY'],sum(v*v for v in y))
        np.testing.assert_allclose(a['beta'],m['beta'],atol=1e-8)
        row=[0.,0.,1.,1.,0.,0.,0.,0.]
        h=PC4CAL.hypothesis(m['beta'],m['cov'],m['gl'],[row],[0.])
        f=PC4CAL.ftest(h['t']**2,1,m['gl'],.05)
        self.assertAlmostEqual(f['F'],h['t']**2,places=8)
        self.assertAlmostEqual(f['p'],h['p'],places=8)
        bad=[r[:] for r in m['inv']];bad[0][0]*=2
        with self.assertRaises(ValueError):REG7CAL.from_inverse(m['n'],7,True,bad,m['XtY'],sum(v*v for v in y))
    def test_r05_all_subsets(self):
        y,x=self.design();chosen,cache,events=RGSEL.selection(y,x,'todos')
        self.assertIsNone(chosen)
        self.assertEqual(len(cache),128)
        self.assertEqual(sum(v is not None for k,v in cache.items() if k),127)
        self.assertFalse(any('X' in v for v in cache.values() if v))

if __name__=='__main__':unittest.main(verbosity=2)
