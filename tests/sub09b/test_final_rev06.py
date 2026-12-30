from contextlib import redirect_stdout
from fractions import Fraction as Q
import io
import math
import os
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(os.environ.get("FINAL_PROJECT_ROOT",Path(__file__).resolve().parents[2]))
SOURCE = ROOT / "02_Desarrollo/Micropython/03_FINAL"
ARCHIVE = Path(__file__).resolve().parents[1]
RELEASE = Path(os.environ.get("FINAL_TEST_RELEASE",ARCHIVE / "FINAL06"))
sys.path[:0] = [str(RELEASE)] if (RELEASE / "FININI.py").is_file() else [str(SOURCE),str(ROOT/"06_Salidas/PC4/MicroPython")]

import FDATA as D
import FEDIT
import FINUI as UI
import FVIEW as V
import PROB
import TSCORE as S
import TSREP
import TSUI

SMALL = (2,4,3,6,4,7,5,9)
T99 = 3.7074280213249
T95 = 2.44691185114497
PAGES = re.compile(r"^(2026-T[1-4])(?:  ([0-9.]+)%)?\nYhat = ([^\n]+)\n((?:(?:IC|IP) ?\[[^\n]+\]\n)*)",re.M)


def console(keys, callback):
    keys = iter("" if item=="_" else item for item in keys.split())
    output = io.StringIO()
    with patch("builtins.input",side_effect=keys) as reader, redirect_stdout(output):
        callback()
    if next(keys,None) is not None:
        raise AssertionError("Entradas de consola sin consumir")
    return output.getvalue(),[call.args[0] for call in reader.call_args_list]


def saved(session,y=SMALL):
    return session.store("SER",(0,2,1,(2024,1),"trimestre"),list(enumerate(y)))


def visible(out):
    for date, confidence, center, lines in PAGES.findall(out):
        ranges = {tag:(float(lo),float(hi)) for tag,lo,hi in re.findall(r"(IC|IP) ?\[([^,]+),([^\]]+)\]",lines)}
        yield date,confidence,float(center),ranges


def oracle(y, step, tcrit, mult=False):
    moving = [Q(y[i-1]+2*y[i]+y[i+1],4) for i in range(1,7)]
    residual = [Q(y[i])/m if mult else y[i]-m for i,m in enumerate(moving,1)]
    phase_stats = [sum(residual[(phase+1)%2::2])/3 for phase in range(2)]
    avg = sum(phase_stats)/2
    effects = [entry/avg if mult else entry-avg for entry in phase_stats]
    adjusted = [Q(v)/effects[i%2] if mult else v-effects[i%2] for i,v in enumerate(y)]
    t = [Q(i)-Q(7,2) for i in range(8)]
    ssx = sum(v*v for v in t)
    mean = sum(adjusted)/8
    slope = sum(x*v for x,v in zip(t,adjusted))/ssx
    x0 = step-Q(7,2)
    center = mean+slope*x0
    mse = sum((v-mean-slope*x)**2 for x,v in zip(t,adjusted))/6
    h = Q(1,8)+x0*x0/ssx
    effect = effects[step%2]
    def recombine(v):
        return float(effect*v if mult else effect+v)
    results = {}
    for key,extra in (("IC",0),("IP",1)):
        span = tcrit*math.sqrt(mse*(h+extra))
        results[key] = recombine(center-span),recombine(center+span)
    return effects,recombine(center),results


