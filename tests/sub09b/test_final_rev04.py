from contextlib import redirect_stdout
from fractions import Fraction as Q
import io
import math
import os
from pathlib import Path
import runpy
import sys
from types import ModuleType
import unittest
from unittest.mock import patch

ROOT = Path(os.environ.get("FINAL_PROJECT_ROOT", Path(__file__).resolve().parents[2]))
SOURCE = ROOT / "02_Desarrollo/Micropython/03_FINAL"
ARCHIVE = Path(__file__).resolve().parents[1]
RELEASE = Path(os.environ.get("FINAL_TEST_RELEASE", ARCHIVE / "MicroPython"))
EXAMPLE_DIR = ARCHIVE / "Ejemplos" if (ARCHIVE / "Ejemplos/PC4_MANT").is_dir() else SOURCE / "Ejemplos_Rev04"
EXAMPLES = Path(os.environ.get("FINAL_TEST_EXAMPLES", EXAMPLE_DIR))
sys.path[:0] = [str(RELEASE)] if (RELEASE / "FININI.py").is_file() else [str(SOURCE), str(ROOT/"06_Salidas/PC4/MicroPython")]

import DEUI
import FDIST
import FDATA as D
import FGRAPH
import FIMPORT
import FINUI as UI
import FVIEW as V
import PC4CAL as C
import RGDIA
import RGFIT as M
import RGINF as I
import RGREP as R
import RGSEL
import RGSUM
import RGUI
import TSCORE
import TSUI
import TSVALID

X = (-2,-1,0,1,2)
Y = (-2,-2,1,2,6)
X2 = (1,0,-2,0,1)


def console(sequence, call):
    out = io.StringIO()
    keys = iter(["" if key=="_" else key for key in sequence.split()] if isinstance(sequence,str) else sequence)
    with patch("builtins.input", side_effect=keys), redirect_stdout(out):
        val = call()
    return val,out.getvalue()


def example(name, kind, session):
    return session.store(kind, *runpy.run_path(str(EXAMPLES/name/"FDATOS.py"))[kind])


def setup(y=Y, x=(X,)):
    session = D.Session()
    specs = tuple((i+1,"x",None) for i in range(len(x)))
    return session,session.store("REG",(len(x),True,specs),list(zip(y,*x)))


def normal_eq(data):
    y = [Q(str(row[0])) for row in data]
    x = [[Q(1)]+[Q(str(v)) for v in row[1:]] for row in data]
    cols = list(zip(*x))
    p = len(cols)
    mat = [[sum(a*b for a,b in zip(c,d)) for d in cols]
           +[sum(a*b for a,b in zip(c,y))]+[Q(i==j) for j in range(p)] for i,c in enumerate(cols)]
    for i in range(p):
        pivot = mat[i][i]
        mat[i] = [value/pivot for value in mat[i]]
        for j in range(p):
            if i!=j:
                scale = mat[j][i]
                mat[j] = [a-scale*b for a,b in zip(mat[j],mat[i])]
    beta = [row[p] for row in mat]
    sse = sum((v-sum(a*b for a,b in zip(row,beta)))**2 for v,row in zip(y,x))
    return beta,sse,[row[p+1:] for row in mat]


