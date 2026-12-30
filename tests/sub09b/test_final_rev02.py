import ast
import contextlib
import io
import math
import os
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch

ROOT = Path(os.environ.get("FINAL_PROJECT_ROOT", Path(__file__).resolve().parents[2]))
SOURCE = ROOT / "02_Desarrollo/Micropython/03_FINAL"
BASE = ROOT / "06_Salidas/PC4/MicroPython"
FIXTURE = Path(__file__).resolve().parent/"Datos/REV02/FDATOS.py"
if not FIXTURE.is_file():
    FIXTURE = SOURCE/"Ejemplos_Rev02/FDATOS.py"
RELEASE = os.environ.get("FINAL_TEST_RELEASE")
sys.path[:0] = [RELEASE] if RELEASE else [str(SOURCE), str(BASE)]

import FDATA as D
import FGRAPH
import FINUI
import FVIEW
import TCAL
import TSCORE as S
import TSREP
import TSSTAT
import TSUI
import TSVALID

SMALL = (2, 4, 3, 6, 4, 7, 5, 9)


def make(y, p=2, phase=1, origin=(2024, 1), xs=None, unit="trimestre"):
    k = len(xs[0]) if xs else 0
    rows = [(i, y[i]) + (tuple(xs[i]) if xs else ()) for i in range(len(y))]
    return S.Data(D.Session().store("SER", (k, p, phase, origin, unit), rows))


def independent_fit(x, y):
    # Pivoted elimination on normal equations, separate from production QR.
    k = len(x[0])
    aug = [[sum(row[j] * row[i] for row in x) for j in range(k)]
           + [sum(row[i] * v for row, v in zip(x, y))] for i in range(k)]
    for i in range(k):
        r = max(range(i, k), key=lambda r: abs(aug[r][i]))
        aug[i], aug[r] = aug[r], aug[i]
        pivot = aug[i][i]
        aug[i] = [x / pivot for x in aug[i]]
        for r in range(k):
            if r != i:
                factor = aug[r][i]
                aug[r] = [v - factor * w for v, w in zip(aug[r], aug[i])]
    return [r[-1] for r in aug]


def independent_zeta_classic(y):
    mm4 = [sum(y[i:i+4])/4 for i in range(13)]
    even = [(mm4[i]+mm4[i+1])/2 for i in range(12)]
    levels = [sum(y[i]-even[i-2] for i in range(2,14) if i % 4 == j)/3 for j in range(4)]
    e = [v-sum(levels)/4 for v in levels]
    b = independent_fit([[1,i] for i in range(16)], [y[i]-e[i%4] for i in range(16)])
    return [b[0] + b[1]*i + e[i%4] for i in range(16,20)]


class Plot:
    def __init__(self):
        self.points = set()
        self.calls = []
        self.labels = []

    def clear_screen(self):
        self.calls.append("clear")

    def set_pixel(self, x, y, color):
        assert 0 <= x <= 383 and 0 <= y <= 191, (x, y)
        self.points.add((x,y,color))

    def draw_string(self, x, y, text, color, size):
        assert 0 <= x <= 383 and 0 <= y <= 191
        self.labels.append(text)

    def show_screen(self):
        self.calls.append("show")


