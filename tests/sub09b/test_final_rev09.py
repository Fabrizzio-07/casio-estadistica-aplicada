import ast
import os
from pathlib import Path
import re
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

ROOT = Path(os.environ.get("FINAL_PROJECT_ROOT",Path(__file__).resolve().parents[2]))
RELEASE = Path(os.environ.get("FINAL_TEST_RELEASE",Path(__file__).resolve().parents[1]/"FINAL09"))
if not (RELEASE/"FININI.py").is_file():
    RELEASE = ROOT/"06_Salidas/PC4/FINAL/REV_09/FINAL09"
os.environ.setdefault("FINAL_TEST_RELEASE",str(RELEASE))
sys.path.insert(0,str(RELEASE))

from test_final_rev06 import oracle as forecast_oracle, visible
from test_final_rev07 import INVENTARIO, ZETA_YX, oracle

import FDATA
import FINUI as UI
import FVIEW
import TSCORE
import TSVALID

SHORT = (2,4,3,6,4,7,5,9)
ZINC = (.337,.385,.448,.107,.116,.122,.061,.061,.066,
        .332,.349,.402,.098,.102,.112,.050,.053,.055)
SQUARE = (1,2,3,4,2,3,4,1,3,4,1,2,4,1,2,3)
GRADES = (84,79,63,97,81,72,90,93,59,92,77,80,95,91,75,98)
DBCA = (12,15,14,17,19,21,18,24,23,26,21,28)


def many(values):
    return " ".join(str(v) for v in values)


def capture_series(values=SHORT,p=2,year=2024):
    return "1 2 0 %d 1 3 %d 1 %d 1 _ %s 4 0 1"%(p,year,len(values),many(values))


def capture_de(header,y):
    return "2 "+header+" "+many(y)+" 0 4 0 1"


def run(keys):
    keys = iter("" if k=="_" else k for k in keys.split())
    stream = StringIO()
    prompts = []
    def answer(prompt):
        prompts.append(prompt)
        try:
            return next(keys)
        except StopIteration:
            raise AssertionError("Faltan teclas en "+prompt+"\n"+stream.getvalue()[-5000:])
    with patch("builtins.input",side_effect=answer),redirect_stdout(stream):
        UI.main()
    assert next(keys,None) is None,"Sobran teclas"
    return stream.getvalue(),prompts


def exit_exam():
    return "0 0 0 0 0 1"  # Panel, ficha, lista, areas, principal, terminar.


