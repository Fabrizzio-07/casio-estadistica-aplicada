import ast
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

ROOT = Path(os.environ.get("FINAL_PROJECT_ROOT",Path(__file__).resolve().parents[2]))
SOURCE = ROOT / "02_Desarrollo/Micropython/03_FINAL"
ARCHIVE = Path(__file__).resolve().parents[1]
RELEASE = Path(os.environ.get("FINAL_TEST_RELEASE",ARCHIVE / "FINAL05"))
EXAMPLE = ARCHIVE / "Ejemplos/FDATOS.py"
if not EXAMPLE.is_file():
    EXAMPLE = SOURCE / "Ejemplos_Rev05/FDATOS.py"
sys.path[:0] = [str(RELEASE)] if (RELEASE / "FININI.py").is_file() else [str(SOURCE),str(ROOT/"06_Salidas/PC4/MicroPython")]

import DECAL
import DEUI
import FDATA as D
import FEDIT
import FGRAPH
import FIMPORT
import FINUI as UI
import FVIEW as V
import PC4CAL as C
import RGDIA
import RGFIT as M
import RGINF as I
import RGREP
import RGUI
import TSCORE
import TSUI

Y = (-2,-2,1,2,6)
X = (-2,-1,0,1,2)
X2 = (1,0,-2,0,1)
BLOCKS = ((12,15,14,17),(19,21,18,24),(23,26,21,28))


def console(sequence,callback):
    keys = iter("" if key=="_" else key for key in sequence.split())
    out = io.StringIO()
    with patch("builtins.input",side_effect=keys) as reader, redirect_stdout(out):
        value = callback()
    return value,out.getvalue(),[call.args[0] for call in reader.call_args_list]


def regression(session,columns=(X,)):
    recipes = tuple((i+1,"x",None) for i in range(len(columns)))
    return session.store("REG",(len(columns),True,recipes),list(zip(Y,*columns)))


def dbca(session):
    rows = [(y,i+1,j+1) for i,block in enumerate(BLOCKS) for j,y in enumerate(block)]
    return session.store("EXP",("Trat","Bloque"),rows)


class Plot:
    def __init__(self):
        self.pixels = {}
        self.labels = []
        self.frames = 0

    def clear_screen(self):
        self.pixels.clear()

    def draw_string(self,x,y,text,*args):
        self.labels.append(text)

    def set_pixel(self,x,y,color):
        assert 0<=x<=383 and 0<=y<=191
        self.pixels[x,y] = color

    def show_screen(self):
        self.frames += 1


def render(graph):
    plot = Plot()
    title,layers,ends,cut,join,_,style = graph
    FGRAPH.draw(title,layers,ends,cut,join,plot,style)
    return plot


