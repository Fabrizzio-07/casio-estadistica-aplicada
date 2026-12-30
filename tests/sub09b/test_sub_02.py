import os
"""Independent acceptance cases N01-N05 and entry-point navigation."""
import contextlib
import io
import itertools
import math
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from scipy import stats

RELEASE=Path(os.environ.get("SUB_TEST_RELEASE", Path(__file__).resolve().parents[2]/"src/micropython/SUB09B"))
sys.path.insert(0,str(RELEASE))
import FINUI
import SUBSHAPE
import SUBKS
import SUBNP


def console(keys):
    values=iter(keys)
    output=io.StringIO()
    FINUI._session=None
    FINUI._paused=None
    with patch("builtins.input",lambda prompt="":next(values)),contextlib.redirect_stdout(output):
        runpy.run_path(str(RELEASE/"FININI.py"),run_name="__main__")
    return output.getvalue()


class Acceptance(unittest.TestCase):
    def test_n01_shape_and_degenerate(self):
        values=(0,0,0,1,4)
        result=SUBSHAPE.shape(values)
        mean=sum(values)/5
        sd=math.sqrt(sum((x-mean)**2 for x in values)/4)
        skew=sum(((x-mean)/sd)**3 for x in values)/5
        excess=sum(((x-mean)/sd)**4 for x in values)/5-3
        self.assertAlmostEqual(result["skew"],skew)
        self.assertAlmostEqual(result["excess"],excess)
        self.assertAlmostEqual(skew,.9237604307034)
        self.assertAlmostEqual(excess,-1.1333333333333)
        self.assertTrue(result["compatible"])
        with self.assertRaises(ValueError):
            SUBSHAPE.shape((2,2,2,2))
        with self.assertRaises(ValueError):
            SUBSHAPE.shape((1,2))

    def test_n02_fixed_and_uncalibrated_ks(self):
        values=(-1.4,-.6,0,.2,.3,1.5)
        fixed=SUBKS.calculate(values,parameters=(0,1))
        oracle=stats.kstest(values,stats.norm.cdf)
        self.assertAlmostEqual(fixed["D"],oracle.statistic)
        self.assertAlmostEqual(fixed["D"],.215421911144,places=9)
        self.assertIsNotNone(fixed["p"])
        self.assertLess(abs(fixed["p"]-oracle.pvalue),.04)
        for kwargs in ({"estimated":True},{"rounded":True},{"residuals":True},
                       {"discrete":True}):
            result=SUBKS.calculate(values,parameters=(0,1),**kwargs)
            self.assertIsNone(result["p"])
        self.assertIsNone(SUBKS.calculate((0,0,1,2,3),parameters=(0,1))["p"])
        self.assertIsNone(SUBKS.calculate((0,1,1,2,3),family="binomial",
                                           parameters=(3,.5))["p"])

    def test_n03_exact_runs_by_enumeration(self):
        bits=(1,1,1,0,0,1,0,0,0)
        result=SUBNP.runs(bits=bits)
        distribution=[]
        for ones in itertools.combinations(range(9),4):
            sequence=tuple(int(i in ones) for i in range(9))
            distribution.append(SUBNP.run_count(sequence))
        observed=4
        lower=sum(x<=observed for x in distribution)/126
        upper=sum(x>=observed for x in distribution)/126
        self.assertAlmostEqual(lower,33/126)
        self.assertAlmostEqual(upper,117/126)
        self.assertAlmostEqual(result["p"],2*min(lower,upper))
        self.assertEqual(result["stat"],4)

    def test_n03_threshold_continuity_and_cut_ties(self):
        exact=SUBNP.runs(n1=20,n2=21,r=21)
        normal=SUBNP.runs(n1=21,n2=21,r=22)
        self.assertIn("Exacta",exact["method"])
        self.assertIn("continuidad",normal["method"])
        z=(22-.5-normal["mean"])/math.sqrt(normal["variance"])
        self.assertAlmostEqual(normal["upper"],stats.norm.sf(z))
        cut=SUBNP.runs(values=(1,2,2,3,1,3),cut=2)
        self.assertEqual(cut["excluded"],2)
        self.assertEqual((cut["n1"],cut["n2"]),(2,2))

    def test_n04_signs_wilcoxon_zeros_ties(self):
        values=(-3,1,2,2,4,0)
        sign=SUBNP.signs(values)
        self.assertAlmostEqual(sign["p"],stats.binomtest(4,5,.5).pvalue)
        wil=SUBNP.wilcoxon(values)
        weights=wil["ranks"]
        total=sum(weights)
        observed=wil["wplus"]
        signed=[sum(weights[i] for i in range(5) if mask&(1<<i)) for mask in range(32)]
        oracle=2*min(sum(x<=observed for x in signed),
                     sum(x>=observed for x in signed))/32
        self.assertAlmostEqual(wil["p"],min(1,oracle))
        self.assertAlmostEqual(wil["p"],.4375)
        self.assertEqual(wil["zeros"],1)
        with self.assertRaises(ValueError):
            SUBNP.wilcoxon((0,0,0))

    def test_n04_mann_group_exchange(self):
        a=(1,2,2,5)
        b=(2,3,5,6)
        first=SUBNP.mann(a,b)
        swapped=SUBNP.mann(b,a)
        self.assertAlmostEqual(first["p"],.2857142857142857)
        self.assertAlmostEqual(first["p"],swapped["p"])
        self.assertAlmostEqual(first["u1"]+first["u2"],16)
        self.assertAlmostEqual(SUBNP.mann(a,b,"left")["p"],
                               SUBNP.mann(b,a,"right")["p"])
        big=SUBNP.mann(tuple(range(12)),tuple(range(12,25)),"right")
        self.assertIn("NORMAL",big["method"])
        self.assertAlmostEqual(big["p"],stats.norm.cdf(big["z"]),places=7)
        self.assertAlmostEqual(big["p_cc"],stats.norm.cdf(big["zc"]),places=7)

    def test_n05_kruskal_friedman_spearman(self):
        groups=((1,2,2),(3,4,5),(7,8,9))
        kw=SUBNP.kruskal(groups)
        self.assertAlmostEqual(kw["p"],1/280)
        self.assertAlmostEqual(kw["stat"],stats.kruskal(*groups).statistic)
        rows=((1,2,3),(2,3,1),(3,3,1),(1,2,3))
        fr=SUBNP.friedman(rows)
        self.assertAlmostEqual(fr["p"],7/12)
        self.assertAlmostEqual(fr["stat"],stats.friedmanchisquare(*zip(*rows)).statistic)
        sp=SUBNP.spearman((1,2,3),(1,2,3))
        self.assertAlmostEqual(sp["p"],2/6)
        self.assertEqual(sp["method"],"Permutacion exacta")
        five=SUBNP.spearman((1,2,3,4,5),(1,2,3,4,5))
        self.assertAlmostEqual(five["p"],2/120)
        self.assertIsNotNone(five["critical"][1])
        self.assertIsNone(SUBNP.spearman(tuple(range(9)),tuple(range(9)))["p"])

    def test_cancel_during_original_capture(self):
        out=console(("10","1","1","muestra","g","1","3","x",
                     "0","0","1"))
        self.assertIn("Fila 1/3",out)
        self.assertNotIn("Resultado SUB 02",out)

    def test_navigation_runs_counts_and_exact_tail(self):
        out=console(("10","3","2","4","4","5","","1","0","1",
                     "1","f","f","f","f","f","f","0","0","0","0","1"))
        self.assertIn("Rachas",out)
        self.assertIn("Exacta condicional"," ".join(out.split()))
        self.assertIn("0.5238095",out)

    def test_navigation_shape_help_and_library(self):
        keys=("10","1","1","muestra","g","1","5","a","0",
              "0","0","0","1","4","","0","1",
              "1","f","0","12","1","forma","0","0",
              "6","2","0","1","1","f","f","f","f","f","f","f","f","0","0","0","0","1")
        out=console(keys)
        self.assertIn("NORMALIDAD Y NP",out)
        self.assertIn("Ayuda de fila",out)
        self.assertIn("Antes de calcular",out)
        self.assertIn("Guardado #1",out)
        self.assertIn("AS 0.9237604"," ".join(out.split()))


if __name__=="__main__":
    unittest.main(verbosity=2)
