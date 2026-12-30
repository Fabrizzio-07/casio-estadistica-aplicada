import os
"""Independent desktop checks for D01-D04 and the new menu."""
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
import SUBDLAW as D
import SUBEST3 as E
import SUBVEC3 as W
import SUBDTHEO as T
import SUBDREP
import SUBDATA
import SUBRAM

def console(keys):
    values=iter(keys);output=io.StringIO()
    FINUI._session=None;FINUI._paused=None
    with patch("builtins.input",lambda prompt="":next(values)),contextlib.redirect_stdout(output):
        runpy.run_path(str(RELEASE/"FININI.py"),run_name="__main__")
    return output.getvalue()

class Acceptance(unittest.TestCase):
    def assert_near(self,a,b,places=9):self.assertAlmostEqual(a,b,places=places)

    def test_d01_discrete_oracles_and_support(self):
        cases=(("Bern",(.3,),1,stats.bernoulli(.3)),
               ("UnifD",(2,8),4,stats.randint(2,9)),
               ("Bin",(10,.3),4,stats.binom(10,.3)),
               ("Hip",(30,12,8),4,stats.hypergeom(30,12,8)),
               ("Poi",(3.,),4,stats.poisson(3.)),
               ("Geo",(.3,),4,stats.geom(.3,loc=-1)),
               ("BN",(3,.4),4,stats.nbinom(3,.4)),
               ("Pas",(3,.4),7,stats.nbinom(3,.4,loc=3)),
               ("BetaBin",(5,2.,3.),2,stats.betabinom(5,2.,3.)),
               ("Skellam",(2.,3.),-1,stats.skellam(2.,3.)))
        for name,p,k,oracle in cases:
            with self.subTest(name=name):
                self.assert_near(D.pmf(name,k,p),oracle.pmf(k),7)
                c,s=D.cdf_sf(name,k,p)
                self.assert_near(c,oracle.cdf(k),7)
                self.assert_near(s,oracle.sf(k),7)
                self.assert_near(c+s,1.)
        self.assert_near(D.pmf("BetaBin",1,(2,1,1)),1/3)
        self.assertEqual(D.support("Geo",(.2,)),(0,None))
        self.assertEqual(D.support("Pas",(3,.2)),(3,None))
        self.assertEqual(D.pmf("Bin",0,(0,.2)),1.)
        self.assertEqual(D.cdf_sf("Bin",0,(0,.2)),(1.,0.))

    def test_d01_continuous_oracles(self):
        cases=(("UnifC",(2.,5.),3.,stats.uniform(2,3)),
               ("Normal",(2.,3.),3.,stats.norm(2,3)),
               ("Exp",(3.,),2.,stats.expon(scale=3)),
               ("Gamma",(2.,3.),2.,stats.gamma(2,scale=3)),
               ("Beta",(2.,3.),.4,stats.beta(2,3)),
               ("Chi2",(4.,),3.,stats.chi2(4)),
               ("t",(5.,),-2.,stats.t(5)),
               ("F",(4.,7.),2.,stats.f(4,7)))
        for name,p,x,oracle in cases:
            with self.subTest(name=name):
                self.assert_near(D.pdf(name,x,p),oracle.pdf(x),7)
                c,s=D.cdf_sf(name,x,p)
                self.assert_near(c,oracle.cdf(x),7)
                self.assert_near(s,oracle.sf(x),7)
                self.assert_near(D.quantile(name,p,.3),oracle.ppf(.3),7)
        self.assert_near(D.pdf("t",0.,(5.,)),stats.t(5).pdf(0),7)
        self.assert_near(D.pdf("F",0.,(2.,5.)),1.)

    def test_d01_intervals_tails_moments_and_boundaries(self):
        self.assert_near(D.event("Bin",(10,.3),2,5),stats.binom(10,.3).cdf(5)-stats.binom(10,.3).cdf(1))
        self.assert_near(D.event("Normal",(0.,1.),-1.,1.),stats.norm.cdf(1)-stats.norm.cdf(-1))
        self.assert_near(D.moment("Geo",(.2,))[0],4.)
        self.assert_near(D.moment("Pas",(2,.4))[0],5.)
        self.assertEqual(D.moment("t",(1.,)),(None,None))
        self.assertEqual(D.moment("F",(2.,3.))[1],None)
        self.assert_near(D.cdf_sf("Poi",0,(0.,))[0],1.)
        for family in D.NAMES:self.assertEqual(len(T.card(family)),9)
        with self.assertRaises(ValueError):D.validate("Geo",(0.,))

    def test_d01_approximations_conditions(self):
        self.assertEqual(len(T.RELATIONS),10)
        self.assertIn("continuidad",T.RELATIONS[0][2])
        self.assertIn("exacta",T.RELATIONS[5][2])
        self.assertIn("sin reemplazo",T.CARDS["Hip"][2])

    def test_d02_stable_moments_and_closed_estimators(self):
        a=E.estimate("Normal",[10**9-1,10**9,10**9+1])
        self.assertEqual(a["stats"]["s2"],1.)
        self.assert_near(a["mv"][1],2/3)
        self.assertEqual(E.estimate("Bern",[0,1,1,0])["mv"],(.5,))
        self.assert_near(E.estimate("Bin",[1,2,2],(4,))["mv"][0],5/12)
        self.assertEqual(E.estimate("Poi",[1,2,3])["mv"],(2.,))
        self.assert_near(E.estimate("Geo",[0,1,2])["mv"][0],.5)
        self.assert_near(E.estimate("BN",[0,1,2],(2,))["mv"][0],2/3)
        self.assert_near(E.estimate("Pas",[2,3,4],(2,))["mv"][0],2/3)
        self.assert_near(E.estimate("Exp",[1.,2.,3.])["mv"][0],2.)
        self.assert_near(E.estimate_summary("Normal",3,10**9,2/3)["unbiased"][1],1.)

    def test_d02_gamma_beta_numerical_equations(self):
        gamma_data=[.5,1.2,2.4,3.1,4.6,5.3]
        a=E.estimate("Gamma",gamma_data)
        shape,loc,scale=stats.gamma.fit(gamma_data,floc=0)
        self.assert_near(a["mv"][0],shape,5)
        self.assert_near(a["mv"][1],scale,5)
        beta_data=[.12,.24,.36,.48,.55,.62,.75,.81]
        b=E.estimate("Beta",beta_data)
        shape1,shape2,loc,scale=stats.beta.fit(beta_data,floc=0,fscale=1)
        self.assert_near(b["mv"][0],shape1,4)
        self.assert_near(b["mv"][1],shape2,4)
        gsummary=E.estimate_summary("Gamma",len(gamma_data),sum(gamma_data)/len(gamma_data),
                                    a["stats"]["m2"],extra=(sum(math.log(x) for x in gamma_data)/len(gamma_data),))
        self.assert_near(gsummary["mv"][0],shape,5)
        bsummary=E.estimate_summary("Beta",len(beta_data),sum(beta_data)/len(beta_data),
                                    b["stats"]["m2"],extra=(sum(math.log(x) for x in beta_data)/len(beta_data),
                                    sum(math.log(1-x) for x in beta_data)/len(beta_data)))
        self.assert_near(bsummary["mv"][0],shape1,4)
        self.assertIn("psi",a["maximum"])
        self.assertIn("psi",b["maximum"])

    def test_d02_boundaries_and_identification(self):
        self.assertIsNone(E.estimate("Normal",[2.,2.,2.])["mv"])
        self.assertIsNone(E.estimate("UnifC",[3.,3.])["mv"])
        self.assertEqual(E.estimate("UnifC",[1.,2.,4.])["mv"],(1.,4.))
        self.assertEqual(E.estimate("UnifD",[1,3,2])["mv"],(1,3))
        self.assertEqual(E.estimate("Gamma",[2.,2.,2.])["mv"],None)
        self.assertEqual(E.estimate("Poi",[0,0])["mv"],(0.,))
        chi=E.estimate("Chi2",[1.,2.])
        self.assertIsNotNone(chi["mv"])
        self.assert_near(E.SUBMLE3.digamma(chi["mv"][0]/2),math.log(2**.5)-math.log(2),7)
        self.assert_near(E.estimate("Skellam",[-2,-1,1,2])["mm"][0],1.25)

    def test_d02_hypergeometric_integer_search(self):
        values=[1,2,2,3]
        answer=E.estimate("Hip",values,(10,4))
        scores={k:sum(stats.hypergeom(10,k,4).logpmf(x) for x in values)
                for k in range(3,9)}
        self.assertEqual(answer["mv"][0],max(scores,key=scores.get))
        self.assert_near(answer["mm"][0],10*sum(values)/(4*len(values)))

    def test_d03_marginal_conditional_44_terms(self):
        a=W.binomial_conditional({y:y/36 for y in range(1,9)},.8)
        self.assertEqual(len(a["joint"]),44)
        mass=sum(p for (x,y),p in a["joint"].items() if x==4)
        self.assert_near(mass,41216/234375)
        self.assert_near(sum(a["px"].values()),1.)
        self.assertFalse(a["independent"])
        with self.assertRaises(ValueError):W.VECPROB.conditional_event(
            [(x,y,p) for (x,y),p in a["joint"].items()],100,1,1)

    def test_d03_multinomial_hyper_and_events(self):
        m=W.multinomial((1,1,2),(.2,.3,.5))
        self.assert_near(m["p"],12*.2*.3*.5**2)
        h=W.hypermulti((3,2,3),(1,1,0))
        self.assert_near(h["p"],math.comb(3,1)*math.comb(2,1)/math.comb(8,2))
        self.assert_near(h["EX"][0],2*3/8)
        cond=sum(j*W.HYPERM.conditional_pair((3,2,3),2,1,1,0,j)["P_cond"] for j in range(2))
        self.assert_near(cond,.5)
        rows=((0,0,.25),(0,1,.25),(1,0,.25),(1,1,.25))
        self.assertTrue(W.table(rows)["independent"])
        self.assert_near(W.event(rows,"sum_le",1)["p"],.75)
        self.assertEqual(W.transform(rows,"sum"),{0:.25,1:.5,2:.25})

    def test_d04_triangle_integrals_and_limits(self):
        a=W.continuous((2.,0.,0.,0.,0.,0.),0.,1.,(0.,0.,0.),(0.,1.,0.),limit=.73,x0=.5,y0=.2,joint=True)
        self.assert_near(a["norm"],1.)
        self.assert_near(a["EX"],2/3)
        self.assert_near(a["EY"],1/3)
        self.assert_near(a["Cov"],1/36)
        self.assert_near(a["event"],.26645)
        cond=W.continuous((2.,0.,0.,0.,0.,0.),0.,1.,(0.,0.,0.),(0.,1.,0.),x0=.5,y0=.2)
        self.assert_near(cond["conditional"]["Fy_x"],.4)
        self.assert_near(cond["fX"],1.)
        self.assert_near(cond["fY"],1.6,7)
        self.assert_near(cond["fY_given_X"],2.)
        self.assert_near(a["joint_cdf"],.16)
        self.assertEqual(W.continuous((2.,0.,0.,0.,0.,0.),0.,1.,(0.,0.,0.),(0.,1.,0.),x0=0.,y0=.2,joint=True)["joint_cdf"],0.)
        self.assertIn("min(U(x)",a["event_integral"])
        with self.assertRaises(ValueError):W.continuous((2.,0.,0.,0.,0.,0.),0.,1.,(0.,0.,0.),(0.,1.,0.),x0=2,y0=.2)

    def test_d04_warning_and_negative_density(self):
        a=W.continuous((1.98,0.,0.,0.,0.,0.),0.,1.,(0.,0.,0.),(0.,1.,0.))
        self.assert_near(a["norm"],.99)
        self.assertIn("masa distinta",a["warning"])
        with self.assertRaises(ValueError):W.continuous((2.,-5.,0.,0.,0.,0.),0.,1.,(0.,0.,0.),(0.,1.,0.))

    def test_navigation_library_and_exit(self):
        output=console(("11","1","1","0.3","2","1","12","1","Bern resultado","0","0",
                        "6","2","0","1","1","f","0","0","0","0","1"))
        self.assertIn("CDF P(X<=x) = 1",output)
        self.assertIn("Guardado",output)
        self.assertIn("Consulta",output)
        self.assertIsNone(FINUI._session)

    def test_five_views_saved_result_and_invalidation(self):
        session=SUBRAM.Session()
        data=SUBDATA.draft("D03","Parametro p","",((.3,),))
        request={"target":"d03","title":"Bern CDF","origin":"Parametro","source":"U"}
        result={"kind":"distribution","family":"Bern","quick":("P(X<=0)=.7",),
                "model":("X~Bern(.3)",),"formula":("F(0)=P(X=0)",),
                "substitution":("1-.3=.7",),"interpretation":("Probabilidad .7",),
                "theory":(),"warning":""}
        record=session.publish(((data,()),),request,result)
        key=SUBRAM.save(session,record,"Cdf Bern")
        self.assertEqual(key,1)
        self.assertIn("P(X<=0)=.7",tuple(SUBDREP.summary(request,result)))
        developed=tuple(SUBDREP.developed(request,result))
        self.assertIn("1 Modelo y datos",developed)
        self.assertIn("5 Interpretacion",developed)
        self.assertFalse(any("H0" in x for x in developed))
        self.assertTrue(any("Notacion" in x for x in SUBDREP.theory(request,result)))
        old=session.sets[1]
        session.replace(old,SUBDATA.draft("D03","Parametro p","",((.4,),)))
        self.assertNotIn(key,session.books)
        self.assertIsNone(session.sub_last)

    def test_help_and_safe_cancel(self):
        output=console(("11","1","1","c","0","x","0","0","1"))
        self.assertIn("Ayuda",output)
        self.assertNotIn("Guardado #",output)
        self.assertIsNone(FINUI._session)

if __name__=="__main__":unittest.main(verbosity=2)
