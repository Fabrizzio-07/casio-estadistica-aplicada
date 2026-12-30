import os
"""Independent numerical and navigation checks for SUB 01B."""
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
import SUBPLAN as P
import SUBPEAR as H


def console(keys):
    source=iter(keys)
    output=io.StringIO()
    def answer(prompt=""):
        return next(source)
    FINUI._session=None
    FINUI._paused=None
    with patch("builtins.input",answer),contextlib.redirect_stdout(output):
        runpy.run_path(str(RELEASE/"FININI.py"),run_name="__main__")
    return output.getvalue()


class Planning(unittest.TestCase):
    def test_p01_alternative_and_domains(self):
        self.assertEqual(P.proposal(160,"left"),(152.,8.))
        self.assertEqual(P.proposal(160,"left",delta=2),(158,2))
        for args in ((0,"left"),(.98,"right","proportion")):
            with self.assertRaises(ValueError):
                P.proposal(*args)

    def test_p02_margin_fpc_census_and_enumeration(self):
        self.assertEqual(P.margin_size(.25,.01,.01,1500),1376)
        self.assertGreater(stats.norm.isf(.005)*P.se(.25,1375,1500),.01)
        self.assertLessEqual(stats.norm.isf(.005)*P.se(.25,1376,1500),.01)
        self.assertEqual(P.margin_size(.25,0,.05,1500),1500)
        population=range(8)
        means=[sum(sample)/3 for sample in itertools.combinations(population,3)]
        empirical=sum((x-3.5)**2 for x in means)/len(means)
        self.assertAlmostEqual(empirical,1.25)
        self.assertAlmostEqual(P.se(5.25,3,8)**2,empirical)
        self.assertAlmostEqual(P.se(6,3,8,"N")**2,empirical)

    def test_p03_exam_power_and_minimal_size(self):
        result=P.normal_power(160,158,9,36,.01,"left",400)
        self.assertAlmostEqual(result["cuts"][0],158.88901318084,places=8)
        self.assertAlmostEqual(result["power"],.96866649875,places=8)
        size=P.power_size(160,158,9,.01,.15,"left",400)
        self.assertEqual(size["n"],24)
        self.assertLess(P.normal_power(160,158,9,23,.01,"left",400)["power"],.85)
        self.assertEqual(200+5*size["n"],320)

    def test_p04_exact_binomial_and_two_sample(self):
        result=P.binomial_power(10,.5,.8,.05,"right")
        self.assertEqual((result["lower"],result["upper"]),(None,9))
        self.assertAlmostEqual(result["attained"],11/1024)
        self.assertAlmostEqual(result["power"],stats.binom.sf(8,10,.8))
        estimate=P.pair_power(0,2,9,16,36,42,.05,"right",400,500)
        se=math.sqrt(9/36*(400-36)/399+16/42*(500-42)/499)
        self.assertAlmostEqual(estimate["se"],se)
        prop=P.proportion_power(.5,.6,100,.05,"right")
        cutoff=.5+stats.norm.isf(.05)*math.sqrt(.25/100)
        self.assertAlmostEqual(prop["power"],
                               stats.norm.sf((cutoff-.6)/math.sqrt(.24/100)))
        size=P.binomial_size(.5,.8,.05,.7,"right",80)
        self.assertGreaterEqual(size["power"],.3)
        self.assertTrue(all(P.binomial_power(n,.5,.8,.05,"right")["power"]<.3
                            for n in range(1,size["n"])))
        n1,n2,error=P.pair_margin_size(9,16,.5,.5,.05)
        self.assertEqual(n2,math.ceil(n1*.5))
        self.assertLessEqual(error,.5)
        self.assertGreater(stats.norm.isf(.025)*math.sqrt(9/(n1-1)+16/math.ceil((n1-1)*.5)),.5)


class Pearson(unittest.TestCase):
    def test_c01_exam_tables(self):
        table=((117,109,59),(45,45,26),(25,31,31),(17,14,4),
               (30,33,25),(46,48,45))
        result=H.contingency(table)
        oracle=stats.chi2_contingency(table,correction=False)
        self.assertAlmostEqual(result["stat"],oracle.statistic)
        self.assertAlmostEqual(result["p"],oracle.pvalue)
        self.assertEqual(result["df"],10)
        self.assertAlmostEqual(result["stat"],17.6684446943,places=7)
        candidate=((117,109,59),(163,171,131))
        result=H.contingency(candidate)
        self.assertAlmostEqual(result["stat"],5.69813753398777)
        self.assertAlmostEqual(result["p"],stats.chi2.sf(result["stat"],2))

    def test_c02_adjusted_binomial_and_grouping(self):
        observed=(1,7,19,28,33,12)
        expected,p,adjusted=H.binomial_expected(observed,5)
        self.assertEqual(H.propose_groups(expected),((0,1),(2,),(3,),(4,),(5,)))
        result=H.gof(observed,expected,adjusted,groups=((0,1),(2,),(3,),(4,),(5,)))
        self.assertAlmostEqual(p,.642)
        self.assertAlmostEqual(result["stat"],2.1428963203)
        self.assertAlmostEqual(result["p"],stats.chi2.sf(result["stat"],3))
        self.assertEqual(sum(o for o,_ in result["rows"]),100)
        self.assertIsNone(H.gof(observed,expected,adjusted)["p"])

    def test_c03_exponential_adjustment_and_no_false_p(self):
        edges=(0.,1.,float("inf"))
        expected=H.exponential_expected(12,edges,1.5)
        result=H.gof((6,6),expected,1)
        self.assertEqual(result["df"],0)
        self.assertIsNone(result["p"])
        with self.assertRaises(ValueError):
            H.gof((4,8),(6,5),1)

    def test_c04_fisher_and_zero_margin(self):
        self.assertAlmostEqual(H.fisher_2x2(((0,5),(5,0))),1/126)
        self.assertAlmostEqual(H.fisher_2x2(((0,5),(5,0))),
                               stats.fisher_exact(((0,5),(5,0))).pvalue)
        with self.assertRaises(ValueError):
            H.contingency(((0,5),(0,5)))
        result=H.contingency(((0,5),(5,0)),kind="homogeneidad")
        self.assertIsNone(result["p"])
        self.assertEqual(result["kind"],"homogeneidad")


class Navigation(unittest.TestCase):
    def test_power_from_finini(self):
        out=console(("9","1","1",".01","2","160","2","158","0","1",
                     "9","2","400","36","1","f","f","f","0",
                     "12","1","Potencia","0","0","0","1"))
        self.assertIn("PLAN Y PEARSON",out)
        self.assertIn("Antes de calcular",out)
        self.assertIn("Potencia 0.96866649"," ".join(out.split()))
        self.assertIn("Guardado #1",out)

    def test_pearson_table_from_finini(self):
        out=console(("9","5","","1","2","2","0","5","5","0","0","1",
                     "1","1","f","f","f","f","f","f","f","f","0","0","0","0","1"))
        self.assertIn("Fisher exacta [A]"," ".join(out.split()))
        self.assertIn("0.007936507937",out)


if __name__=="__main__":
    unittest.main(verbosity=2)