class Rev02(unittest.TestCase):
    def test_af_case_and_aliases(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), patch("builtins.input", side_effect=["f","F","a","A","9","7","0"]):
            FVIEW.view([str(i) for i in range(16)])
        self.assertEqual([l for l in output.getvalue().splitlines() if l.startswith("Pagina")],
                         ["Pagina 1/4","Pagina 2/4","Pagina 3/4","Pagina 2/4",
                          "Pagina 1/4","Pagina 2/4","Pagina 1/4"])
        self.assertNotIn("Ant", output.getvalue())

    def test_delete_invalidates_only_own_id_and_monotone(self):
        session = D.Session()
        first = session.store("REG",(0,True,()),((1,),(2,)))
        other = session.duplicate(first[0])
        session.remember("r", first, 11)
        session.remember("r", other, 12)
        session.time_meta[first[0]] = (0,2,1,0,"paso")
        session.delete(first[0])
        self.assertIsNone(session.result("r", first))
        self.assertNotIn(first[0], session.time_meta)
        self.assertEqual(session.result("r", other),12)
        self.assertEqual(session.duplicate(other[0])[0],3)

    def test_delete_ui_requires_confirmation(self):
        session = D.Session()
        session.store("REG",(0,True,()),((1,),(2,)))
        with contextlib.redirect_stdout(io.StringIO()), patch("builtins.input", side_effect=["5","0","1","0","0"]):
            FINUI.manage(session)
        self.assertIn(1, session.sets)
        with contextlib.redirect_stdout(io.StringIO()), patch("builtins.input", side_effect=["5","0","1","1","0"]):
            FINUI.manage(session)
        self.assertFalse(session.sets)

    def test_even_and_odd_centered_moving_average(self):
        self.assertEqual(S.moving([2,4,6,8],2),([3,5,7],[None,4,6,None]))
        self.assertEqual(S.moving([2,4,6,8,10],3),([4,6,8],[None,4,6,8,None]))

    def test_indices_modes_normalization_and_nd(self):
        data = make((10,20,10,20,10,20,10,20))
        ad = S.indices(data,8,False)
        mu = S.indices(data,8,True,True)
        self.assertEqual(ad["E"],[-5,5])
        self.assertAlmostEqual(mu["E"][0],2/3)
        self.assertAlmostEqual(mu["E"][1],4/3)
        self.assertAlmostEqual(sum(mu["E"]),2)
        self.assertEqual(ad["des"],[15]*8)
        self.assertIsNone(mu["mm"][0])
        shifted = make((10,20,10,20,10,20,10,20),phase=2)
        self.assertEqual(S.indices(shifted,8,False)["E"],[5,-5])

    def test_cv_zero_denominator_and_component_reconstruction(self):
        data = make((0,-1,0,1,0,-1,0,1))
        _, _, cvr, _, positive = TSSTAT.scheme(data)
        self.assertIsNone(cvr)
        self.assertFalse(positive)
        with self.assertRaisesRegex(ValueError,"Y > 0"):
            S.indices(data,8,True)
        for mult in (False,True):
            data = make(SMALL)
            fit = S.fit(data,8,S.config(mult))
            self.assertIsNone(S.components(data,fit,0)[2])
            self.assertAlmostEqual(S.components(data,fit,3)[5],SMALL[3])

    def test_anova_kw_and_dummy(self):
        data = make((1,5,2,6,3,7),p=2)
        sizes, f, _ = TSSTAT.season(data,"anova",.05)
        self.assertEqual(sizes,[3,3])
        self.assertAlmostEqual(f["F"],24)
        sizes, kw, _ = TSSTAT.season(data,"kw",.05)
        self.assertAlmostEqual(kw["H"],27/7)
        self.assertAlmostEqual(kw["p"],2/20)
        values = [2*i + (0,3,-2,4)[i%4] + (1,-1,0)[i%3] for i in range(16)]
        sample = make(values,p=4)
        _, result, _ = TSSTAT.season(sample,"dummy",.05)
        reduced = [[1,i] for i in range(16)]
        full = [[1,i]+[int(i%4==j) for j in (1,2,3)] for i in range(16)]
        def sse(x):
            b = independent_fit(x, values)
            return sum((y-sum(v*c for v,c in zip(row,b)))**2 for row,y in zip(x,values))
        self.assertAlmostEqual(result["F"], (sse(reduced)-sse(full))/3/(sse(full)/11))
        self.assertEqual((result["gl1"],result["gl2"]),(3,11))

    def test_calendar_period_boundaries_and_full_year(self):
        meta = (0,4,1,(2024,1),"trimestre")
        self.assertEqual(TCAL.label(meta,8),"2026-T1")
        self.assertEqual(TCAL.step_at(meta,2025,10),7)
        self.assertEqual(TCAL.label((0,4,1,(2024,7),"trimestre"),2),"2025-T1")
        self.assertEqual(TCAL.label((0,2,1,(2024,7),"semestre"),1),"2025-S1")
        self.assertEqual(TCAL.label((0,12,1,(2024,12),"mes"),1),"2025-01")
        with self.assertRaisesRegex(ValueError,"malla"):
            TCAL.step_at(meta,2025,8)

    def test_affine_and_even_odd_coordinates(self):
        self.assertEqual(TCAL.axis(0,4,1),(1.5,1))
        self.assertEqual(TCAL.axis(0,4,2),(1.5,2))
        self.assertEqual(TCAL.axis(0,5,2),(2,1))
        meta = (0,4,1,(2024,1),"trimestre")
        a,b = TCAL.recode(meta,0,1,2024,7,"semestre")
        self.assertEqual((a,b),(2,2))
        beta = TCAL.affine((5,2,1),a,b)
        self.assertEqual(beta,(13,12,4))
        self.assertEqual(sum(v*3**j for j,v in enumerate(beta)), 5+2*8+8*8)

    def test_line_quadratic_and_non_linear_scale(self):
        data = make([10+i+.5*i*i+(i%2)*.2 for i in range(10)])
        line = S.fit(data,10,S.config(raw=True))
        quad = S.fit(data,10,S.config(degree=2,raw=True))
        x = [[1,i-4.5,(i-4.5)**2] for i in range(10)]
        expected = independent_fit(x,[data.y(i) for i in range(10)])
        self.assertLess(quad["model"]["SSE"],line["model"]["SSE"])
        for expected_beta, actual in zip(expected,quad["model"]["beta"]):
            self.assertAlmostEqual(expected_beta,actual)
        self.assertEqual(S.compare_curvature(data,quad,.05)["gl1"],1)
        exp_data = make([math.exp(1+.1*i) for i in range(10)])
        expo = S.fit(exp_data,10,S.config(kind="exponencial",raw=True))
        self.assertTrue(expo["log"])
        self.assertAlmostEqual(S.prediction(exp_data,expo,10)[0],math.exp(2))

    def test_ic_ip_and_reseason_both_limits(self):
        data = make((6,7,10,11,16))
        fit = S.fit(data,5,S.config(raw=True,coding=3))
        y = [data.y(i) for i in range(5)]
        b0,b1 = independent_fit([[1,i] for i in range(5)],y)
        mse = sum((y[i]-b0-b1*i)**2 for i in range(5))/3
        want = b0+b1*5
        t = 3.182446305284
        h = 1/5 + (5-2)**2/10
        center,low,high,iv = S.prediction(data,fit,5,"ic")
        self.assertAlmostEqual(center,want)
        self.assertAlmostEqual(low,want-t*math.sqrt(mse*h), places=6)
        self.assertAlmostEqual(high,want+t*math.sqrt(mse*h), places=6)
        self.assertAlmostEqual(iv["h"],h)
        _,lo,hi,_ = S.prediction(data,fit,5,"ip")
        self.assertAlmostEqual(hi,want+t*math.sqrt(mse*(1+h)), places=6)
        self.assertLess(lo,low)
        data = make(SMALL)
        for mult in (False,True):
            fit = S.fit(data,8,S.config(mult))
            effect = fit["idx"]["E"][0]
            center,l,u,raw = S.prediction(data,fit,8,"ip",.01)
            for actual,key in ((center,"centro"),(l,"inf"),(u,"sup")):
                self.assertAlmostEqual(actual,raw[key]*effect if mult else raw[key]+effect)

    def test_revision01_point_and_constant(self):
        data = make(SMALL)
        fit = S.fit(data,8,S.config())
        self.assertAlmostEqual(S.prediction(data,fit,8)[0],6.76190476190476)
        constant = make((2,)*8)
        fit = S.fit(constant,8,S.config(True))
        center, lo, hi, _ = S.prediction(constant,fit,8,"ip")
        self.assertAlmostEqual(center,2.)
        self.assertEqual((lo,hi),(None,None))
        self.assertIsNone(TSSTAT.scheme(constant)[1])
        with self.assertRaises(ValueError):
            TSSTAT.season(constant,"kw",.05)

    def test_zeta_validation_reference_no_leak_and_same_scale(self):
        rows = runpy.run_path(str(FIXTURE))["SER"][1]
        y = [r[1] for r in rows]
        xs = [r[2:] for r in rows]
        data = make(y,p=4,origin=(2021,1),xs=xs)
        trials = TSVALID.validate(data,16,4,S.config(),.01,True)
        want = independent_zeta_classic(y)
        for actual,expected in zip(trials["Clasica"][1],want):
            self.assertAlmostEqual(actual[2],expected,places=8)
        self.assertAlmostEqual(trials["Clasica"][0]["MAE"],sum(abs(a-b) for a,b in zip(y[16:],want))/4)
        independent_rlm = independent_fit([[1,*x] for x in xs[:16]], y[:16])
        for j, value in enumerate(trials["RLM"][1]):
            self.assertAlmostEqual(value[2],sum(c*x for c,x in zip(independent_rlm,[1,*xs[16+j]])))
        self.assertEqual([data.date(r[0]) for r in trials["Dummy"][1]],["2025-T1","2025-T2","2025-T3","2025-T4"])
        for candidate in trials.values():
            self.assertIsNot(type(candidate),str)
            self.assertEqual([row[1] for row in candidate[1]],y[16:])
        changed = make(y[:16]+[value+100 for value in y[16:]],p=4,origin=(2021,1),xs=xs)
        again = TSVALID.validate(changed,16,4,S.config(),.01,True)
        for name in trials:
            self.assertEqual([r[2:] for r in trials[name][1]],[r[2:] for r in again[name][1]])
            self.assertNotEqual(trials[name][0]["MAE"],again[name][0]["MAE"])

    def test_annual_mean_and_total_preserve_units(self):
        data = make((2,4,6,8,10,12,14,16,18),p=4)
        self.assertEqual(TSSTAT.annual(data,False),[(2024,5),(2025,13)])
        self.assertEqual(TSSTAT.annual(data,True),[(2024,20),(2025,52)])

    def test_ui_future_full_year_and_one_quantile(self):
        session = D.Session()
        menu = TSUI.Menu(session, None)
        sample = make(SMALL)
        menu.data = S.Data(session.store("SER",sample.meta,sample.rows))
        menu.steps = (8,)
        with contextlib.redirect_stdout(io.StringIO()), patch("builtins.input", side_effect=["3","2026","3"]):
            menu.forecast_options()
        self.assertEqual(menu.steps,(8,9,10,11))
        self.assertEqual(menu.mode,"ip")
        menu.level = .025
        import PROB
        with patch.object(PROB,"t_inv",wraps=PROB.t_inv) as t_inv:
            lines = menu.forecast_report(True)
        self.assertEqual(t_inv.call_count,1)
        self.assertIn("2026-T4  97.5%",lines)
        self.assertTrue(any(line.startswith("IP[") or line.startswith("IP [") for line in lines))

    def test_dummy_with_covariates_and_future_scenario(self):
        rows = runpy.run_path(str(FIXTURE))["SER"][1]
        data = make([r[1] for r in rows],p=4,origin=(2021,1),xs=[r[2:] for r in rows])
        xs = [[1,r[2],r[3],int(r[0]%4==2),int(r[0]%4==3)] for r in rows[:16]]
        ref = independent_fit(xs,[r[1] for r in rows[:16]])
        fitted = TSVALID.dummy_fit(data,16,(3,4),True)
        for actual, expected in zip(fitted[0]["beta"],ref):
            self.assertAlmostEqual(actual,expected,places=8)
        w = TSVALID.dummy_vector(data,fitted,22,(30,45))
        self.assertEqual(w,[1.,30,45,1,0])
        self.assertAlmostEqual(TSVALID.point(fitted[0],w,"point",.05)[0],sum(a*b for a,b in zip(w,ref)))

    def test_graph_pixels_bounds_and_gap_and_disperse(self):
        plot = Plot()
        FGRAPH.draw("Series", [("A", [(0,-5),(1,0),(2,None),(3,4),(4,6)])],
                    ("2024-T1","2025-T1"),2.5,plot=plot)
        colors = [x for x,_,color in plot.points if color == FGRAPH.COLORS[0]]
        self.assertGreater(len(colors),100)
        self.assertFalse(any(160<x<240 for x in colors))
        self.assertEqual(plot.calls,["clear","show"])
        for points, connect in (([(0,7)],True), ([(0,7),(1,7)],True), ([(0,1),(1,5)],False)):
            plot = Plot()
            FGRAPH.draw("Test",[("A",points)],("inicio","fin"),connect=connect,plot=plot)
            if not connect:
                self.assertEqual(sum(c==FGRAPH.COLORS[0] for _,_,c in plot.points),4)

    def test_modalities_and_alpha_keep_numeric_fit(self):
        session = D.Session()
        data = make(SMALL)
        active = session.store("SER", data.meta,data.rows)
        menu = TSUI.Menu(session, None)
        menu.data = S.Data(active)
        menu.steps, menu.topic = (8,),6
        with patch.object(S,"fit",wraps=S.fit) as compute:
            self.assertEqual(menu.report(False)[:2],["2026-T1","Yhat = 6.761905"])
            menu.mode, menu.level = "ip",.01
            self.assertIn("2026-T1  99%",menu.report(True))
            self.assertEqual(compute.call_count,1)
        self.assertIn("inv",menu.fit()["model"])
        self.assertIn("resid",menu.fit()["model"])

    def test_graph_yields_without_console_and_resumes(self):
        FINUI._session = FINUI._paused = None
        def draw(*args):
            print("SHOW")
        out = io.StringIO()
        with patch("builtins.input",side_effect=["2","2","9","1","0","1"]), contextlib.redirect_stdout(out), patch.object(FGRAPH,"draw",side_effect=draw):
            session = D.Session()
            sample = make(SMALL)
            session.store("SER",sample.meta,sample.rows)
            FINUI._session = session
            FINUI.main()
        self.assertTrue(out.getvalue().strip().endswith("SHOW"))
        self.assertIsNotNone(FINUI._paused)
        with patch("builtins.input",side_effect=["2","0","0","0","0","0","1"]), contextlib.redirect_stdout(out):
            FINUI.main()
        self.assertIn("Serie original",out.getvalue())
        self.assertIsNone(FINUI._session)
        self.assertIsNone(FINUI._paused)

    def test_editor_limits_and_literal_example(self):
        for path in SOURCE.glob("*.py"):
            lines = path.read_bytes().decode("ascii").splitlines()
            self.assertLessEqual(len(lines),300,path)
            self.assertTrue(all(len(line)<=255 for line in lines),path)
        parsed = ast.parse(FIXTURE.read_text())
        self.assertEqual(len(parsed.body),4)
        for item in parsed.body:
            ast.literal_eval(item.value)


if __name__ == "__main__":
    unittest.main()