class Rev09(unittest.TestCase):
    def tearDown(self):
        UI._session = UI._paused = None

    def test_recognition_what_to_write_and_theory_without_capture(self):
        out,prompts = run("7 1 2 2 f f 0 3 f 0 4 f 0 0 0 0 0 1")
        self.assertIn("Como reconocer",out)
        self.assertIn("KW:\ndistribuciones",out)
        self.assertIn("Que escribir",out)
        self.assertIn("ANOVA H0 medias",out)
        self.assertNotIn("Sin conjuntos",out)
        self.assertFalse(any("Alfa" in p or p=="ID o 0: " for p in prompts))

    def test_manual_series_scheme_indices_tendency_forecast_same_session(self):
        path = "7 1 1 1 "+capture_series()+" 2 "+"f "*12+"0 0 0 "
        path += "3 1 2 "+"f "*18+"0 0 0 "
        path += "4 1 2 .01 "+"f "*22+"0 0 0 "
        path += "7 1 4 _ 0 0 "+exit_exam()[2:]
        out,prompts = run(path)
        self.assertEqual(out.count("BORRADOR SER"),1)
        self.assertEqual(prompts.count("ID o 0: "),1)
        self.assertIn("CV(D) 0.3872983",out)
        self.assertIn("Media 1.333333",out)
        self.assertIn("Desvio -1.166667 de Y",out)
        self.assertIn("Suma IE 0",out)
        self.assertIn("beta1 0.6507937",out)
        date,level,center,both = next(visible(out))
        _,expected,intervals = forecast_oracle(SHORT,8,3.7074280213249)
        self.assertEqual((date,level),("2026-T1","99"))
        self.assertAlmostEqual(center,expected,delta=5e-6)
        for tag in ("IC","IP"):
            for actual,reference in zip(both[tag],intervals[tag]):
                self.assertAlmostEqual(actual,reference,delta=5e-6)

    def test_annual_comparison_and_store_both_models(self):
        path = "7 1 5 1 "+capture_series(INVENTARIO,4,2016)+" 4 5 1 1 f f f 0 2 "
        path += "4 1 _ "+"f "*6+"0 4 7 "+exit_exam()
        out,prompts = run(path)
        annual = [sum(INVENTARIO[i:i+4])/4 for i in range(0,16,4)]
        _,line = oracle([[1,i] for i in range(4)],annual)
        _,quadratic = oracle([[1,i,i*i] for i in range(4)],annual)
        f = (line-quadratic)/quadratic
        self.assertIn("F %.7g"%f,out)
        self.assertIn("SSE recta %.7g"%line,out)
        self.assertIn("SSE parabola %.7g"%quadratic,out)
        self.assertIn("Guardado #1 Recta",out)
        self.assertIn("Guardado #2 Parabola",out)
        self.assertEqual(prompts.count("ID o 0: "),1)

    def test_physical_protocol_inventory_forecast_reference(self):
        path = "7 1 7 1 "+capture_series(INVENTARIO,4,2016)+" 4 .01 0 "
        out,_ = run(path+exit_exam())
        # Independently formed four-point centered means and regression on Y*.
        match = re.search(r"^2020-T1  99%\nYhat = ([0-9.]+)\n(IC[^\n]+)\n(IP[^\n]+)",out,re.M)
        self.assertIsNotNone(match,out[-2600:])
        center,ic,ip = match.groups()
        both = {row[:2]:tuple(map(float,re.search(r"\[([0-9.]+), *([0-9.]+)\]",row).groups()))
                for row in (ic,ip)}
        self.assertAlmostEqual(float(center),7.6145833333,delta=1e-5)
        for tag,pair in (("IC",(6.91331928,8.31584738)),("IP",(6.10460637,9.12456030))):
            for actual,expected in zip(both[tag],pair):
                self.assertAlmostEqual(actual,expected,delta=1e-5)

    def test_predictive_selection_zeta_no_leak(self):
        session = FDATA.Session()
        def table(y_shift):
            return session.store("SER",(2,4,1,(2021,1),"trimestre"),
                                 [(i,y+(y_shift if i>=16 else 0),x,z) for i,(y,x,z) in enumerate(ZETA_YX)])
        first,second = table(0),table(10)
        UI._session = session
        out,_ = run("7 1 8 1 0 1 3 16 4 12 2 _ "+"f "*18+"0 "+exit_exam())
        self.assertIn("Train 16 test 4",out)
        self.assertIn("RMSE minimo en test",out)
        self.assertNotIn("\nDummy\n",out)
        fit1 = TSVALID.validate(TSCORE.Data(first),16,4,TSCORE.config(),.05,candidates=("RLM",))
        fit2 = TSVALID.validate(TSCORE.Data(second),16,4,TSCORE.config(),.05,candidates=("RLM",))
        self.assertEqual(fit1["RLM"][2],fit2["RLM"][2])
        self.assertEqual([r[2:] for r in fit1["RLM"][1]],[r[2:] for r in fit2["RLM"][1]])
        beta,_ = oracle([[1,x,z] for _,x,z in ZETA_YX[:16]],[y for y,_,_ in ZETA_YX[:16]])
        for actual,reference in zip(fit1["RLM"][2],beta):
            self.assertAlmostEqual(actual,reference,places=7)
        rmse = (sum((y-sum(a*b for a,b in zip(beta,(1,x,z))))**2 for y,x,z in ZETA_YX[16:])/4)**.5
        self.assertIn("RMSE %.7g"%rmse,out)

    def test_dca_complete_and_alfa_change_no_recapture(self):
        path = "7 2 2 1 "+capture_de("2 2 3 2",(1,2,3,4,6))+" 7 1 _ 3 f f 4 f f 5 0 "
        out,prompts = run(path+"8 .1 1 2 3 f f 4 f f 0 "+exit_exam())
        self.assertEqual(out.count("BORRADOR EXP"),1)
        self.assertIn("Trat F 8.1",out)
        self.assertIn("p 0.0653 NR",out)
        self.assertIn("p 0.0653 R",out)
        self.assertIn("Para el examen",out)
        self.assertEqual(len([p for p in prompts if p.startswith("Alfa [")]),2)

    def test_dbca_direct_comparison(self):
        out,_ = run("7 2 3 1 "+capture_de("3 4 1",DBCA)+" 4 1 _ f f f 0 "+exit_exam())
        self.assertEqual(out.count("BORRADOR EXP"),1)
        for number in ("MSE red/comp 6.3","F parcial 16.9","SSE 63","MSE 1.1111"):
            self.assertIn(number,out)

    def test_factorial_zinc_interaction_and_best_cell_ci(self):
        path = "7 2 4 1 "+capture_de("2 3 3",ZINC)+" 1 2 _ 3 f f f f 4 f f f 0 3 3 2 "
        out,prompts = run(path+"f "*17+"0 "+exit_exam())
        self.assertIn("AB F 0.2259",out)
        self.assertIn("de interaccion A x B.",out)
        self.assertIn("A nivel 2",out)
        self.assertIn("B nivel 3",out)
        self.assertIn("IC nominal 95%",out)
        self.assertIn("[0.018, 0.0873]",out)
        self.assertEqual(len([p for p in prompts if p.startswith("Alfa [")]),1)

    def test_latin_manual_and_interpretation(self):
        out,_ = run("7 2 5 1 "+capture_de("4 "+many(SQUARE),GRADES)+" 1 2 _ 1 "+"f "*9
                    +"3 "+"f "*8+"4 "+"f "*9+"0 "+exit_exam())
        for phrase in ("Trat F 8.2706","p 0.05003491 NR","H0 efecto fila=0","H0 efecto columna=0"):
            self.assertIn(phrase,out)

    def test_identify_refuses_unreplicated_ab(self):
        out,prompts=run("7 2 1 1 2 0 f 0 0 0 0 0 1")
        self.assertIn("AB y error mezclados",out)
        self.assertNotIn("ID o 0: ",prompts)

    def test_switch_traditional_and_theory_uses_same_fit(self):
        path = "7 1 4 1 "+capture_series()+" 1 _ f f 0 0 4 0 0 0 0 "
        path += "2 2 5 1 f f 0 0 0 0 0 1"
        original = TSCORE.fit
        with patch.object(TSCORE,"fit",wraps=original) as fit:
            out,prompts = run(path)
        self.assertEqual(fit.call_count,1)
        self.assertEqual(prompts.count("ID o 0: "),1)
        self.assertIn("TENDENCIA Y",out.upper())

    def test_same_session_prunes_invalid_config_and_bounds_storage(self):
        session = FDATA.Session()
        data = session.store("SER",(0,2,1,(2024,1),"trimestre"),list(enumerate(SHORT)))
        menu = UI.area(session,"2")
        menu.use(data,data[3])
        candidate = menu.fit()
        self.assertIs(menu.fit(),candidate)
        for j in range(12):
            session.remember(j,data,(j,))
        self.assertLessEqual(len(session.results),FDATA.MAX_RESULTS)
        edited = session.store("SER",data[3],list(enumerate((3,)+SHORT[1:])),data[0])
        self.assertEqual(edited[1],2)
        self.assertIsNot(UI.area(session,"2"),menu)
        self.assertFalse(session.results)
        self.assertIsNone(UI.area(session,"2").data)

    def test_direct_regression_fit(self):
        path = "7 3 1 1 1 1 1 1 1 5 -2 -2 -2 -1 1 0 2 1 6 2 4 0 1 1 f f 0 "
        out,_=run(path+exit_exam())
        self.assertIn("b0 = 1.0000",out)
        self.assertIn("b1 = 2.0000",out)

    def test_filtered_runner_only_fits_selected_candidates(self):
        d = FDATA.Session().store("SER",(2,4,1,(2021,1),"trimestre"),
                                  [(i,)+row for i,row in enumerate(ZETA_YX)])
        with patch.object(TSCORE,"fit",side_effect=AssertionError("Clasica no pedida")), patch.object(
                TSVALID,"dummy_fit",side_effect=AssertionError("Dummy no pedida")):
            result = TSVALID.validate(TSCORE.Data(d),16,4,TSCORE.config(),.05,candidates=("RLM",))
        self.assertEqual(tuple(result),("RLM",))
        self.assertEqual(len(result["RLM"][1]),4)

    def test_compare_three_seasonal_methods_and_cycle_from_manual_rows(self):
        path = "7 1 2 1 "+capture_series()+" 3 4 1 _ "+"f "*33+"0 0 0 "
        path += "6 1 2 "+"f "*18+"0 "+exit_exam()
        out,_ = run(path)
        for fragment in ("H0 distintas:","ANOVA por fase","Kruskal-Wallis","F parcial estacional",
                         "1-2-1 / 4","C ND","Y recomp. 4"):
            self.assertIn(fragment,out)
        self.assertEqual(out.count("BORRADOR SER"),1)

    def test_guided_graph_pauses_and_resumes_same_workspace(self):
        session = FDATA.Session()
        data = session.store("EXP",("Trat",),[(1,1),(2,1),(3,1),(4,2),(6,2)])
        UI._session = session
        with patch("FGRAPH.draw") as draw:
            run("7 2 2 1 1 0 1 0 6 2")
            draw.assert_called_once()
        self.assertEqual(UI._paused,("exam",("2",1)))
        self.assertIs(UI.area(session,"3").active["data"],data)
        out,_ = run(exit_exam())
        self.assertIn("Solucion experimental",out)
        self.assertNotIn("BORRADOR EXP",out)

    def test_menu_layout_and_unmodified_graph_pause(self):
        rows = tuple(str(i)+" Escenario de examen" for i in range(1,11))
        out=StringIO()
        with redirect_stdout(out),patch("builtins.input",side_effect=("f","a","10")):
            self.assertEqual(FVIEW.menu("RESOLVER EXAMEN",rows),"10")
        self.assertTrue(all(len(row)<=FVIEW.WIDTH for row in out.getvalue().splitlines()))
        with patch("FGRAPH.draw") as draw:
            self.assertTrue(UI.draw(("vista",[],(),None,False)))
        draw.assert_called_once()
        for module in RELEASE.glob("*.py"):
            for node in ast.walk(ast.parse(module.read_bytes())):
                if isinstance(node,ast.Name):
                    self.assertNotIn(node.id,("enumerate","next","hasattr"),module.name)


if __name__=="__main__":
    unittest.main()
