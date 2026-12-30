import ast
from contextlib import redirect_stdout
from fractions import Fraction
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
BASE = ROOT / "06_Salidas/PC4/MicroPython"
ARCHIVE_ROOT = Path(__file__).resolve().parents[1]
RELEASE = os.environ.get("FINAL_TEST_RELEASE", str(ARCHIVE_ROOT / "MicroPython"))
PACKAGED = (Path(RELEASE) / "FININI.py").is_file()
EXAMPLE_DIR = ARCHIVE_ROOT / "Ejemplos" if (ARCHIVE_ROOT / "Ejemplos").is_dir() else SOURCE / "Ejemplos_Rev03"
EXAMPLES = Path(os.environ.get("FINAL_TEST_EXAMPLES", EXAMPLE_DIR))
sys.path[:0] = [RELEASE] if PACKAGED else [str(SOURCE), str(BASE)]

import DECAL as M
import DECAP
import DEDIA
import DEINF as I
import DEPOST
import DEUI
import FDATA as D
import FGRAPH
import FIMPORT
import FINUI as UI
import FVIEW as V
import TSCORE


def example(name, kind="EXP", session=None):
    ns = runpy.run_path(str(EXAMPLES / name / "FDATOS.py"))
    return (session if session is not None else D.Session()).store(kind, *ns[kind])


def fixed_sc(rows, cols):
    values = [Fraction(str(row[0])) for row in rows]
    totals = {}
    counts = {}
    for row, y in zip(rows, values):
        key = tuple(row[i] for i in cols)
        totals[key] = totals.get(key, 0) + y
        counts[key] = counts.get(key, 0) + 1
    return sum(totals[k] ** 2 / counts[k] for k in totals) - sum(values) ** 2 / len(values)


def console(answers, callback):
    stream = io.StringIO()
    with redirect_stdout(stream), patch("builtins.input", side_effect=answers):
        value = callback()
    return value, stream.getvalue()


class Plot:
    def __init__(self):
        self.points = set()
        self.frames = 0

    def clear_screen(self):
        self.points.clear()

    def draw_string(self, *args):
        pass

    def set_pixel(self, x, y, color):
        assert 0 <= x <= 383 and 0 <= y <= 191
        self.points.add((x, y, color))

    def show_screen(self):
        self.frames += 1


