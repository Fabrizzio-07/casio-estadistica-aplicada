import os
"""Acceptance suite. SciPy is an oracle used on PC only."""
import contextlib
import io
import math
import re
import runpy
import sys
import unittest
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

import scipy
from scipy import stats

from casos_sub import E26_SUM, E26_TIMES, E231, E232, fixtures, request

RELEASE = Path(os.environ.get("SUB_TEST_RELEASE", Path(__file__).resolve().parents[2]/"src/micropython/SUB09B"))
assert (RELEASE/"FININI.py").is_file()
sys.path.insert(0,str(RELEASE))

import FBOOK
import FDIST
import FINUI
import SUBDATA
import SUBFIN
import SUBDIST
import SUBINF
import SUBRAM
import SUBVIEW


class Numerical(unittest.TestCase):
    def close(self,a,b):
        self.assertAlmostEqual(a,b,delta=2e-7*max(1,abs(b)))

    def test_b01_candidate_import_origin(self):
        for module in (FINUI,SUBINF,SUBDIST,FDIST):
            self.assertEqual(Path(module.__file__).resolve().parent,RELEASE.resolve())

    def test_i01_es26_interval_three_means(self):
        result = SUBINF.evaluate(fixtures()[0][1],E26_SUM)
        v = [s[2]/s[0] for s in E26_SUM]
        df = sum(v)**2/sum(val**2/(s[0]-1) for val,s in zip(v,E26_SUM))
        want = stats.t.interval(.95,df,29.,math.sqrt(sum(v)))
        self.close(result["df"][0],df)
        for got,expected in zip(result["interval"]["bounds"],want):
            self.close(got,expected)
        self.assertEqual(result["validity"],"condicionado")

    def test_i02_es26_chi_square(self):
        r,s = fixtures()[1][1:]
        out = SUBINF.evaluate(r,s)
        self.close(out["stat"],48.64)
        self.close(out["p"],stats.chi2.sf(48.64,19))
        self.close(out["crit"][1],stats.chi2.isf(.05,19))
        self.assertTrue(out["reject"])

    def test_i02_es26_pretest_and_welch(self):
        r,s = fixtures()[2][1:]
        f = SUBINF.evaluate(r,s)
        self.close(f["p"],2*stats.f.sf(64/36,7,9))
        r,s = fixtures()[3][1:]
        t = SUBINF.evaluate(r,s)
        independent = stats.ttest_ind_from_stats(94,8,8,98,6,10,equal_var=False,alternative="less")
        self.close(t["stat"],independent.statistic)
        self.close(t["p"],independent.pvalue)
        self.assertFalse(t["reject"])

    def test_i03_es23_1_pooled_and_welch(self):
        for method in ("pooled","Welch"):
            req = request(method=method,weights=(1,-1),alpha=.01)
            out = SUBINF.evaluate(req,E231)
            want = stats.ttest_ind_from_stats(486,42,18,462,38,16,equal_var=method=="pooled")
            self.close(out["p"],want.pvalue)
            inv = SUBINF.evaluate(req,E231[::-1])
            self.close(out["stat"],-inv["stat"])
            lo,hi = out["interval"]["bounds"]
            lilo,lihi = inv["interval"]["bounds"]
            self.close(lo,-lihi)
            self.close(hi,-lilo)
            self.close(out["crit"][1],stats.t.isf(.005,out["df"][0]))

    def test_i03_f_pair_multiplicity(self):
        samples = ((3,0,1,None),(3,0,4,None),(3,0,9,None))
        r = request("pairsf","F",null=1)
        r["adjust"]=True
        result = SUBINF.evaluate(r,samples)
        self.assertEqual(result["count"],3)
        for (hyp,out),p in zip(result["pairs"],(.4,.2,2/(1+9/4))):
            self.close(out["p"],p)
            self.close(hyp["alpha"],.05/3)

    def test_i04_es23_2_ratio_nonunit_and_orientation(self):
        req = request("ratio","F",null=.5,tail="right")
        a = SUBINF.evaluate(req,E232)
        b = SUBINF.evaluate(dict(req,tail="left",null=2),E232[::-1])
        self.close(a["stat"],6.125)
        self.close(a["stat"],1/b["stat"])
        self.close(a["p"],b["p"])
        self.close(a["p"],stats.f.sf(6.125,11,14))

    def test_i04_es23_2_margin_and_blend(self):
        req = request(method="Welch",null=20,tail="right",weights=(1,-1))
        test = SUBINF.evaluate(req,E232)
        self.close(test["p"],.3862872843987)
        combo = SUBINF.evaluate(request(method="WelchG",op="ic",alpha=.01,weights=(1/3,2/3)),E232)
        self.close(combo["estimate"],470.)
        self.close(combo["interval"]["bounds"][0],453.877820312)
        self.close(combo["interval"]["bounds"][1],486.122179688)

    def test_i05_es24_exact_conditional(self):
        r,s = fixtures()[-1][1:]
        out = SUBINF.evaluate(r,s)
        expected = 2*sum(Fraction(math.comb(255,k),2**255) for k in range(117))
        self.close(out["p"],float(expected))
        self.assertLessEqual(out["attained"],.05)
        self.assertFalse(out["reject"])

    def test_i05_es22_binomial_right(self):
        req = request("prop","bin",null=.7,tail="right")
        out = SUBINF.evaluate(req,((10,14),))
        self.close(out["p"],stats.binom.sf(9,14,.7))

    def test_i05_prop_boundaries_exact_and_wilson(self):
        for x in (0,10):
            for side in ("two","left","right"):
                cp = SUBINF.evaluate(request("prop","bin",op="ic",tail=side),((x,10),))["interval"]["bounds"]
                w = SUBINF.evaluate(request("prop","Wilson",op="ic",tail=side),((x,10),))["interval"]["bounds"]
                q = .025 if side=="two" else .05
                self.close(cp[0],stats.beta.ppf(q,x,11-x) if x and side!="left" else 0)
                self.close(cp[1],stats.beta.isf(q,x+1,10-x) if x<10 and side!="right" else 1)
                self.assertTrue(0<=w[0]<w[1]<=1)
        nil = SUBINF.evaluate(request("prop","bin",tail="right",null=0),((1,5),))
        self.assertEqual((nil["p"],nil["reject"],nil["below_resolution"]),(0.,True,False))
        all_success = SUBINF.evaluate(request("prop","bin",tail="left",null=1),((4,5),))
        self.assertEqual((all_success["p"],all_success["reject"]),(0.,True))

    def test_i05_diff_score_and_limits(self):
        a = SUBINF.evaluate(request("diffprop","Zprop2"),((90,100),(80,100)))
        z = (.9-.8)/math.sqrt(.85*.15*.02)
        self.close(a["p"],2*stats.norm.sf(z))
        self.assertIn("adicional",a["interval"]["kind"])
        with self.assertRaisesRegex(ValueError,"p1-p2=0"):
            SUBINF.evaluate(request("diffprop","Zprop2",null=.10),((90,100),(80,100)))
        no = SUBINF.evaluate(request("diffprop","Zprop2"),((1,3),(1,4)))
        self.assertEqual((no["p"],no["reject"],no["validity"]),(None,None,"descriptivo"))
        b = SUBINF.evaluate(request("diffprop","Newcombe",op="ic"),((0,10),(10,10)))
        self.assertLess(b["interval"]["bounds"][0],b["interval"]["bounds"][1])

    def test_i06_separata_2_2_25_known(self):
        r = request(method="Z",weights=(1,-1))
        out = SUBINF.evaluate(r,((30,30.87,None,.01),(45,30.68,None,.0225)))
        z = .19/math.sqrt(.01/30+.0225/45)
        self.close(out["stat"],z)
        self.close(out["p"],math.erfc(z/math.sqrt(2)))

    def test_i06_separata_2_2_31_paired(self):
        before = [39.3,39.7,39.9,40.,38.9,39.7,39.3,39.6,39.9,40.]
        after = [38.1,38.,38.3,38.3,37.9,38.7,38.3,37.,36.9,39.]
        d = SUBDATA.draft("pairs","Antes - despues","C",zip(before,after))
        out = SUBINF.solve(request(tail="right"),((d,()),))
        ref = stats.ttest_rel(before,after,alternative="greater")
        self.close(out["estimate"],1.58)
        self.close(out["p"],ref.pvalue)
        b = out["interval"]["bounds"]
        self.assertIsNone(b[1])
        self.close(b[0],ref.confidence_interval(.95).low)

    def test_i07_all_continuous_tails_and_pivotal_limits(self):
        scenarios = [
            (request(method="Z",null=98),((12,100,None,16),),stats.norm),
            (request(method="t",null=98),((12,100,16,None),),stats.t(11)),
            (request("variance","chi2",null=9),((12,None,16,None),),stats.chi2(11)),
            (request("ratio","F",null=1.5),((12,None,16,None),(15,None,9,None)),stats.f(11,14)),
        ]
        for r,s,law in scenarios:
            for side in ("left","right","two"):
                with self.subTest(r=r,side=side):
                    out = SUBINF.evaluate(dict(r,tail=side),s)
                    x = out["stat"]
                    right,left = law.sf(x),law.cdf(x)
                    self.close(out["p"],right if side=="right" else left if side=="left" else 2*min(left,right))
                    width = .025 if side=="two" else .05
                    if side!="right":
                        self.close(out["crit"][0],law.ppf(width))
                    if side!="left":
                        self.close(out["crit"][1],law.isf(width))
                    lo,hi=out["interval"]["bounds"]
                    ci_contains = (lo is None or lo<=r["null"]) and (hi is None or r["null"]<=hi)
                    self.assertEqual(ci_contains,not out["reject"])

    def test_i07_five_means_both_variance_models_and_weights(self):
        s = tuple((i+8, 10+i, 2+i, 3+i) for i in range(5))
        c = (0,1,-3,2,4)
        m = sum(w*d[1] for w,d in zip(c,s))
        for kind in ("Z","pooled","WelchG"):
            out = SUBINF.evaluate(request(method=kind,weights=c,null=2.),s)
            if kind=="pooled":
                active = [(d,w) for d,w in zip(s,c) if w]
                df=sum(d[0]-1 for d,_ in active)
                se2=sum((d[0]-1)*d[2] for d,_ in active)/df*sum(w*w/d[0] for d,w in active)
                self.close(out["df"][0],df)
            else:
                se2=sum(w*w*d[3 if kind=="Z" else 2]/d[0] for d,w in zip(s,c))
            self.close(out["stat"],(m-2)/math.sqrt(se2))

    def test_i07_zero_variance_and_near_zero(self):
        with self.assertRaises(ValueError):
            SUBINF.evaluate(request(),((10,2,0,None),))
        self.assertTrue(math.isfinite(SUBINF.evaluate(request(null=2),((10,2,1e-70,None),))["p"]))
        with self.assertRaises(ValueError):
            SUBDATA.draft("mean","x","g",[(1,10,1)])
        w = SUBINF.evaluate(request(method="Z"),((1,10,None,1),))
        self.close(w["stat"],10)

    def test_i08_tail_accuracy_and_inverse_grid(self):
        for law,df,ref in [("Normal",(),stats.norm),("t",(3.7,),stats.t(3.7)),
                           ("F",(5,13),stats.f(5,13)),("Chi2",(2,),stats.chi2(2))]:
            for p in (1e-20,1e-8,.01,.05,.4,.75):
                for right in (True,False):
                    with self.subTest(law=law,p=p,right=right):
                        x = SUBDIST.quantile(law,p,df,right)
                        # isf can round 1-p to 1: use inverse by composition as well.
                        expected = (ref.sf if right else ref.cdf)(x)
                        self.assertAlmostEqual(expected/p,1.,delta=1e-5)
        self.assertAlmostEqual(SUBDIST.sf("Normal",9)/stats.norm.sf(9),1.,delta=1e-9)
        self.assertAlmostEqual(FDIST.probability(4,(2,),2,80)/math.exp(-40),1.,delta=1e-9)

    def test_i08_binomial_support_and_small_tail(self):
        for k,n,p in ((10,10,.9),(0,0,.3),(4,4,1.),(11,10,.9),(-1,10,.5),(4,10,0)):
            self.close(SUBDIST.binom_cdf(k,n,p),stats.binom.cdf(k,n,p))
            self.close(SUBDIST.binom_sf(k,n,p),stats.binom.sf(k,n,p))
        for n,k,p in ((100,80,.2),(300,20,.8),(5000,0,.01),(255,116,.5)):
            for fn,ref in ((SUBDIST.binom_sf,stats.binom.sf),(SUBDIST.binom_cdf,stats.binom.cdf)):
                want=ref(k,n,p)
                if want:
                    self.assertAlmostEqual(fn(k,n,p)/want,1,delta=1e-7)
                else:
                    self.assertEqual(fn(k,n,p),0.)
        with self.assertRaises(ValueError):
            SUBDIST.binom_cdf(1,3.5,.5)

    def test_i08_true_zero_underflow_and_absent(self):
        tiny = SUBINF.evaluate(request(method="Z",tail="right"),((4,22,None,1),))
        self.assertTrue(tiny["below_resolution"])
        self.assertIn("p bajo resolucion",SUBVIEW.evidence(request(),tiny))
        exact = SUBINF.evaluate(request("prop","bin",null=0,tail="right"),((1,5),))
        self.assertIn("p = 0",SUBVIEW.evidence(request(),exact))
        invalid = SUBINF.evaluate(request(conditions=(("Forma","incumplido","No normal"),)),((8,2,1,None),))
        self.assertIn("p no calculable",SUBVIEW.evidence(request(),invalid))

    def test_i08_exact_tail_and_critical_agreement(self):
        for n,p0,a in ((10,.5,.05),(2,.5,.25),(15,.2,.1),(5,0,.05),(5,1,.05)):
            for x in range(n+1):
                for side in ("two","left","right"):
                    r = SUBINF.evaluate(request("prop","bin",null=p0,alpha=a,tail=side),((x,n),))
                    lo,hi = r["crit"]
                    self.assertEqual(r["reject"],(lo is not None and x<=lo) or (hi is not None and x>=hi))
                    self.assertLessEqual(r["attained"],a)
                    pp = Fraction(str(p0))
                    masses = [math.comb(n,i)*pp**i*(1-pp)**(n-i) for i in range(n+1)]
                    lower,upper = sum(masses[:x+1]),sum(masses[x:])
                    pv = min(1,2*min(lower,upper)) if side=="two" else (lower if side=="left" else upper)
                    self.close(r["p"],float(pv))
                    self.assertEqual(r["reject"],pv<Fraction(str(a)),(n,x,p0,a,side,pv,r))