class Rev04(unittest.TestCase):
    def tearDown(self):
        UI._session = UI._paused = None

    def test_dbca_comparison_through_finini(self):
        session = D.Session()
        example("DBCA","EXP",session)
        UI._session = session
        _,out = console("2 3 2 1 1 0 1 0 _ 0 0 6 2 1 _ f f f f f f f f 0 0 0 0 0 1",UI.main)
        for phrase in ("1 DCA vs DBCA", "MSE red/comp 6.3", "F parcial 16.9", "gl 3,6", "SSE 63",
                       "gl E 9", "MSE 7", "SSE 6.6667", "MSE 1.1111", "Red omite Bloque", "Fcrit 4.7571"):
            self.assertIn(phrase,out)
        self.assertNotIn("EE: primer",out)
        self.assertIsNone(UI._session)

    def test_contextual_comparison_routes(self):
        session = D.Session()
        a = example("ZINC","EXP",session)
        menu = DEUI.Menu(session,None)
        menu.active = menu.model(a,2,("A","B"))
        for route, omitted, test in (("2 1","Red omite B, AB","F parcial"), ("3 2","Red omite A","F parcial"),
                                      ("4","Red omite AB","F parcial 0.2259")):
            request,out = console(route,menu.compare_prepare)
            self.assertNotIn("DCA vs DBCA",out)
            report = str(list(menu.compare_report(request,True)))
            self.assertIn(omitted,report)
            self.assertIn(test,report)

    def test_zinc_import_and_best_identification(self):
        session = D.Session()
        module = ModuleType("FDATOS")
        module.__dict__.update(runpy.run_path(str(EXAMPLES/"ZINC/FDATOS.py")))
        with patch.dict(sys.modules,{"FDATOS":module}):
            console("0 3 0 1",lambda:FIMPORT.load(session))
        data = session.sets[1]
        menu = DEUI.Menu(session,None)
        menu.active = menu.model(data,2,("A","B"))
        _,out = console("5 1 5 3 2 _ f f f 0 0 0",menu.run)
        for line in ("Mejor obs. (min Y)","A Tipo B (2)","B Arequipa (3)","IC nominal 95%","Est 0.0527"):
            self.assertIn(line,out)
        copied = session.duplicate(1)
        self.assertEqual(session.labels[copied[0]]["B"][3],"Arequipa")
        rows = [(1.,)+data[4][0][1:]]+list(data[4][1:])
        session.store("EXP",data[3],rows,1)
        self.assertEqual(session.labels[1]["A"][2],"Tipo B")
        session.delete(1)
        self.assertNotIn(1,session.labels)

    def test_numeric_only_best_and_labels_validation(self):
        session = D.Session()
        data = example("ZINC","EXP",session)
        menu = DEUI.Menu(session,None)
        menu.active = menu.model(data,2,("A","B"))
        _,out = console("5 1 5 3 2 _ f f 0 0 0",menu.run)
        self.assertIn("A nivel 2",out)
        self.assertIn("B nivel 3",out)
        with self.assertRaises(ValueError):
            D.experiment_labels(data[3],{"B":{0:"X"}})

    def test_centered_uncentered_and_global_f(self):
        session,data = setup()
        cfg = M.defaults(data)
        centered = M.fit(session,data,cfg)
        uncentered = M.fit(session,data,(False,cfg[1],False))
        self.assertAlmostEqual(centered["beta"][0],1.)
        self.assertAlmostEqual(centered["beta"][1],2.)
        self.assertAlmostEqual(centered["SSE"],4.)
        for model,total,dof in ((centered,44.,(1,3,4)),(uncentered,49.,(1,4,5))):
            rows,result = C.anova(model,model["intercept"])
            self.assertAlmostEqual(rows[2][1],total)
            self.assertEqual(tuple(row[2] for row in rows),dof)
            self.assertAlmostEqual(result["F"],30. if model is centered else 160/9)
        self.assertNotIn("X",centered)

    def test_t_general_restriction_and_incompatible(self):
        session,data = setup()
        fit = M.fit(session,data,M.defaults(data))
        cov = M.covariance(fit)
        t = C.hypothesis(fit["beta"],cov,3,[[0,1]],[0.])
        self.assertAlmostEqual(t["t"],math.sqrt(30))
        txt = str(list(I.hypothesis(fit,([[0,1]],[0.],0),.05,True)))
        self.assertIn("F 30",txt)
        self.assertIn("R=K'",txt)
        with self.assertRaises(ValueError):
            C.hypothesis(fit["beta"],cov,3,[[0,1],[0,2]],[0.,1.])

    def test_pc4_2026_joint_hypothesis_against_fraction_solver(self):
        session = D.Session()
        data = example("PC4_MANT","REG",session)
        fit = M.fit(session,data,M.defaults(data))
        beta,sse,inverse = normal_eq(data[4])
        for observed,expected in zip(fit["beta"],beta):
            self.assertAlmostEqual(observed,float(expected),places=10)
        self.assertAlmostEqual(fit["SSE"],float(sse),places=10)
        a,b,c = inverse[1][1],inverse[3][1],inverse[3][3]
        d,e = beta[1]-2,beta[3]-1
        expect = float((c*d*d-2*b*d*e+a*e*e)/(a*c-b*b)/(2*sse/12))
        r = C.hypothesis(fit["beta"],M.covariance(fit),12,[[0,1,0,0],[0,0,0,1]],[2.,1.])
        self.assertAlmostEqual(r["F"],expect,places=8)
        self.assertAlmostEqual(r["p"],(1+2*expect/12)**-6,delta=1e-20)

    def test_nested_raw_and_summary_f(self):
        session,data = setup(x=(X,X2))
        cfg = M.defaults(data)
        model = M.fit(session,data,cfg)
        r = M.reduced(session,data,cfg,model,(0,),.05)
        self.assertAlmostEqual(r["F"],.4)
        self.assertEqual((r["gl1"],r["gl2"]),(1,2))
        with self.assertRaises(ValueError):
            M.reduced(session,data,cfg,model,(0,1),.05)
        menu = RGUI.Menu(session,None)
        _,out = console("5 1 2 1 5 3 2 4 3.333333333333333 _ f 0 0 0",menu.run)
        self.assertIn("F 0.4",out)
        self.assertIn("Misma Y, filas",out)

    def test_prediction_intervals_and_beta_combinations(self):
        session,data = setup()
        model = M.fit(session,data,M.defaults(data))
        ic,ip = I.limits(model,[1.,2.],.05,False),I.limits(model,[1.,2.],.05,True)
        self.assertAlmostEqual(ic["centro"],5.)
        self.assertAlmostEqual(ic["EE"],math.sqrt(.8))
        self.assertAlmostEqual(ip["EE"],math.sqrt(32/15))
        self.assertAlmostEqual(ic["inf"],5-3.182446305*math.sqrt(.8),delta=2e-6)
        self.assertAlmostEqual(ip["sup"],5+3.182446305*math.sqrt(32/15),delta=2e-6)
        comb = I.limits(model,[1.,-1.],.05,False)
        self.assertAlmostEqual(comb["centro"],-1.)
        self.assertAlmostEqual(comb["EE"],math.sqrt(.4))

    def test_transformed_recipes_log_and_backtransform(self):
        predictors = ((0,1,2,3,4),(1,2,3,2,1))
        y = tuple(math.exp(v) for v in (1.05,1.33,1.9,2.46,3.0))
        session,data = setup(y,predictors)
        cfg = (True,((1,"pot",2),(2,"dummy",2),(1,"mul",2)),True)
        self.assertEqual(M.prediction_vector(cfg,[3,2]),[1.,9.,1.,6.])
        model = M.fit(session,data,cfg)
        self.assertEqual(model["p"],4)
        msg = str(list(I.interval(model,cfg,("IC media",[1.,9.,1.,6.],"3"),.05,True)))
        self.assertIn("Media geom./mediana",msg)
        self.assertEqual(data[4][0][0],y[0])

    def test_subsets_stepwise_and_t_no_intercept(self):
        for intercept in (True,False):
            subset,cache,_ = RGSEL.selection(Y,(X,X2),"todos",intercept=intercept)
            self.assertIsNone(subset)
            self.assertEqual(cache[()]["p"],int(intercept))
            self.assertAlmostEqual(cache[()]["SSE"],44. if intercept else 49.)
            self.assertAlmostEqual(cache[(0,1)]["Cp"],2+int(intercept))
            chosen,_,events = RGSEL.selection(Y,(X,X2),"stepwise",intercept=intercept)
            self.assertEqual(chosen,(0,))
            first = next(e for e in events if e[4])
            self.assertAlmostEqual(first[3]["F"],30. if intercept else 160/9)
            t = RGSEL.selection(Y,(X,X2),"t",intercept=intercept)
            self.assertAlmostEqual(next(e for e in t[2] if e[4])[3]["t"],math.sqrt(first[3]["F"]))
        self.assertEqual(RGSEL.selection(Y,(X,X2),"stepwise"),C.selection(Y,(X,X2),"stepwise"))

    def test_fit_rank_and_zero_degrees(self):
        for cols in (((1,1,1,1,1),),(X,X)):
            session,data = setup(x=cols)
            with self.assertRaises(ValueError):
                M.fit(session,data,M.defaults(data))
        session,data = setup((3,4),((1,2),))
        with self.assertRaises(ValueError):
            M.fit(session,data,M.defaults(data))

    def test_lack_of_fit_groups_by_design(self):
        session,data = setup((0,2,1,3,4,8),((0,0,1,1,2,2),))
        cfg = M.defaults(data)
        model = M.fit(session,data,cfg)
        loa = C.lack_of_fit(M.rows_model(model,data,cfg))
        self.assertAlmostEqual(loa["F"],.75)
        self.assertEqual((loa["g"],loa["glLF"],loa["glPE"]),(3,1,3))
        self.assertAlmostEqual(loa["SSPE"],12.)
        menu = RGUI.Menu(session,lambda *_:data)
        _,out = console("8 2 1 4 _ f f f 0 0 0",menu.run)
        self.assertIn("SSPE 12",out)
        self.assertIn("g configs=3",out)
        s,d = setup((0,0,1,1,2))
        conf = M.defaults(d)
        with self.assertRaisesRegex(ValueError,"Sin replicas"):
            C.lack_of_fit(M.rows_model(M.fit(s,d,conf),d,conf))

    def test_summary_anova_above_raw_parameter_limit(self):
        model,_ = console("12 6 1 4 2 .5",RGSUM.anova)
        rows,f = C.anova(model,True)
        self.assertEqual((model["p"],model["gl"]),(6,6))
        self.assertEqual(rows[2][1],24.)
        self.assertAlmostEqual(f["F"],1.2)

    def test_products_summary_reused_across_menus(self):
        menu = RGUI.Menu(D.Session(),lambda *_:self.fail("Pide filas otra vez"))
        _,out=console("1 1 2 1 5 2 1 5 0 10 5 20 49 f f 0 0 2 1 _ 0 0 4 1 3 0 0 0",menu.run)
        self.assertIn("F 30",out)
        self.assertIn("Cov(beta) estimada",out)
        self.assertIs(menu.summaries[1],menu.summaries[4])
        self.assertNotIn("resid",menu.summaries[1])

    def test_covariance_summary_interval_only_for_estimable_target(self):
        menu = RGUI.Menu(D.Session(),None)
        _,out = console("6 1 2 3 2 12 1 1 2 0.4 0.02 0.1 1 1 _ 0 8 3 1 3 0 0",menu.run)
        self.assertIn("IC b1 95%",out)
        self.assertIn("Se necesita X'X",out)

    def test_distribution_reference_and_interface(self):
        self.assertAlmostEqual(FDIST.probability(1,(0.,1.),3,1.96),math.erfc(1.96/math.sqrt(2)),places=8)
        self.assertAlmostEqual(FDIST.probability(2,(1,),2,1.),.25,places=8)
        self.assertAlmostEqual(FDIST.probability(3,(2,6),2,3.),.125,places=8)
        self.assertAlmostEqual(FDIST.probability(4,(2,),2,4.),math.exp(-2),places=8)
        cut = FDIST.quantile(4,(2,),2,.05)[0]
        self.assertAlmostEqual(cut,-2*math.log(.05),places=7)
        with self.assertRaises(ValueError):
            FDIST.quantile(4,(2,),3,.05)
        _,out = console(["5","1","2","","","3",".05","0","0","0","0","1"],UI.main)
        self.assertIn("1.959964",out)
        self.assertIn("Dos colas",out)

    def test_regression_modes_reuse_config_and_fit_through_finini(self):
        session,_ = setup()
        UI._session = session
        keys = ("2 1 1 3 0 1 1 0 1 1 0 2 0 0 "
                "2 1 _ 0 0 3 1 1 0 1 _ 0 0 6 1 4 1 2 _ 0 0 0 0 0 1")
        with patch.object(C,"fit",wraps=C.fit) as fits:
            _,out = console(keys,UI.main)
        self.assertIn("OBJETIVO",out)
        self.assertIn("F 30",out)
        self.assertIn("t 5.477226",out)
        self.assertIn("IP Y individual 95%",out)
        self.assertEqual(fits.call_count,1)

    def test_reopen_selection_and_invalidate_cache(self):
        session,data = setup(x=(X,X2))
        menu = RGUI.Menu(session,lambda *_:data)
        _,out = console("7 1 1 2 _ _ 0 8 6 0 2 1 _ 0 0 0",menu.run)
        self.assertIn("Modelo activo actualizado",out)
        self.assertIn("F 30",out)
        old = M.fit(session,data,menu.config)
        rows = [(42,)+data[4][0][1:]]+list(data[4][1:])
        edited = session.store("REG",data[3],rows,data[0])
        self.assertNotIn(data[0],session.reg_specs)
        self.assertFalse(session.results)
        self.assertNotAlmostEqual(M.fit(session,edited,menu.config)["SSE"],old["SSE"])

    def test_regression_graph_pause_and_resume(self):
        session,data = setup()
        UI._session = session
        with patch.object(FGRAPH,"draw",side_effect=lambda *_:print("SHOW")):
            _,out = console("2 1 9 1 0 1 1 2",UI.main)
        self.assertTrue(out.rstrip().endswith("SHOW"))
        self.assertEqual(UI._paused[0],"1")
        self.assertIs(UI._session.sets[1],data)
        _,out = console("2 0 0 0 0 0 1",UI.main)
        self.assertIn("e vs Yhat",out)

    def test_zeta_test_values_do_not_leak_to_train(self):
        session = D.Session()
        data = example("ZETA","SER",session)
        changed = list(data[4][:16])+[(r[0],r[1]+200,r[2]+10,r[3]-4) for r in data[4][16:]]
        other = session.store("SER",data[3],changed)
        a,b = TSCORE.Data(data),TSCORE.Data(other)
        cfg = TSCORE.config()
        for key in ("model","idx"):
            self.assertEqual(TSCORE.fit(a,16,cfg)[key],TSCORE.fit(b,16,cfg)[key])
        first,last = [TSVALID.validate(s,16,4,cfg,.05) for s in (a,b)]
        for kind in ("Clasica","RLM","Dummy","Otra tendencia"):
            if type(first[kind]) is not str:
                self.assertEqual(first[kind][2],last[kind][2])
        self.assertEqual([r[2] for r in first["Clasica"][1]],[r[2] for r in last["Clasica"][1]])
        self.assertNotEqual(first["Clasica"][0]["RMSE"],last["Clasica"][0]["RMSE"])

    def test_series_configuration_menu_and_shared_cache(self):
        session = D.Session()
        series = example("ZETA","SER",session)
        menu = TSUI.Menu(session,lambda *_:series)
        _,out = console("7 1 _ 0 8 5 f f 0 0 0",menu.run)
        self.assertIn("Train 16 test 4",out)
        self.assertIn("Ultima 2025-T4",out)
        self.assertIn("p 4; fase 0 1",out)
        reg = example("PC4_MANT","REG",session)
        base = M.defaults(reg)
        for i in range(8):
            cols = tuple(base[1][j] for j in range(3) if i & (1<<j))
            M.fit(session,reg,(True,cols,False))
        self.assertLessEqual(len(session.results),D.MAX_RESULTS)
        self.assertIs(session.sets[series[0]],series)
        self.assertIs(session.sets[reg[0]],reg)

    def test_manual_routes_glh_partial_and_diagnostic(self):
        session,data = setup(x=(X,X2))
        menu = RGUI.Menu(session,lambda *_:data)
        keys = "4 2 1 1 1 1 0 1 0 0 1 _ f f 0 0 5 2 1 _ f f f 0 0 8 2 6 f 0 0 0"
        _,out = console(keys,menu.run)
        self.assertIn("Restricciones q=1",out)
        self.assertIn("F 24",out)
        self.assertIn("F 0.4",out)
        self.assertIn("Comp: X1, X2",out)
        self.assertIn("Cook",out)

    def test_manual_routes_series_indices_forecast_and_experimental_anova(self):
        session = D.Session()
        series = example("SER_CORTA","SER",session)
        menu = TSUI.Menu(session,lambda *_:series)
        _,out = console("3 1 f f 0 0 6 1 f f 0 0 0",menu.run)
        self.assertIn("-1.166667",out)
        self.assertIn("2026-T1\nYhat = 6.761905",out)
        design = example("DCL","EXP",session)
        menu = DEUI.Menu(session,lambda *_:design)
        _,out = console("4 1 1 0 _ f f 0 0 0",menu.run)
        self.assertIn("Trat F 8.2706",out)

    def test_qr_formula_without_refit_after_alpha_or_scenario(self):
        session,data = setup()
        menu = RGUI.Menu(session,lambda *_:data)
        keys = "6 1 1 1 3 2 2 _ 0 8 4 .01 2 f 0 8 3 1 4 2 2 _ 0 0 0"
        with patch.object(C,"fit",wraps=C.fit) as fits:
            _,out = console(keys,menu.run)
        self.assertEqual(fits.call_count,1)
        self.assertIn("IC media 95%",out)
        self.assertIn("IC media 99%",out)
        self.assertIn("IP Y individual 99%",out)

    def test_no_intercept_selection_route_from_options(self):
        session,data = setup(x=(X,X2))
        menu = RGUI.Menu(session,lambda *_:data)
        keys = ["1","8","2","1","0","12","1","0","7","1","1","f","f","f","f","f","f","0","0","0"]
        _,out = console(keys,menu.run)
        self.assertIn("Sin intercepto",out)
        self.assertIn("p 0 SSE 49",out)
        self.assertEqual(menu.config[0],False)

    def test_series_physical_protocol_99_percent_routes_in_console(self):
        s = D.Session()
        data = example("SER_CORTA","SER",s)
        menu = TSUI.Menu(s,lambda *_:data)
        keys = "6 9 .01 7 3 2026 2 f f f f 0 3 f f f f 0 0 0"
        _,out = console(keys,menu.run)
        for phrase in ("2026-T1  99%", "5.524695", "8.774818", "2026-T4"):
            self.assertIn(phrase,out)


if __name__ == "__main__":
    unittest.main()
