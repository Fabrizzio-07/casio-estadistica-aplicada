import os
"""Numerical oracles and console regressions for SUB09B."""
import contextlib
import io
import math
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from scipy import stats

sys.path.insert(0,str(Path(os.environ.get("SUB_TEST_RELEASE", Path(__file__).resolve().parents[2]/"src/micropython/SUB09B"))))
import SUBPLAN as plan
import SUBPEAR
import SUB1BREP
import SUBKS
import FVIEW
import FINUI
import EXER09
import REGMAT9
import RGINF
import CPF09
from SUBRAM import Session


def console(keys,function):
    out=io.StringIO()
    with patch("builtins.input",side_effect=keys),contextlib.redirect_stdout(out):
        function()
    return out.getvalue()


class Revision09(unittest.TestCase):
    def test_pearson_all_shapes_and_views(self):
        examples=(
            ((16,22),(20,30)),((16,22,31),(20,30,21)),
            ((16,22),(20,30),(23,19)),((16,22,31),(20,30,21),(19,22,27)))
        for obs,kind in [(a,"independencia") for a in examples]+[(examples[-1],"homogeneidad")]:
            result=SUBPEAR.contingency(obs,kind=kind)
            truth=stats.chi2_contingency(obs,correction=False)
            self.assertAlmostEqual(result["stat"],truth.statistic)
            self.assertAlmostEqual(result["p"],truth.pvalue)
            self.assertEqual(result["df"],truth.dof)
            self.assertAlmostEqual(sum(map(sum,result["contributions"])),truth.statistic)
            request={"title":"Pearson","hypothesis":"H0","alpha":.05,"type":"pearson","trace":()}
            for option in ("1","2","5"):
                out=console([option]+["f"]*22+["0","0"],
                            lambda:SUB1BREP.view(Session(),(request,result,())))
                self.assertIn("Chi2",out)
                if option!="1":
                    self.assertIn("E%d%d"%(len(obs),len(obs[0])),out)

    def test_pearson_gof_views(self):
        res=SUBPEAR.gof((14,21,30),(15,20,30))
        req={"title":"GOF","hypothesis":"H0","alpha":.05,"type":"pearson","trace":()}
        out=console(["5"]+["f"]*21+["0","0"],lambda:SUB1BREP.view(Session(),(req,res,())))
        self.assertIn("(14-15)^2/15",out)

    def test_large_pair_precision_and_power(self):
        var1,var2=32.1506666667,2.863
        v=var1+var2/2
        z=stats.norm.isf(.025)
        n1,n2,e=plan.pair_margin_size(var1,var2,.05,2)
        self.assertEqual((n1,n2),(51602,103204))
        self.assertAlmostEqual(e,z*math.sqrt(v/n1))
        self.assertGreater(z*math.sqrt(v/(n1-1)),.05)
        def expected(n):
            return stats.norm.cdf(.05*math.sqrt(n/v)-stats.norm.isf(.05))
        self.assertAlmostEqual(plan.pair_power(0,.05,var1,var2,n1,n2,.05,"right")["power"],expected(n1))
        result=plan.pair_size(0,.05,var1,var2,2,.05,.15,"right")
        self.assertEqual((result["n1"],result["n2"]),(96573,193146))
        self.assertAlmostEqual(result["power"],expected(96573))
        self.assertLess(expected(96572),.85)

    def test_finite_minimality_fractional_allocation(self):
        z=stats.norm.isf(.025)
        for ratio in (.37,.8,1.7):
            def error(i):
                j=math.ceil(i*ratio)
                return z*math.sqrt(9/i*(80-i)/79+16/j*(103-j)/102)
            expected=next(i for i in range(2,81) if math.ceil(i*ratio)<=103 and error(i)<=1.4)
            result=plan.pair_margin_size(9,16,1.4,ratio,.05,80,103)
            self.assertEqual(result[:2],(expected,math.ceil(expected*ratio)))
            self.assertAlmostEqual(result[2],error(expected))
        with self.assertRaisesRegex(ValueError,"alcanzado"):
            plan.pair_margin_size(9,16,.001,1.7,.05,80,103)
        self.assertEqual(plan.pair_margin_size(9,16,0,2,.05,50,100),(50,100,0.))

    def test_two_sided_delta_and_proportion_search(self):
        theta,delta=plan.proposal(0,"two",delta=.03)
        self.assertEqual((theta,delta),(.03,.03))
        a=plan.normal_power(0,theta,2,21000,tail="two")
        b=plan.normal_power(0,-theta,2,21000,tail="two")
        self.assertAlmostEqual(a["power"],b["power"])
        result=plan.proportion_size(.01,.011,tail="right")
        self.assertGreater(result["n"],10000)
        self.assertLess(result["previous"],.85)
        self.assertGreaterEqual(result["power"],.85)

    def test_regression_products_and_hlg(self):
        X=np.array([[1,-2],[1,-1],[1,0],[1,1],[1,2.]])
        y=np.array([-3,-1,2,3,7.])
        gram=X.T@X
        inv=np.linalg.inv(gram)
        beta=np.linalg.lstsq(X,y,rcond=None)[0]
        mse=np.sum((y-X@beta)**2)/3
        out=REGMAT9.reconstruct(5,1,True,{"V":(mse*inv).tolist(),"MCE":mse,
                                       "B":(X.T@y).tolist(),"YY":float(y@y)})
        np.testing.assert_allclose(out["XtX"],gram)
        np.testing.assert_allclose(out["beta"],beta)
        for rows,targets in (([[0,1]],[0.]),([[1,0],[0,1]],[0.,0.])):
            lines=str(tuple(RGINF.hypothesis(out,(rows,targets,0),.05,True)))
            self.assertIn("Cov(b)",lines)
            self.assertIn("EE=sqrt" if len(rows)==1 else "W^-1",lines)
        with self.assertRaises(ValueError):
            REGMAT9.reconstruct(5,1,True,{"G":[[3.,0],[0,10.]]})

    def test_ks_fixed_estimated_and_discrete(self):
        x=(.15,.29,.42,.5,.66,.79,.91)
        for law,p,dist in (("UnifC",(0.,1.),stats.uniform()),("Gamma",(2.,1.),stats.gamma(2)),
                           ("Beta",(2.,3.),stats.beta(2,3))):
            output=SUBKS.calculate(x,law,p)
            self.assertAlmostEqual(output["D"],stats.kstest(x,dist.cdf).statistic,places=8)
            self.assertAlmostEqual(output["Dcrit"],stats.kstwo.isf(.05,len(x)),places=5)
        fitted=SUBKS.calculate(x,"normal",estimated=True)
        self.assertIsNone(fitted["p"])
        self.assertAlmostEqual(fitted["reference"][0],stats.kstwo.isf(.05,len(x)),places=5)
        counts=(0,0,1,2,3,3)
        discrete=SUBKS.calculate(counts,"Poi",(1.5,))
        expected=max(abs(sum(x<=i for x in counts)/len(counts)-stats.poisson.cdf(i,1.5)) for i in range(16))
        self.assertAlmostEqual(discrete["D"],expected,places=8)
        self.assertIsNone(discrete["p"])

    def test_cpf_different_populations_and_census(self):
        v=((12,3.,(4.,"N-1")),(17,2.,(9.,"N")))
        result=CPF09.contrast(v,(30,40),0.,"right",.05)
        ee=math.sqrt(4/12*18/29+9/17*23/40)
        self.assertAlmostEqual(result[1],ee)
        if hasattr(CPF09, "analyze"):
            first=4/12*18/29
            second=9/17*23/40
            df=(first+second)**2/(second**2/(17-1))
            self.assertAlmostEqual(result[4],stats.t.sf(1/ee,df))
            self.assertEqual(CPF09.analyze(v,(30,40),0.,"right",.05)["law"],"t")
        else:
            self.assertAlmostEqual(result[4],stats.norm.sf(1/ee))
        census=CPF09.contrast(v,(12,17),0.,"two",.05)
        self.assertIsNone(census[4])
        self.assertEqual(census[6],(1.,1.))

    def test_restart_discards_intercept_both_directions(self):
        session=Session()
        old=session.store("REG",(1,True,((1,"x",None),)),((1.,2.),(2.,3.)))
        for previous in (True,False):
            reg=FINUI.area(session,"1")
            reg.data=old
            reg.config=(previous,((1,"x",None),),False)
            series=FINUI.area(session,"2")
            console(("1","1"),lambda:EXER09.menu(session))
            self.assertIsNone(FINUI.area(session,"1").config)
            self.assertIs(FINUI.area(session,"2"),series)
            self.assertIs(session.sets[old[0]],old)

    def test_help_page_and_mce_field(self):
        out=console(("h","f","f","0","2"),lambda:FVIEW.menu(
            "REGRESION RESUMIDA",("1 ANOVA y SC","2 Coeficiente e IC","3 Reconstruccion matricial","0 Volver")))
        self.assertIn("Completa SC",out)
        out=console(("h","f","0","2"),lambda:FVIEW.number("MCE"))
        self.assertIn("MCE=SCE/glE",out)


if __name__=="__main__":
    unittest.main()