class FinalForecast(unittest.TestCase):
    def tearDown(self):
        UI._session = UI._paused = None

    def check_limits(self, screen, step, y=SMALL, tcrit=T99, mult=False):
        _, expected, ranges = oracle(y,step,tcrit,mult)
        _, _, center, intervals = screen
        self.assertAlmostEqual(center,expected,delta=6e-6)
        for kind,pair in intervals.items():
            for actual,target in zip(pair,ranges[kind]):
                self.assertAlmostEqual(actual,target,delta=6e-5)
            self.assertAlmostEqual((pair[0]+pair[1])/2,center,delta=6e-5)
        if len(intervals)==2:
            self.assertLess(intervals["IP"][0],intervals["IC"][0])
            self.assertGreater(intervals["IP"][1],intervals["IC"][1])

    def test_capture_from_empty_finini_then_full_year_and_development(self):
        capture = "2 2 5 1 1 2 0 2 1 3 2024 1 8 1 _ 2 4 3 6 4 7 5 9 4 0 1 _ 0 0"
        modes = "3 1 0 0 6 1 0 2 .01 0 3 0 4 0 9 .05 4 0 9 .01 7 3 2026 4 f f f 0"
        detail = "5 " + "f "*12 + "0 0 0 0 0 1"
        with patch.object(S,"fit",wraps=S.fit) as fit, patch.object(FEDIT,"create",wraps=FEDIT.create) as create:
            out,prompts = console(" ".join((capture,modes,detail)),UI.main)
        self.assertEqual(fit.call_count,1)
        self.assertEqual(create.call_count,1)
        self.assertEqual(prompts.count("Alfa [0.05]: "),3)
        self.assertEqual(prompts.count("Alfa [0.01]: "),1)
        self.assertIn("1 -1.166667",out)
        self.assertIn("2 1.166667",out)
        self.assertIn("Suma IE 0",out)
        screens = list(visible(out))
        self.assertEqual([set(row[3]) for row in screens[:5]],[set(),{"IC"},{"IP"},{"IC","IP"},{"IC","IP"}])
        self.assertEqual([row[1] for row in screens[:5]],["","99","99","99","95"])
        for screen in screens[:5]:
            self.check_limits(screen,8,tcrit=T95 if screen[1]=="95" else T99)
        annual = screens[5:9]
        self.assertEqual([row[0] for row in annual],[f"2026-T{i}" for i in range(1,5)])
        for step,screen in enumerate(annual,8):
            self.assertEqual((screen[1],set(screen[3])),("99",{"IC","IP"}))
            self.check_limits(screen,step)
        self.assertEqual(screens[9],annual[0])
        for field in ("Paso 8 fase 1","x0[1] 4.5","MSE ","gl 6","tcrit ","h0 ","EE ","Centro +/- tcrit*EE",
                      "IE -1.166667","Recompone Y: T+IE","Aplica a ambos"):
            self.assertIn(field,out)

    def test_multiplicative_bounds_reseasoned_and_visible(self):
        session = D.Session()
        y = (10,22,13,26,15,32,19,38)
        data = saved(session,y)
        menu = TSUI.Menu(session,lambda *_:data)
        menu.cfg = S.config(mult=True)
        keys = "6 4 .01 f 0 5 " + "f "*10 + "0 0 0"
        out,_ = console(keys,menu.run)
        screens = list(visible(out))
        self.assertEqual((screens[0][1],set(screens[0][3])),("99",{"IC","IP"}))
        self.check_limits(screens[0],8,y,mult=True)
        self.assertIn("Recompone Y: T*IE",out)
        with patch.object(PROB,"t_inv",wraps=PROB.t_inv) as quantile:
            menu.steps = (8,9,10,11)
            self.assertEqual(sum(line.startswith("IC[") or line.startswith("IC [")
                                 for line in menu.forecast_report(False)),4)
        self.assertEqual(quantile.call_count,1)

    def test_exact_short_physical_protocol(self):
        keys = ("2 2 6 4 1 2 0 2 1 3 2024 1 8 1 0 2 4 3 6 4 7 5 9 4 0 1 .01 0 "
                "7 3 2026 4 f f f a 0 0 0 0 0 1")
        out,_ = console(keys,UI.main)
        pages = list(visible(out))
        self.assertEqual([page[0] for page in pages],
                         ["2026-T1","2026-T1","2026-T2","2026-T3","2026-T4","2026-T3"])
        for page,step in zip(pages,(8,8,9,10,11,10)):
            self.assertEqual((page[1],set(page[3])),("99",{"IC","IP"}))
            self.check_limits(page,step)
        self.assertEqual(pages[0],pages[1])

    def test_multiple_horizons_then_specific_date_preserve_model_and_alpha(self):
        session = D.Session()
        data = saved(session)
        menu = TSUI.Menu(session,lambda *_:data)
        keys = "6 7 1 2 2 4 .01 f 0 7 2 2026 7 4 0 0 0"
        with patch.object(S,"fit",wraps=S.fit) as fit:
            out,prompts = console(keys,menu.run)
        self.assertEqual(fit.call_count,1)
        self.assertEqual(prompts.count("Alfa [0.05]: "),1)
        screens = list(visible(out))
        self.assertEqual([row[:2] for row in screens],[("2026-T2","99"),("2026-T3","99"),("2026-T3","99")])
        for screen,step in zip(screens,(9,10,10)):
            self.check_limits(screen,step)

    def test_zero_variance_has_an_explicit_limit_marker(self):
        session = D.Session()
        data = saved(session,(2,4,6,8,10,12,14,16))
        menu = TSUI.Menu(session,lambda *_:data)
        menu.cfg = S.config(raw=True)
        out,_ = console("6 4 _ 0 0 0",menu.run)
        self.assertIn("Yhat = 18",out)
        self.assertIn("IC ND: MSE cero",out)
        self.assertIn("IP ND: MSE cero",out)
        self.assertTrue(all(len(line)<=V.WIDTH for line in TSREP.bounds("IP",-1.234e37,1.234e37)))

    def test_scenario_still_uses_future_x_with_two_intervals(self):
        session = D.Session()
        data = session.store("SER",(1,2,1,(2024,1),"trimestre"),[(i,y,i) for i,y in enumerate(SMALL)])
        menu = TSUI.Menu(session,lambda *_:data)
        out,_ = console("6 7 4 1 8 4 .01 0 5 f f f 0 0 0",menu.run)
        first = next(visible(out))
        self.assertEqual((first[:2],set(first[3])),(("2026-T1","99"),{"IC","IP"}))
        self.assertIn("Escenario X, RLM",out)
        self.assertIn("x0[1] 8",out)
        self.assertGreater(first[3]["IP"][1],first[3]["IC"][1])

    def test_theory_is_available_without_selecting_data(self):
        menu = TSUI.Menu(D.Session(),lambda *_:self.fail("Teoria requirio datos"))
        out,prompts = console("6 6 f 0 0 0",menu.run)
        self.assertIn("Pronostico puntual",out)
        self.assertIn("IC media",out)
        self.assertFalse(any(p.startswith("Alfa") for p in prompts))


if __name__ == "__main__":
    unittest.main()