class Designs(unittest.TestCase):
    def partition(self, data, design, fields, indices):
        fit = M.table(data, design, fields)
        rows = data[4]
        total = fixed_sc(rows, (0,))
        expected = [fixed_sc(rows, (i,)) for i in indices]
        if design == 2:
            expected.append(fixed_sc(rows, indices) - sum(expected))
        for term, sc in zip(fit["terms"], expected):
            self.assertAlmostEqual(term[1], float(sc), places=10)
        self.assertAlmostEqual(fit["SST"], float(total), places=10)
        self.assertAlmostEqual(fit["SSE"], float(total-sum(expected)), places=10)
        self.assertAlmostEqual(sum(fit["e"]), 0, places=10)
        return fit

    def test_dca_real_balanced_es26(self):
        values = ((8,10,13,12,7,14),(18,12,15,17,17,16),(20,25,18,19,22,27))
        rows = [(y, i+1) for i, group in enumerate(values) for y in group]
        data = D.Session().store("EXP", ("Trat",), rows)
        fit = self.partition(data, 0, ("Trat",), (1,))
        self.assertEqual((fit["n"],fit["gl"]), (18,15))
        self.assertEqual(fit["parts"][0][1], {1:64,2:95,3:131})
        self.assertTrue(M.f_row(fit["terms"][0][1],2,fit,.05)["rechaza"])

    def test_dca_unequal_weighted_grand(self):
        fit = self.partition(example("DCA_DESIGUAL"),0,("Trat",),(1,))
        self.assertEqual(fit["parts"][0][0],{1:3,2:2,3:4})
        self.assertAlmostEqual(fit["mu"],90/9)
        self.assertEqual(fit["gl"],6)

    def test_dbca_complete_and_block_order(self):
        data = example("DBCA")
        fit = self.partition(data,1,("Trat","Bloque"),(1,2))
        self.assertEqual(fit["gl"],6)
        fields, keys = DECAP.layout(1,3,4,by_block=True)
        self.assertEqual(keys[:4],[(1,1),(2,1),(3,1),(1,2)])
        self.assertEqual(fields,("Trat","Bloque"))
        self.assertAlmostEqual(I.contrast(fit,{1:1,2:-1})[1],math.sqrt(2*fit["MSE"]/4))

    def test_missing_duplicates_and_unbalanced_cells(self):
        db = example("DBCA")
        fa = example("ZINC")
        for data, design, fields in ((db,1,("Trat","Bloque")),(fa,2,("A","B"))):
            for rows in (data[4][3:],data[4][1:],data[4]+data[4][:1]):
                with self.subTest(design=design,rows=len(rows)), self.assertRaises(ValueError):
                    M.table(data[:4]+(rows,),design,fields)
        data = fa[:4]+(fa[4][::3],)
        with self.assertRaisesRegex(ValueError,"r=1"):
            M.table(data,2,("A","B"))

    def test_zinc_exam_anova_and_selected_cell(self):
        fit = self.partition(example("ZINC"),2,("A","B"),(1,2))
        self.assertEqual(tuple([x[2] for x in fit["terms"]]+[fit["gl"],fit["n"]-1]),(1,2,2,12,17))
        for term, expected in zip(fit["terms"],(1.646301,229.771932,.225873)):
            self.assertAlmostEqual(M.f_row(term[1],term[2],fit,.05)["F"],expected,places=5)
        best = I.contrast(fit,{(2,3):1.})
        for n, expected in zip((best[0],best[6],best[7]),(.052666667,.018004185,.087329148)):
            self.assertAlmostEqual(n,expected,places=8)

    def test_factorial_summary_exam_and_anchors(self):
        means = (109.5,112.5,108.5,111.,110.5,110.,115.,113.5,116.5)
        total = M.factorial_summary(3,3,2,means,"SST",151.778)
        self.assertEqual(total["gl"],9)
        self.assertAlmostEqual(total["SSE"],151.778-float(fixed_sc([(v,i) for i,v in enumerate(means)],(1,)))*2)
        for source,value,f in (("SSE",total["SSE"],None),("MSE",total["MSE"],None),
                               ("CM/F",total["MSE"]*2,2)):
            fit = M.factorial_summary(3,3,2,means,source,value,f)
            self.assertAlmostEqual(fit["SSE"],total["SSE"])
            self.assertIsNone(fit["e"])
        with self.assertRaisesRegex(ValueError,"SST menor"):
            M.factorial_summary(3,3,2,means,"SST",10.)

    def test_dcl_exam_and_treatment_pattern(self):
        data = example("DCL")
        fit = self.partition(data,3,("Trat","Fila","Col"),(1,2,3))
        self.assertEqual(fit["gl"],6)
        self.assertEqual(fit["parts"][0][1],{1:345,2:315,3:292,4:374})
        self.assertAlmostEqual(I.contrast(fit,{1:1,2:-1})[1],math.sqrt(2*fit["MSE"]/4))
        with self.assertRaisesRegex(ValueError,"repeticion"):
            M.table(data[:4]+(((84.,2,1,1),)+data[4][1:],),3,("Trat","Fila","Col"))
        with self.assertRaises(ValueError):
            DECAP.layout(3,3,treatments=[1,2,3]*3)

    def test_zero_df_and_perfect_fit(self):
        session = D.Session()
        no_gl = session.store("EXP",("Trat",),[(4,1),(5,2)])
        fit = M.table(no_gl,0,("Trat",))
        self.assertIsNone(fit["MSE"])
        data = session.store("EXP",("Trat",),[(4,1),(4,1),(5,2),(5,2)])
        fit = M.table(data,0,("Trat",))
        self.assertEqual(fit["MSE"],0)
        self.assertIsNone(M.f_row(1,1,fit,.05))
        with self.assertRaises(ValueError):
            I.contrast(fit,{1:1.})

    def test_dca_difference_mean_effect_and_prediction(self):
        fit = M.table(example("DCA_DESIGUAL"),0,("Trat",))
        mse = fit["MSE"]
        a = I.contrast(fit,{1:1.,2:-1.})
        self.assertAlmostEqual(a[0],19/3-19/2)
        self.assertAlmostEqual(a[1],math.sqrt(mse*(1/3+1/2)))
        effect = I.contrast(fit,I.effect(fit,{1:1.}))
        self.assertAlmostEqual(effect[1],math.sqrt(mse*(1/3-1/9)))
        mean, ip = I.contrast(fit,{1:1.}), I.contrast(fit,{1:1.},prediction=True)
        self.assertAlmostEqual(ip[1]**2-mean[1]**2,mse)
        self.assertAlmostEqual(a[5],2.446911851,delta=4e-7)

    def test_factorial_marginal_interaction_and_simple_effect(self):
        fit = M.table(example("ZINC"),2,("A","B"))
        marginal = I.subtract(I.weights(fit,"A",1),I.weights(fit,"A",2))
        self.assertAlmostEqual(I.contrast(fit,marginal)[1]**2,2*fit["MSE"]/9)
        cell = I.contrast(fit,I.interaction(fit,1,1))
        self.assertAlmostEqual(cell[1]**2,fit["MSE"]/9)
        self.assertAlmostEqual(cell[0],.390-(.390+.115+.0626666666667)/3-(.390+.361)/2+fit["mu"],places=8)
        # Efecto A1 dentro de B1 is half the difference at B1.
        request,_ = console(["3","0","4","1","1","1"],lambda:DEPOST.prepare(fit))
        self.assertEqual(request[2],{(1,1):.5,(2,1):-.5})

    def test_lsd_bonferroni_and_protected(self):
        fit = M.table(example("ZINC"),2,("A","B"))
        keys = sorted(fit["parts"][1][0])
        levels = {j:I.weights(fit,"B",j) for j in keys}
        pairs = I.pair_list(keys)
        ordinary = list(I.comparisons(fit,levels,pairs,.05,"lsd",source="B"))
        protected = list(I.comparisons(fit,levels,pairs,.05,"protegido",source="B"))
        self.assertEqual(ordinary,protected)
        bonf = list(I.comparisons(fit,levels,pairs,.05,"bonf",source="B"))
        self.assertEqual(len(bonf),3)
        self.assertGreater(bonf[-1][2][5],ordinary[-1][2][5])
        self.assertAlmostEqual(bonf[-1][2][4],min(1,3*ordinary[-1][2][3]))
        a = {j:I.weights(fit,"A",j) for j in (1,2)}
        with self.assertRaisesRegex(ValueError,"no significativa"):
            list(I.comparisons(fit,a,[(1,2)],.05,"protegido",source="A"))

    def test_nested_efficiency_and_reusing_rows(self):
        data = example("DBCA")
        fit = M.table(data,1,("Trat","Bloque"))
        reduced = M.table(data,0,("Trat",))
        ratio, test = I.eff(reduced,fit,.05)
        self.assertAlmostEqual(ratio,(reduced["SSE"]/9)/(fit["SSE"]/6))
        self.assertAlmostEqual(test["F"],float(fixed_sc(data[4],(2,)))/3/fit["MSE"])
        with self.assertRaisesRegex(ValueError,"mismas filas"):
            I.eff(M.table(example("DBCA"),0,("Trat",)),fit,.05)
        fact = M.table(example("ZINC"),2,("A","B"))
        _, test = I.eff(I.additive(fact),fact,.05)
        self.assertAlmostEqual(test["F"],.225873,places=5)

    def test_bartlett_against_chi_square_one_df(self):
        test = I.bartlett([(1,2,3),(2,4,6)])
        chi = (4*math.log(2.5)-2*math.log(4))/1.25
        self.assertAlmostEqual(test["pool"],2.5)
        self.assertAlmostEqual(test["factor"],1.25)
        self.assertAlmostEqual(test["stat"],chi)
        self.assertAlmostEqual(test["p"],math.erfc(math.sqrt(chi/2)),places=8)
        with self.assertRaisesRegex(ValueError,"positivas"):
            I.bartlett([(1,1,1),(2,4,6)])
        with self.assertRaisesRegex(ValueError,"ni>=2"):
            I.bartlett([(1,),(2,4,6)])
        fit = M.table(example("DBCA"),1,("Trat","Bloque"))
        with self.assertRaisesRegex(ValueError,"Bartlett no automatico"):
            DEDIA.homogeneity(fit,.05)

    def test_real_order_diagnostics_and_homogeneity_groups(self):
        zinc = M.table(example("ZINC"),2,("A","B"))
        with self.assertRaisesRegex(ValueError,"orden experimental"):
            DEDIA.ordered(zinc)
        self.assertEqual(DEDIA.homogeneity(zinc,.05)[1]["gl"],5)
        data = D.Session().store("EXP",("Trat","Orden"),[(4,1,4),(1,1,1),(3,1,2),(3,2,3),(5,2,6),(2,2,5)])
        fit = M.table(data,0,("Trat",))
        self.assertEqual([k for k,y in DEDIA.ordered(fit)],list(range(1,7)))
        self.assertIn("Rachas",str(list(DEDIA.report(fit,3,.05,True))))

    def test_experimental_profiles_and_scatter_pixels(self):
        fit = M.table(example("ZINC"),2,("A","B"))
        for mode in (1,3,5,6,7):
            title, curves, labels, join = DEDIA.graph(fit,mode)
            plot = Plot()
            FGRAPH.draw(title,curves,labels,connect=join,plot=plot)
            pixels = sum(color==FGRAPH.COLORS[0] for _,_,color in plot.points)
            self.assertEqual(plot.frames,1)
            self.assertTrue(pixels>100 if mode==1 else 0<pixels<=36)
            if mode==5:
                self.assertGreater(sum(color==FGRAPH.COLORS[1] for _,_,color in plot.points),100)

    def test_revision_invalidation_and_rebinding(self):
        session = D.Session()
        data = example("DBCA",session=session)
        menu = DEUI.Menu(session,lambda *args: session.sets[data[0]])
        first = menu.model(data,0,("Trat",))
        self.assertIs(menu.model(data,0,("Trat",)),first)
        self.assertIs(menu.model(data,1,("Trat","Bloque"))["data"],first["data"])
        rows = [(20.,1,1)]+list(data[4][1:])
        edited = session.store("EXP",data[3],rows,data[0])
        self.assertEqual(edited[:2],(1,2))
        self.assertFalse(session.results)
        self.assertNotEqual(menu.model(edited,0,("Trat",))["mu"],first["mu"])

    def test_menu_modes_keep_fit_and_theory_needs_no_rows(self):
        session = D.Session()
        data = example("DCA_DESIGUAL",session=session)
        menu = DEUI.Menu(session,lambda *_: data)
        with patch.object(M,"table",wraps=M.table) as compute:
            _, out = console(["1","3","0","1","1","0","","0","2","0","0","0"],menu.run)
        self.assertIn("DCA: unidades",out)
        self.assertIn("N 9",out)
        self.assertEqual(compute.call_count,1)
        empty = DEUI.Menu(D.Session(),lambda *_: self.fail("Teoria pidio datos"))
        console(["4","3","0","0","0"],empty.run)

    def test_structured_capture_backtrack_cancel_and_confirm(self):
        session = D.Session()
        data,_ = console(["2","2","2","3","10","b","11","12","13","14","15","0","4","0","1"],
                         lambda:DECAP.take(session,0))
        self.assertEqual([row[0] for row in data[4]],[11,12,13,14,15])
        with self.assertRaises(V.Cancel):
            console(["2","1","2","99","x"],lambda:DECAP.take(session,0))
        self.assertEqual(len(session.sets),1)

    def test_experiment_graph_returns_to_same_fit(self):
        session = D.Session()
        data = example("ZINC",session=session)
        menu = DEUI.Menu(session,lambda *_: data)
        menu.topic = 8
        menu.active = menu.model(data,2,("A","B"))
        UI._paused = None
        with patch.object(FGRAPH,"draw",side_effect=lambda *_:print("SHOW")):
            value,out = console(["1","1"],lambda:UI.procedures(session,("3",menu)))
        self.assertTrue(value and out.rstrip().endswith("SHOW"))
        self.assertIs(UI._paused[1],menu)
        with patch.object(M,"table",side_effect=AssertionError("Reajuste")):
            _,out = console(["2","0","0","0","0"],lambda:UI.procedures(session,UI._paused))
        self.assertIn("Perfil interaccion",out)
        UI._paused = None

    def test_interchangeable_literal_example_and_import_label(self):
        names = ("SER_CORTA","ZETA","DCA_DESIGUAL","DBCA","ZINC","DCL")
        for name in names:
            parsed = ast.parse((EXAMPLES/name/"FDATOS.py").read_text())
            self.assertEqual(len(parsed.body),3)
            self.assertTrue(all(ast.literal_eval(item.value) for item in parsed.body))
        session = D.Session()
        module = ModuleType("FDATOS")
        module.__dict__.update(runpy.run_path(str(EXAMPLES/"ZINC"/"FDATOS.py")))
        with patch.dict(sys.modules,{"FDATOS":module}):
            _,out = console(["0","3","0","1"],lambda:FIMPORT.load(session))
        self.assertIn("ZINC EF 2026-I P2",out)
        self.assertEqual(len(session.sets[1][4]),18)

    def test_rev02_reported_points_and_limits(self):
        data = TSCORE.Data(example("SER_CORTA","SER"))
        model = TSCORE.fit(data,8,TSCORE.config())
        for a,b in zip(model["idx"]["E"],(-7/6,7/6)):
            self.assertAlmostEqual(a,b)
        centers = (6.761905,9.746032,8.063492,11.04762)
        ic = ((5.524695,7.999114),(8.286252,11.20581),(6.374919,9.752065),(9.12625,12.96899))
        ip = ((4.748992,8.774818),(7.589162,11.9029),(5.745646,10.38134),(8.555072,13.54017))
        for i,center in enumerate(centers):
            for mode,expected in (("ic",ic),("ip",ip)):
                actual = TSCORE.prediction(data,model,8+i,mode,.01)
                for a,b in zip(actual,(center,)+expected[i]):
                    self.assertAlmostEqual(a,b,places=5)

    def test_new_reports_preserve_atomic_blocks_and_navigation(self):
        _,out = console(["F","A","0"],lambda:V.report("Informe",[("uno","dos","tres"),("cuatro","cinco","seis")]))
        self.assertIn("Informe 1/2\nuno\ndos\ntres\nInforme 2/2\ncuatro\ncinco\nseis\nInforme 1/2",out)


if __name__ == "__main__":
    unittest.main()