def console(keys):
    source = iter(keys)
    output = io.StringIO()
    def answer(prompt=""):
        try:
            return next(source)
        except StopIteration:
            raise EOFError
    with patch("builtins.input",answer), contextlib.redirect_stdout(output):
        runpy.run_path(str(RELEASE/"FININI.py"),run_name="__main__")
    return output.getvalue()


def mean_source(name,n,mean,sd,sigma=False):
    return ["2",name,"g","2" if sigma else "1",str(n),str(mean),"1",str(sd)]


class Workflow(unittest.TestCase):
    def setUp(self):
        FINUI._session = None
        FINUI._paused = None

    def test_u01_u03_vertical_and_shared_library(self):
        keys = ["8","1","1"]+mean_source("Lote A",20,102,4,True)
        keys += ["1","100","3","0","1","","0","1","1","0","2","0","3","0","4","0","5","5","0",
                 "12","1","media guardada","0","0","6","2","0","1","1","0","0","0","0","1"]
        out = console(keys)
        for phrase in ("H0: mu <= 100","H1: mu > 100","Desarrollo ","Interpretacion ","Teoria ",
                       "Modo examen ","5 Sustituir y decidir","Guardado #1","Calculo independiente"):
            self.assertIn(phrase,out)
        self.assertLess(out.index("Antes de calcular"),out.index("p = 0.012"))
        self.assertGreaterEqual(out.count("p = 0.012"),2)
        self.assertIsNone(FINUI._session)

    def test_u01_condition_failure_calculates_without_p(self):
        state = (("Normalidad","incumplido","no normal"),)
        out = SUBINF.evaluate(request(conditions=state),((12,2,4,None),))
        self.assertEqual((out["validity"],out["p"],out["reject"],out["interval"]),("descriptivo",None,None,None))
        self.assertEqual(out["crit"],(None,None))

    def test_u02_alpha_change_without_recapture(self):
        keys = ["8","1","1"]+mean_source("Lote",20,102,4,True)
        keys += ["1","100","3","0","1",".01","0","1","1","0","7","0","1",".05","0","1","1","0","0","0","0","1"]
        out = console(keys)
        self.assertIn("No se rechaza H0",out)
        self.assertIn("Se rechaza H0",out)
        self.assertEqual(out.count("Nombre poblacion"),1)

    def test_u04_help_while_capturing_rows_and_cancel(self):
        keys = ["8","1","1","1","muestra","g","1","c","0","3","1","c","0","b","1","2","x","0","0","1"]
        out = console(keys)
        self.assertIn("Ayuda ",out)
        self.assertIn("Fila 1/3",out)
        self.assertNotIn("Antes de calcular",out)

    def test_u05_secondary_edit_and_delete(self):
        session = SUBRAM.Session()
        r = request(method="Welch",weights=(1,-1))
        data = (SUBDATA.draft("mean","Original","g",[(14,3,4)]),
                SUBDATA.draft("mean","Otra","g",[(12,4,3)]))
        inputs = tuple((d,()) for d in data)
        record = session.publish(inputs,r,SUBINF.solve(r,inputs))
        key = SUBRAM.save(session,record,"Test")
        orig = SUBRAM.check(session,record)
        self.assertIn(key,session.books)
        session.replace(orig[1][0],SUBDATA.draft("mean","Otra","g",[(12,5,3)]))
        self.assertNotIn(key,session.books)
        self.assertIsNone(session.sub_last)
        with self.assertRaisesRegex(ValueError,"Origen modificado"):
            SUBRAM.check(session,record)
        fresh = ((session.sets[1],()),(session.sets[2],()))
        record = session.publish(fresh,r,SUBINF.solve(r,fresh))
        key = SUBRAM.save(session,record,"Test2")
        session.delete(2)
        self.assertNotIn(key,session.books)

    def test_u05_book_limit_and_no_eviction_by_cache(self):
        session = SUBRAM.Session()
        r = request()
        items = ((SUBDATA.draft("mean","x","s",[(8,2,1)]),()),)
        record = session.publish(items,r,SUBINF.solve(r,items))
        for i in range(FBOOK.MAX_BOOKS):
            SUBRAM.save(session,record,str(i))
        with self.assertRaisesRegex(ValueError,"Biblioteca llena"):
            SUBRAM.save(session,record,"Extra")
        for i in range(12):
            session.remember(("other",i),session.sets[1],i)
        self.assertEqual(len(session.books),4)

    def test_u06_ram_failure_no_partial_commit(self):
        session = SUBRAM.Session()
        r = request()
        first = ((SUBDATA.draft("mean","x","g",[(3,2,1)]),()),)
        for _ in range(5):
            session.publish(first,r,{"r":2})
        old = session.sub_last
        counter = session.next_id
        with self.assertRaises(ValueError):
            session.publish(first+first,r,{})
        self.assertIs(session.sub_last,old)
        self.assertEqual(len(session.sets),5)
        self.assertEqual(session.next_id,counter)

    def test_u06_invalid_and_finite_design(self):
        for value in (float("nan"),float("inf")):
            with self.assertRaises(ValueError):
                SUBDATA.draft("mean","x","g",[(3,value,1)])
        with self.assertRaises(ValueError):
            SUBDATA.draft("pairs","x","g",[(1,)])
        out = console(["8","1","2","0","0","1"])
        if hasattr(SUBFIN, "one_result"):
            self.assertIn("Datos para media",out)
            self.assertNotIn("no implementado",out)
        else:
            self.assertIn("no implementado",out)
            self.assertNotIn("Datos para media",out)

    def test_u06_original_reuse_and_units(self):
        session = SUBRAM.Session()
        d = session.store("REG",(1,True,((1,"x",None),)),((2,1),(4,2),(5,4)))
        r = request()
        rs = SUBINF.solve(r,((d,(0,)),))
        self.assertEqual(rs["samples"][0][0],3)
        rec = session.publish(((d,(0,)),),r,rs)
        key = SUBRAM.save(session,rec,"Orig")
        edited = ((2,1),(4,2),(8,4))
        session.store("REG",d[3],edited,dataset_id=d[0])
        self.assertNotIn(key,session.books)
        with self.assertRaisesRegex(ValueError,"Mismo origen"):
            SUBINF.solve(request(method="Welch",weights=(1,-1)),((d,(0,)),(d,(1,))))

    def test_i01_real_exam_combination_from_menu(self):
        keys = ["8","10","6","1","3"]
        for name,n,avg,sd in (("I",7,9.1,.2),("II",8,14.3,.4),("III",9,5.6,.1)):
            keys += mean_source(name,n,avg,sd)
        keys += ["2","1","1","1","1","1","1","0","1","","0","1","1","0","0","0","0","1"]
        out = console(keys)
        self.assertIn("28.64130549",out)
        self.assertIn("29.35869451",out)
        self.assertIn("Satterthwaite [A]",out)

    def test_i01_combination_with_selected_f_pairs_then_welch(self):
        keys = ["8","10","6","1","3"]
        for name,n,avg,sd in (("I",7,9.1,.2),("II",8,14.3,.4),("III",9,5.6,.1)):
            keys += mean_source(name,n,avg,sd)
        keys += ["2","1","1","1","2","2","2","4","1","f","0","2",
                 "0","1",".10","0","1","0","0",
                 "1","1","0","1",".05","0","1","1","0",
                 "8","1","f","0","9","2","1","0","0","0","0","0","0","1"]
        out = console(keys)
        for text in ("Control F docente","Seleccion manual","Pares elegidos: 2",
                     "No rechazar F no prueba","Satterthwaite [A]","28.64130549",
                     "Bonf. alfa familia 0.1","Alfa/par 0.05","II / III"):
            self.assertIn(text," ".join(out.split()))
        self.assertLess(out.index("F previa pares "),out.index("Metodo: inicia"))
        p = float(re.search(r"F = 16\np = (\S+)",out)[1])
        self.assertAlmostEqual(p,2*stats.f.sf(16,7,8),delta=1e-12)
        self.assertNotRegex(out,r"(?m)^(?:\d+ )?I / III$")

    def test_u04_raw_help_preserves_table_and_pending_field(self):
        keys = ["8","1","1","1","muestra","g","1","2",
                "0","a","0","c","0","b","2","4",
                "1","1","2","0","1","","0","1","1","0","0","0","0","1"]
        out = console(keys)
        self.assertIn("Ayuda de fila",out)
        self.assertIn("observacion original"," ".join(out.split()))
        self.assertNotIn("Alfa fuera de",out)
        self.assertIn("1: 0",out)
        self.assertIn("2: _",out)
        self.assertGreaterEqual(out.count("Fila 2/2 Y"),3)
        self.assertIn("Resultado SUB",out)

    def test_u04_paired_help_explains_current_field_and_cancel(self):
        out = console(["8","3","1","1","Pares","g","1","2","a","0","7",
                       "a","0","c","0","x","0","0","1"])
        self.assertIn("Medicion antes de la",out)
        self.assertIn("Medicion despues de",out)
        self.assertIn("1: 7 _",out)
        self.assertNotIn("Resultado SUB",out)

    def test_i07_five_means_captured_and_guarded(self):
        entries = [(8+i,10+i,math.sqrt(2+i)) for i in range(5)]
        keys = ["8","10","6","1","5"]
        for i,(n,mean,s) in zip(range(5),entries):
            keys += mean_source("Grupo "+str(i+1),n,mean,s)
        keys += ["2","0","1","-3","2","4","1","1","1","0","1","","0","1","1","0","0","0","0","1"]
        out=console(keys)
        weights=(0,1,-3,2,4)
        v=[c*c*s*s/n for c,(n,_,s) in zip(weights,entries)]
        df=sum(v)**2/sum(a*a/(item[0]-1) for a,item in zip(v,entries))
        estimate=sum(c*item[1] for c,item in zip(weights,entries))
        lower=estimate-stats.t.isf(.025,df)*math.sqrt(sum(v))
        self.assertIn(f"Inf {lower:.8f}"[:15],out)
        self.assertIn("Satterthwaite [A]",out)

    def test_i02_variance_menu_without_mean_and_f_pretest(self):
        v = console(["8","4","1","1","Prueba nueva","puntos","20","1","8","2","2","5","3",
                     "0","1",".05","0","1","1","0","0","0","0","1"])
        self.assertIn("48.64",v)
        self.assertNotIn("Media muest.",v)
        keys = ["8","2","1"]+mean_source("Modif.",8,94,8)+mean_source("Original",10,98,6)
        keys += ["2","0","2","1","","0","1",".10","0","1","5","f","0","0","1","0","1",".05","0","1",
                 "1","0","8","1","0","0","0","0","0","1"]
        out=console(keys)
        self.assertIn("Lectura F previa",out)
        self.assertIn("t Welch",out)
        self.assertGreaterEqual(out.count("p = 0.414"),2)

    def test_i05_es24_conditional_menu(self):
        out = console(["8","13","1","1","1","Candidato2/blanco","116","139","1","0","1",".05",
                       "0","1","1","0","0","0","0","1"])
        self.assertIn("p = 0.168173",out)
        self.assertIn("H0:",out)


if __name__=="__main__":
    print(f"Candidata: {RELEASE}; SciPy {scipy.__version__}",flush=True)
    unittest.main(verbosity=2)

