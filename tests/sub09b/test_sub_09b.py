import os
"""Presentation and voluntary-save controls for SUB09B."""
import contextlib
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(os.environ.get("SUB_TEST_RELEASE", Path(__file__).resolve().parents[2]/"src/micropython/SUB09B"))
sys.path.insert(0,str(ROOT))
import FVIEW
import SUB1BREP
import SUBPEAR
import SUBRAM
import SUBNREP
import SUBDREP
import SUBUI
from SUBMOD import fmt


def request(kind):
    return {"title":"Tabla "+kind,"hypothesis":"H0: diseno","alternative":"H1: diferencia",
            "alpha":.05,"type":"pearson","trace":()}


class Presentation(unittest.TestCase):
    def test_sizes_and_both_designs(self):
        tables=(((16,22),(20,30)),((16,22,31),(20,30,21)),
                ((16,22),(20,30),(23,19)),
                ((20,30,40),(35,25,40),(45,35,30)),
                ((20,30,40,50),(35,25,40,20),(45,35,30,40)))
        for table in tables:
            for kind in ("independencia","homogeneidad"):
                result=SUBPEAR.contingency(table,kind=kind)
                pages=SUB1BREP.table_pages(request(kind),result)
                rendered=" ".join(str(x) for x in pages)
                r=len(table); c=len(table[0])
                self.assertIn("Total n = "+fmt(sum(map(sum,table))),rendered)
                for i in range(r):
                    self.assertIn("O%d. = %s"%(i+1,fmt(result["row_totals"][i])),rendered)
                    for j in range(c):
                        self.assertIn("E%d%d="%(i+1,j+1),rendered)
                        self.assertIn("A%d%d="%(i+1,j+1),rendered)
                for j in range(c):
                    self.assertIn("O.%d = %s"%(j+1,fmt(result["col_totals"][j])),rendered)
                for marker in ("Chi2=sum Aij","gl=(r-1)(c-1)","Critico derecha","p = ","Conclusion"):
                    self.assertIn(marker,rendered)
                self.assertIn("asociacion" if kind=="independencia" else "distribuciones poblacionales",rendered)

    def test_three_by_three_numeric_in_both_real_views(self):
        table=((20,30,40),(35,25,40),(45,35,30))
        result=SUBPEAR.contingency(table)
        self.assertAlmostEqual(result["stat"],11.0337465565)
        self.assertAlmostEqual(result["p"],.0261873561)
        self.assertAlmostEqual(result["critical"],9.4877290368)
        self.assertEqual((result["row_totals"],result["col_totals"],result["df"]),
                         ((90,100,110),(100,90,110),4))
        for mode in ("2","5"):
            seen=[]
            with patch.object(FVIEW,"menu",side_effect=(mode,"0")),patch.object(FVIEW,"report",side_effect=lambda *args:seen.append(args)):
                SUB1BREP.view(SUBRAM.Session(),(request("independencia"),result,()))
            self.assertEqual(len(seen),1)
            self.assertTrue(seen[0][2])
            shown=" ".join(str(x) for x in seen[0][1])
            for item in ("11.03374656",".02618735611","9.487729037","E11=(90*100)/300=30",
                         "A11=(20-30)^2/30=","O1. = 90","O.1 = 100","Total n = 300",
                         "Rechazar H0"):
                self.assertIn(item,shown)

    def test_uncalibrated_and_fisher(self):
        result=SUBPEAR.contingency(((0,5),(5,0)))
        result["fisher"]=SUBPEAR.fisher_2x2(((0,5),(5,0)))
        shown=" ".join(str(x) for x in SUB1BREP.table_pages(request("independencia"),result))
        for item in ("Chi2=sum Aij","E11=2.5 < 5","p y critico no calibrados",
                     "Sin region ni decision","Fisher exacta"):
            self.assertIn(item,shown)
        self.assertNotIn("Rechazar H0",shown)

    def test_navigation_help_keeps_page(self):
        result=SUBPEAR.contingency(((20,30,40),(35,25,40),(45,35,30)))
        output=io.StringIO()
        with patch("builtins.input",side_effect=("4","h","0","f","a","0")),contextlib.redirect_stdout(output):
            FVIEW.report("Desarrollo",SUB1BREP.table_pages(request("independencia"),result),True)
        text=output.getvalue()
        self.assertIn("AYUDA",text)
        self.assertIn("Eij=total fila*total",text)
        self.assertIn("E11=(90*100)/300=30",text)
        self.assertIn("Desarrollo ",text)
        self.assertGreaterEqual(text.count("4 Esperadas"),2)

    def test_solo_resultado_never_saves(self):
        session=SUBRAM.Session()
        session.sets={i:None for i in range(6)}
        session.books={i:None for i in range(4)}
        pearson=SUBPEAR.contingency(((20,30),(30,20)))
        original=(len(session.sets),len(session.books))
        with patch.object(SUBRAM,"save",side_effect=AssertionError("guardado involuntario")):
            for _ in range(15):
                with patch.object(FVIEW,"menu",side_effect=("6","0")),patch.object(FVIEW,"report"):
                    SUB1BREP.view(session,(request("independencia"),pearson,()))
            shape_req={"title":"Forma","method":"shape"}
            shape_res={"skew":0.,"excess":0.,"compatible":True}
            with patch.object(FVIEW,"menu",side_effect=("6","0")),patch.object(FVIEW,"report"):
                SUBNREP.view(session,(shape_req,shape_res,()))
            with patch.object(FVIEW,"menu",side_effect=("6","0")),patch.object(FVIEW,"report"):
                SUBDREP.view(session,({"title":"Distribucion"}, {"quick":("p=0.5",)},()))
            with patch.object(FVIEW,"menu",side_effect=("6","0")),patch.object(SUBRAM,"check",return_value=()),patch.object(FVIEW,"report"),patch("SUBVIEW.evidence",return_value=("Z = 1",)),patch("SUBVIEW.decision",return_value="No rechazar H0"),patch("SUBVIEW.conclusion",return_value=("Sin evidencia",)):
                SUBUI.view(session,({"title":"Media"},{},()))
        self.assertEqual((len(session.sets),len(session.books)),original)

    def test_save_option_offered_only_at_twelve(self):
        result=SUBPEAR.contingency(((20,30),(30,20)))
        session=SUBRAM.Session()
        record=session.calculate((),request("independencia"),result)
        with patch.object(FVIEW,"menu",side_effect=("12","1","0")),patch("SUBCAP.text",return_value="Pearson"):
            SUB1BREP.view(session,record)
        self.assertEqual(len(session.books),1)


if __name__=="__main__":
    unittest.main()