class Rev05(unittest.TestCase):
    def tearDown(self):
        UI._session = UI._paused = None

    def test_manual_four_cases_in_one_empty_finini(self):
        reg = ("2 1 1 1 1 1 1 1 5 -2 -2 -2 -1 1 0 2 1 6 2 4 0 1 "
               "1 0 0 0 0")
        ser = ("2 2 3 1 00 2 0 2 1 3 2024 1 8 1 _ 2 4 3 6 4 7 5 9 4 0 1 "
               "f 0 0 6 1 f 0 0 0 0")
        dca = ("2 3 1 1 2 2 2 3 2 1 2 3 4 6 0 4 0 1 "
               "_ f f 0 0 0 0")
        blocks = ("2 3 6 2 2 3 4 1 12 15 14 17 19 21 18 24 23 26 21 28 0 4 0 1 "
                  "1 _ f f f 0 0 8 1 2 1")
        with patch.object(FGRAPH,"draw",side_effect=lambda *_:print("SHOW")):
            _,out,prompts = console(" ".join((reg,ser,dca,blocks)),UI.main)
        title = "FINAL REV09 CAND." if RELEASE.name == "FINAL09" else "FB405 SUB REV09"
        series_fragments = (("ID no disponible", "Filas cronologicas?")
                            if RELEASE.name == "FINAL09" else
                            ("-1.166667", "2026-T1\nYhat = 6.761905"))
        for fragment in (title,"b0 = 1.0000","b1 = 2.0000") + series_fragments + (
                         "Trat F 8.1","SST 14.8","MSE red/comp 6.3","F parcial 16.9","SSE 63"):
            self.assertIn(fragment,out)
        if RELEASE.name == "FINAL09":
            self.assertEqual(len(UI._session.sets), 3)
        else:
            self.assertFalse(UI._session.sets)
        self.assertEqual(len([p for p in prompts if p.startswith("Alfa [")]),2)
        self.assertTrue(out.rstrip().endswith("SHOW"))

    def test_intercept_direct_refit_preserves_recipes_and_original(self):
        session = D.Session()
        data = regression(session)
        menu = RGUI.Menu(session,lambda *_:data)
        keys = ("1 1 1 1 F 0 5 2 1 F 0 0 "
                "2 1 .01 F 0 0 0")
        with patch.object(C,"fit",wraps=C.fit) as qr:
            _,out,prompts = console(keys,menu.run)
        for phrase in ("b0 = 1.0000","b1 = 2.0000","Yhat = 1 + 2X1","Yhat = 2X1","SSE 9","Alfa 0.01"):
            self.assertIn(phrase,out)
        self.assertEqual(qr.call_count,2)
        self.assertIs(data,session.sets[1])
        self.assertEqual(menu.config,(False,((1,"x",None),),False))
        self.assertIsNone(session.result(("reg04", M.defaults(data)),data))
        self.assertEqual(prompts.count("Alfa [0.05]: "),1)

    def test_initial_without_intercept_and_cancel_keeps_choice_unconfirmed(self):
        session = D.Session()
        data = regression(session)
        menu = RGUI.Menu(session,lambda *_:data)
        _,out,prompts = console("1 1 1 0 1 2 f 0 0 0",menu.run)
        self.assertEqual(out.count("1 Con intercepto"),2)
        self.assertIn("Yhat = 2X1",out)
        self.assertFalse(any(p.startswith("Alfa") for p in prompts))
        self.assertEqual(session.reg_specs[data[0]][0],False)

    def test_alpha_precision_confirm_change_and_report_reuse(self):
        checked = set()
        level,_,prompts = console("1 0 -1 1e-30 .01",lambda:V.checked_alpha(.05,checked,3))
        self.assertEqual(level,.01)
        self.assertEqual(len(prompts),5)
        self.assertEqual(V.checked_alpha(.01,checked,3),.01)
        level,_,prompts = console("_ .05",lambda:V.checked_alpha(1e-15,checked,3,label="Alfa familia",multiplicity=500))
        self.assertEqual(level,.05)
        self.assertEqual(len(prompts),2)
        session = D.Session()
        data = regression(session)
        menu = RGUI.Menu(session,lambda *_:data)
        keys = "6 1 1 1 3 1 2 _ 0 2 0 4 .01 1 0 0 0"
        with patch.object(C,"fit",wraps=C.fit) as qr:
            _,out,prompts = console(keys,menu.run)
        self.assertIn("IC media 95%",out)
        self.assertIn("IC media 99%",out)
        self.assertEqual(qr.call_count,1)
        self.assertEqual(prompts.count("Alfa [0.05]: "),2)

    def test_bonferroni_family_alpha_independent(self):
        session = D.Session()
        data = session.store("EXP",("Trat",),[(1,1),(2,1),(3,1),(4,2),(6,2)])
        menu = DEUI.Menu(session,lambda *_:data)
        menu.active = menu.model(data,0,("Trat",))
        _,out,prompts = console("5 4 1 .01 1 1 3 2 .10 0 2 0 0 0",menu.run)
        self.assertEqual(menu.level,.01)
        self.assertEqual(menu.family_level,.10)
        self.assertEqual(prompts.count("Alfa familia [0.05]: "),1)
        self.assertIn("Alfa familia 0.1",out)

    def test_series_inferential_alpha_and_descriptive_only_default(self):
        session = D.Session()
        n = runpy.run_path(str(EXAMPLE))
        data = session.store("SER",*n["SER"])
        menu = TSUI.Menu(session,lambda *_:data)
        keys = "3 1 0 0 6 1 0 7 1 1 1 2 .01 f 0 5 f 0 0 0"
        _,out,prompts = console(keys,menu.run)
        self.assertIn("6.761905",out)
        self.assertIn("2026-T1  99%",out)
        self.assertEqual(prompts.count("Alfa [0.05]: "),1)

    def test_selection_candidate_context_and_apply_are_separate(self):
        session = D.Session()
        data = regression(session,(X,X2))
        menu = RGUI.Menu(session,lambda *_:data)
        _,out,_ = console("7 1 1 1 0 6 1 1 f f 0 0 0",menu.run)
        self.assertIn("Yhat = 1 + 2X1",out)
        self.assertIn("Cp",out)
        self.assertEqual(menu.config,M.defaults(data))
        _,out,_ = console("7 6 2 1 0 2 1 _ 0 0 0",menu.run)
        self.assertIn("Modelo activo actualizado",out)
        self.assertIn("F 30",out)
        self.assertEqual(len(menu.config[1]),1)

    def test_stepwise_chosen_coefficients_and_null_no_intercept(self):
        session = D.Session()
        data = regression(session,(X,X2))
        menu = RGUI.Menu(session,lambda *_:data)
        _,out,_ = console("7 1 2 2 _ _ f f f f f 0 0 0",menu.run)
        self.assertIn("Final Z1",out)
        self.assertIn("b1 = 2.0000",out)
        self.assertIn("Yhat = 2X1",out)
        model = {"p":0,"SSE":49.,"MSE":9.8,"R2":0.,"R2aj":None,"Cp":2.}
        self.assertIn("Yhat = 0",list(RGREP.candidate(model,(False,(),False),model)))

    def test_qq_reference_behind_all_quantile_markers(self):
        session = D.Session()
        data = regression(session)
        model = M.fit(session,data,M.defaults(data)).copy()
        model["resid"] = [0.,0.,0.,0.,0.]
        graph = RGDIA.graphic(model,data,"1")
        plot = render(graph)
        points = graph[1][1][1]
        lo,hi = points[0][0],points[-1][0]
        for x,y in points:
            center = FGRAPH.scale(x,lo,hi,47,365),FGRAPH.scale(y,0.,0.,151,30)
            self.assertEqual(plot.pixels[center],FGRAPH.COLORS[1])
            self.assertEqual(plot.pixels[center[0]+2,center[1]],FGRAPH.COLORS[1])
        self.assertIn("Cuantil Normal",plot.labels)
        self.assertIn("Residuo",plot.labels)
        self.assertEqual(plot.frames,1)
        self.assertEqual(len([line for line in RGDIA.graph_rows(graph) if type(line)==tuple and line[0].startswith("x ")]),7)

    def test_regression_plots_order_guard_zero_axes_and_scatter(self):
        session = D.Session()
        data = regression(session)
        cfg = M.defaults(data)
        model = M.fit(session,data,cfg)
        with self.assertRaisesRegex(ValueError,"Orden real"):
            console("3 0",lambda:RGDIA.choose_graph(data))
        for number in ("2","3","4","5","6"):
            graph = RGDIA.graphic(model,data,number,1,False,cfg)
            plot = render(graph)
            labels = graph[6]
            if number<="4":
                self.assertFalse(graph[4])
                self.assertIn("0",plot.labels)
                self.assertIn(FGRAPH.GRID,plot.pixels.values())
                self.assertLessEqual(sum(c==FGRAPH.COLORS[0] for c in plot.pixels.values()),125)
            self.assertIn(labels[0],plot.labels)
        path,_,_ = console("3 1 1",lambda:RGDIA.choose_graph(data))
        self.assertEqual(path,("3",None,True))
        graph = RGDIA.graphic(model,data,*path,config=cfg)
        self.assertTrue(graph[4])
        self.assertEqual([x for x,_ in graph[1][0][1]],list(range(1,6)))

    def test_direct_imported_dbca_no_preliminary_fit(self):
        session = D.Session()
        mod = ModuleType("FDATOS")
        mod.__dict__.update(runpy.run_path(str(EXAMPLE)))
        with patch.dict(sys.modules,{"FDATOS":mod}):
            console("0 3 0 1",lambda:FIMPORT.load(session))
        self.assertFalse(session.results)
        UI._session = session
        keys = "2 3 6 2 1 0 1 1 .05 f f f 0 0 0 0 0 1"
        _,out,_ = console(keys,UI.main)
        self.assertIn("MSE red/comp 6.3",out)
        self.assertIn("F parcial 16.9",out)
        self.assertNotIn("Activa diseno",out)

    def test_compare_direct_factorial_and_manual_factorial_dcl(self):
        session = D.Session()
        menu = DEUI.Menu(session,None)
        keys = "3 1 2 2 2 2 1 2 4 6 2 4 8 9 0 4 0 1 _ 0 0 6 1 2 1 _ f 0 0 0"
        _,out,_ = console(keys,menu.run)
        self.assertIn("DCA vs Factorial",out)
        self.assertIn("MSE red/comp",out)
        self.assertIn("F parcial",out)
        menu = DEUI.Menu(session,lambda *_:session.sets[1])
        _,out,_ = console("6 1 1 2 1 _ f 0 0 0",menu.run)
        self.assertIn("DCA vs Factorial",out)
        menu = DEUI.Menu(session,None)
        keys = "4 1 2 3 1 2 3 2 3 1 3 1 2 5 8 7 9 8 5 7 4 9 0 4 0 1 _ f f 0 0 0"
        _,out,_ = console(keys,menu.run)
        self.assertIn("Trat F",out)
        self.assertEqual([d[3] for d in session.sets.values()],[("A","B","Rep"),("Trat","Fila","Col")])

    def test_independent_arithmetic_for_protocol_tables(self):
        values = (1,2,3,4,6)
        f0 = Q(sum(values)**2,len(values))
        sst = sum(y*y for y in values)-f0
        tr = Q(6**2,3)+Q(10**2,2)-f0
        self.assertEqual((sst,tr,sst-tr,tr/((sst-tr)/3)),(Q(74,5),Q(54,5),4,Q(81,10)))
        f0 = Q(sum(sum(row) for row in BLOCKS)**2,12)
        sst = sum(y*y for row in BLOCKS for y in row)-f0
        tr = sum(Q(sum(row)**2,4) for row in BLOCKS)-f0
        bl = sum(Q(sum(col)**2,3) for col in zip(*BLOCKS))-f0
        sser,ssec = sst-tr,sst-tr-bl
        self.assertEqual((sser,ssec,(sser/9)/(ssec/6),((sser-ssec)/3)/(ssec/6)),(63,Q(20,3),Q(63,10),Q(169,10)))
        data = dbca(D.Session())
        self.assertAlmostEqual(DECAL.table(data,1,("Trat","Bloque"))["SSE"],float(ssec))
        file = runpy.run_path(str(EXAMPLE))
        data = D.Session().store("SER",*file["SER"])
        series = TSCORE.Data(data)
        model = TSCORE.fit(series,8,TSCORE.config())
        y = [int(row[1]) for row in data[4]]
        raw = [sum(Q(2*y[i]-y[i-1]-y[i+1],4) for i in range(1,7) if i%2==phase)/3
               for phase in range(2)]
        effects = [v-sum(raw)/2 for v in raw]
        for actual,reference in zip(model["idx"]["E"],effects):
            self.assertAlmostEqual(actual,float(reference))
        t = [Q(i)-Q(7,2) for i in range(8)]
        des = [v-effects[i%2] for i,v in enumerate(y)]
        ssx = sum(v*v for v in t)
        mean, slope = sum(des)/8,sum(x*v for x,v in zip(t,des))/ssx
        forecast = mean+slope*Q(9,2)+effects[0]
        self.assertEqual(forecast,Q(142,21))
        self.assertAlmostEqual(TSCORE.prediction(series,model,8)[0],float(forecast))
        mse = sum((value-mean-slope*x)**2 for x,value in zip(t,des))/6
        h = Q(1,8)+Q(9,2)**2/ssx
        for kind in ("ic","ip"):
            result = TSCORE.prediction(series,model,8,kind,.01)
            upper = float(forecast)+3.707428021*math.sqrt(mse*(h+int(kind=="ip")))
            self.assertAlmostEqual(result[2],upper,places=6)
        for key,est in (("ic",.8),("ip",32/15)):
            session = D.Session()
            d = regression(session)
            model = M.fit(session,d,M.defaults(d))
            for alpha,crit in ((.05,3.182446305),(.01,5.84090931)):
                result = I.limits(model,[1.,2.],alpha,key=="ip")
                tolerance = 4e-6 if alpha==.01 else 5e-7
                self.assertAlmostEqual(result["inf"],5-crit*math.sqrt(est),delta=tolerance)
                self.assertAlmostEqual(result["sup"],5+crit*math.sqrt(est),delta=tolerance)

    def test_bundle_literal_and_manual_series_backtrack(self):
        tree = ast.parse(EXAMPLE.read_text())
        self.assertEqual([node.targets[0].id for node in tree.body],["VERSION","EJEMPLO","REG","SER","EXP"])
        self.assertTrue(all(ast.literal_eval(node.value) for node in tree.body))
        session = D.Session()
        keys = "0 2 1 1 0 3 1 0 2 b 3 4 C 0 5 4 0 1"
        data,out,_ = console(keys,lambda:FEDIT.create(session,"SER"))
        self.assertEqual(data[4],((0,3.),(1,4.),(2,5.)))
        self.assertIn("Paso 0",out)


if __name__=="__main__":
    unittest.main()
