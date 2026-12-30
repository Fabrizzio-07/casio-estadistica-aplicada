import io
import math
import os
import re
import sys
import unittest
from hashlib import sha256
from contextlib import redirect_stdout
from fractions import Fraction as Q
from pathlib import Path
from unittest.mock import patch

ROOT = Path(os.environ.get("FINAL_PROJECT_ROOT",Path(__file__).resolve().parents[2]))
RELEASE = Path(os.environ.get("FINAL_TEST_RELEASE",Path(__file__).resolve().parents[1]/"FINAL08"))
if not (RELEASE/"FININI.py").is_file():
    RELEASE = ROOT/"06_Salidas/PC4/FINAL/REV_08/FINAL08"
sys.path.insert(0,str(RELEASE))
os.environ.setdefault("FINAL_TEST_RELEASE",str(RELEASE))

from test_final_rev06 import oracle as forecast_oracle, visible
from test_final_rev07 import INVENTARIO, ZETA_YX, oracle, ser

import DECAL
import DEDIA
import DEINF
import DEPOST
import DEUI
import DEREP
import FDATA
import FINUI
import FVIEW
import RGUI
import TSUI


ZINC = ((.337,.385,.448),(.107,.116,.122),(.061,.061,.066),
        (.332,.349,.402),(.098,.102,.112),(.050,.053,.055))
LATIN = (((1,84),(2,79),(3,63),(4,97)),((2,81),(3,72),(4,90),(1,93)),
         ((3,59),(4,92),(1,77),(2,80)),((4,95),(1,91),(2,75),(3,98)))
DBCA = ((12,15,14,17),(19,21,18,24),(23,26,21,28))
DCA_CAPTURE = "1 2 2 2 2 3 2 1 2 3 4 6 0 4 0 1 _ "
SER_CAPTURE = "2 2 6 4 1 2 0 2 1 3 2024 1 8 1 _ 2 4 3 6 4 7 5 9 4 0 1 .01 "


def console(keys,callback):
    tokens = iter("" if x=="_" else x for x in keys.split())
    output = io.StringIO()
    with patch("builtins.input",side_effect=tokens) as reader,redirect_stdout(output):
        callback()
    assert next(tokens,None) is None, "Entradas sin consumir"
    return output.getvalue(), [call.args[0] for call in reader.call_args_list]


def experimental(session, fields, rows):
    data = session.store("EXP",fields,rows)
    return data, DEUI.Menu(session,lambda *_:data)


def zinc(session):
    return experimental(session,("A","B","Rep"),
                        [(y,i//3+1,i%3+1,r+1) for i,g in enumerate(ZINC) for r,y in enumerate(g)])


def read_number(out,prefix):
    return float(re.search(r"^"+re.escape(prefix)+r"\s+([-+0-9.eE]+)",out,re.M).group(1))


class Rev08(unittest.TestCase):
    def tearDown(self):
        FINUI._session = FINUI._paused = None

    def test_exam_index_theory_and_glossary_without_data(self):
        out, prompts = console("7 2 F a 10 3 f f 0 0 0 4 2 f 0 0 0 0 1",FINUI.main)
        title = "FINAL REV09 CAND." if RELEASE.name == "FINAL09" else "FB405 SUB REV09"
        for phrase in (title,"EXPERIMENTOS 2/", "Completar ANOVA",
                       "interpretacion de AB", "MMC media movil", "R relativo C*I o C+I"):
            self.assertIn(phrase,out)
        self.assertIsNone(FINUI._session)
        self.assertFalse(any("Alfa" in x or "Dato" in x for x in prompts))

    def test_long_menu_a_f_numeric_options_and_formula_boundaries(self):
        labels = tuple("%s Texto de una opcion larga"%i for i in range(1,9))
        out, _ = console("f A 7",lambda:self.assertEqual(FVIEW.menu("MENU",labels),"7"))
        self.assertIn("MENU 2/",out)
        self.assertEqual(out.count("MENU 1/"),2)
        self.assertTrue(all(len(line)<=FVIEW.WIDTH for line in out.splitlines()))
        rows = FVIEW.pages(("IC [1.2345e-10, 2.3456e-09]","F=(SSEr-SSEc)/q/MSEc",
                            "Regresor I(X1=12345)"))
        self.assertTrue(all(len(row)<=FVIEW.WIDTH for row in rows))
        self.assertIn("1.2345e-10"," ".join(rows))
        self.assertIn("2.3456e-09"," ".join(rows))
        self.assertIn("I(X1=12345)","".join(rows))

    def test_experiment_theory_and_manual_never_pick_dataset(self):
        menu = DEUI.Menu(FDATA.Session(),lambda *_:self.fail("Teoria pidio datos"))
        out,prompts = console("1 3 "+"f "*12+"0 0 9 3 2 "+"f "*14+"0 0 0 0",menu.run)
        for term in ("Yij=mu+tau_i+eij","sum(ni*tau_i)=0","DBICA","conectividad","SCTrat"):
            self.assertIn(term,out)
        self.assertFalse(any("Alfa" in p for p in prompts))
        for f in RELEASE.glob("*THEO*.py"):
            self.assertNotRegex(f.read_text(encoding="ascii"),r"(?i)ANOVA pendiente|REV01 valida")

    def test_dca_manual_substitution_and_report_jumps(self):
        session = FDATA.Session()
        menu = DEUI.Menu(session,None)
        out,prompts = console(DCA_CAPTURE+"2 f 3 f f 4 f f 5 0 1 f 0 0 0",menu.run)
        data = session.sets[1]
        y = [Q(row[0]) for row in data[4]]
        fc = sum(y)**2/len(y)
        sst = sum(v*v for v in y)-fc
        between = sum(sum(g)**2/len(g) for g in (y[:3],y[3:]))-fc
        self.assertAlmostEqual(read_number(out,"FC"),float(fc),places=4)
        self.assertAlmostEqual(read_number(out,"SST"),float(sst),places=4)
        self.assertAlmostEqual(read_number(out,"Trat SC"),float(between),places=4)
        f = float(3*between/(sst-between))
        self.assertAlmostEqual(read_number(out,"Trat F"),f,places=4)
        u = math.sqrt(f/3)
        self.assertAlmostEqual(read_number(out,"p"),1-2/math.pi*(math.atan(u)+u/(1+u*u)),delta=.00005)
        self.assertIn("No se rechaza H0.",out)
        self.assertIn("H0 medias trat iguales",next(row[1] for row in DEREP.tests(menu.active,.05,True)
                      if type(row)==tuple and row[0]=="Trat"))
        self.assertIn("Para el examen",out)
        self.assertEqual(prompts.count("Alfa [0.05]: "),1)
        self.assertIs(data,menu.active["data"])

    def test_dbca_manual_comparison_and_hypotheses(self):
        session = FDATA.Session()
        menu = DEUI.Menu(session,lambda *_:session.sets[1])
        keys = "6 2 2 3 4 1 12 15 14 17 19 21 18 24 23 26 21 28 0 4 0 1 1 _ "
        out,_ = console(keys+"f "*18+"0 0 2 2 1 0 _ 1 "+"f "*12+"0 0 0",menu.run)
        fc = Q(sum(map(sum,DBCA))**2,12)
        sst = sum(y*y for group in DBCA for y in group)-fc
        tr = sum(Q(sum(g)**2,4) for g in DBCA)-fc
        bl = sum(Q(sum(g)**2,3) for g in zip(*DBCA))-fc
        sse_r,sse_c = sst-tr,sst-tr-bl
        self.assertAlmostEqual(read_number(out,"MSE red/comp"),float((sse_r/9)/(sse_c/6)),places=4)
        self.assertAlmostEqual(read_number(out,"F parcial"),float((bl/3)/(sse_c/6)),places=4)
        self.assertIn("H0 todo b_j=0",out)
        self.assertIn("Bloques aditivos.",out)

    def test_zinc_anova_best_and_bartlett(self):
        session = FDATA.Session()
        data,menu = zinc(session)
        session.labels[data[0]] = {"A":{2:"Tipo B"},"B":{3:"Arequipa"}}
        out,_ = console("3 2 1 0 _ 3 "+"f "*16+"0 0 5 2 5 3 2 _ _ "+"f "*20
                        +"0 0 7 2 1 _ "+"f "*28+"0 0 0",menu.run)
        groups = [[Q(str(v)) for v in g] for g in ZINC]
        sse = sum(sum((y-sum(g)/3)**2 for y in g) for g in groups)
        b = [groups[i]+groups[i+3] for i in range(3)]
        fc = sum(sum(g) for g in groups)**2/18
        scb = sum(sum(g)**2/6 for g in b)-fc
        self.assertAlmostEqual(read_number(out,"B F"),float(scb/2/(sse/12)),delta=.0001)
        self.assertIn("A Tipo B (2)",out)
        self.assertIn("B Arequipa (3)",out)
        m = float(sum(groups[-1])/3)
        margin = 2.178812829667*math.sqrt(float(sse)/36)
        interval = re.search(r"\[([0-9.]+), ([0-9.]+)\]",out)
        for val,ref in zip(interval.groups(),(m-margin,m+margin)):
            self.assertAlmostEqual(float(val),ref,delta=5e-5)
        variances = [float(sum((y-sum(g)/3)**2 for y in g)/2) for g in groups]
        sp = sum(variances)/6
        corr = 1+(6/2-1/12)/15
        chi = (12*math.log(sp)-2*sum(math.log(s) for s in variances))/corr
        self.assertAlmostEqual(read_number(out,"Chi2"),chi,delta=.0001)
        self.assertIn("S=sum(d_i*ln(s_i2))",out)

    def test_latin_exam_f_and_distinct_block_hypotheses(self):
        rows = [(y,t,i+1,j+1) for i,row in enumerate(LATIN) for j,(t,y) in enumerate(row)]
        _,menu = experimental(FDATA.Session(),("Trat","Fila","Col"),rows)
        out,_ = console("4 2 1 0 _ 1 "+"f "*13+"3 "+"f "*8+"4 "+"f "*17+"0 0 0",menu.run)
        fc = Q(sum(r[0] for r in rows)**2,16)
        ss = [sum(Q(sum(r[0] for r in rows if r[axis]==i)**2,4) for i in range(1,5))-fc
              for axis in (1,2,3)]
        sse = sum(r[0]**2 for r in rows)-fc-sum(ss)
        self.assertAlmostEqual(read_number(out,"Trat F"),float(ss[0]/3/(sse/6)),delta=.00005)
        self.assertIn("H0 efecto fila=0",out)
        self.assertIn("H0 efecto columna=0",out)
        p = re.search(r"Cols F [^\n]+\ngl 3,6\np ([\d.]+) NR",out).group(1)
        self.assertAlmostEqual(float(p),.05003491,places=8)

    def test_interaction_interpretation_responds_to_f(self):
        for cells,rejects in ((ZINC,False),(((0,1,2),(9,10,11),(0,1,2),(9,10,11),(0,1,2),(9,10,11)),True)):
            session = FDATA.Session()
            rows = [(y,i//3+1,i%3+1,j+1) for i,g in enumerate(cells) for j,y in enumerate(g)]
            data,menu = experimental(session,("A","B","Rep"),rows)
            out,_ = console("3 1 1 0 _ "+"f "*11+"0 0 0",menu.run)
            self.assertIn("Usa efectos simples." if rejects else "de interaccion A x B.",out)
            self.assertEqual(rows,[tuple(r) for r in data[4]])

    def test_interval_effect_weights_bonferroni_and_prediction(self):
        data = FDATA.Session().store("EXP",("Trat",),[(1,1),(2,1),(3,1),(4,2),(6,2)])
        fit = DECAL.table(data,0,("Trat",))
        w = DEINF.effect(fit,{1:1.})
        out,_ = console("f "*15+"0",lambda:FVIEW.report("IC",DEPOST.report(
            fit,("single","Efecto vs mu 1",w,0,2,False,True),.05,True)))
        self.assertAlmostEqual(read_number(out,"Est"),-1.2,places=4)
        self.assertAlmostEqual(read_number(out,"h"),2/15,delta=.00005)
        self.assertAlmostEqual(read_number(out,"EE"),math.sqrt(8/45),delta=.00005)
        self.assertIn("Alfa por IC 0.025",out)
        for predict, text in ((False,"IC estima un parametro."),(True,"IP cubre un valor nuevo.")):
            rows = list(DEPOST.report(fit,("single","Y trat 1",{1:1},0,1,predict,False),.05,True))
            self.assertIn(text,rows)
            self.assertIn("EE "+DEREP.q(math.sqrt(4/3*(1/3+int(predict)))),
                          [x for row in rows for x in (row if type(row)==tuple else (row,))])

    def test_dca_shape_or_bartlett_by_actual_groups(self):
        session = FDATA.Session()
        menu = DEUI.Menu(session,None)
        out,prompts = console(DCA_CAPTURE+"0 0 7 2 4 "+"f "*10+"0 0 0",menu.run)
        self.assertIn("Exceso",out)
        self.assertIn("Referencia +/-2 EE",out)
        self.assertEqual(prompts.count("Alfa [0.05]: "),1)
        data,_ = experimental(session,("Trat","Bloque"),
                              [(v,i+1,j+1) for i,r in enumerate(DBCA) for j,v in enumerate(r)])
        with self.assertRaisesRegex(ValueError,"residuos dependientes"):
            DEDIA.homogeneity(DECAL.table(data,1,("Trat","Bloque")),.05)

    def test_annual_from_original_quarters_model_comparison(self):
        session = FDATA.Session()
        source = ser(session,INVENTARIO)
        menu = TSUI.Menu(session,lambda *_:source.data)
        out,_ = console("5 8 4 3 1 1 "+"f "*4+"0 2 8 4 1 _ "+"f "*12+"0 2 "
                        +"f "*14+"0 0 0",menu.run)
        a = [float(sum(map(Q,g))/4) for g in zip(*(iter(INVENTARIO),)*4)]
        steps = list(range(4))
        _,sser = oracle([[1,t] for t in steps],a)
        _,ssec = oracle([[1,t,t*t] for t in steps],a)
        for val in a:
            self.assertIn("Y %.4g"%val,out)
        self.assertAlmostEqual(read_number(out,"SSE recta"),sser,places=6)
        self.assertAlmostEqual(read_number(out,"SSE parabola"),ssec,places=6)
        self.assertAlmostEqual(read_number(out,"F"),(sser-ssec)/ssec,places=5)
        self.assertIn("Aporte de t^2\nincierto",out)

    def test_dummy_zeta_visible_anidamiento(self):
        session = FDATA.Session()
        data = session.store("SER",(2,4,1,(2021,1),"trimestre"),
                             [(i,)+row for i,row in enumerate(ZETA_YX)])
        menu = TSUI.Menu(session,lambda *_:data)
        out,_ = console("2 8 4 4 2 1 1 1 2 3 _ 2 _ "+"f "*22+"0 0 0",menu.run)
        design = [[1,i]+[int(i%4+1==k) for k in (1,3,4)] for i in range(len(ZETA_YX))]
        y = [row[0] for row in ZETA_YX]
        _,sser = oracle([row[:2] for row in design],y)
        _,ssec = oracle(design,y)
        self.assertAlmostEqual(read_number(out,"F"),((sser-ssec)/3)/(ssec/15),delta=5e-6)
        self.assertIn("Fase ref 2",out)
        self.assertIn("Dadas la tendencia",out)
        self.assertIn("Completo",out)

    def test_forecast_manual_prints_two_correct_intervals(self):
        out,_ = console(SER_CAPTURE+"0 5 "+"f "*9+"0 0 0 0 0 1",FINUI.main)
        date,level,center,both = next(visible(out))
        _,expected,limits = forecast_oracle((2,4,3,6,4,7,5,9),8,3.7074280213249)
        self.assertEqual((date,level),("2026-T1","99"))
        self.assertAlmostEqual(center,expected,delta=5e-6)
        for key in ("IC","IP"):
            for actual,reference in zip(both[key],limits[key]):
                self.assertAlmostEqual(actual,reference,delta=5e-6)
        self.assertIn("h0 ",out)
        self.assertIn("Recompone Y: T+IE",out)

    def test_cycle_substitution_recomposes_and_nd_at_edges(self):
        session = FDATA.Session()
        data = ser(session,INVENTARIO)
        menu = TSUI.Menu(session,lambda *_:data.data)
        out,_ = console("4 2 "+"f "*75+"0 0 0",menu.run)
        r_prev = read_number(out,"R previo")
        twice_r = read_number(out,"2*R")
        r_next = read_number(out,"R sig.")
        self.assertAlmostEqual(read_number(out,"Suma/4 ="),(r_prev+twice_r+r_next)/4,places=6)
        self.assertAlmostEqual(read_number(out,"Y recomp."),INVENTARIO[1],places=6)
        self.assertIn("C ND",out)
        self.assertIn("C historico, futuro",out)

    def test_regression_with_and_without_intercept_prints_correct_df(self):
        session = FDATA.Session()
        data = session.store("REG",(1,True,((1,"x",None),)),[(-2,-2),(-2,-1),(1,0),(2,1),(6,2)])
        menu = RGUI.Menu(session,lambda *_:data)
        keys = "2 2 1 1 _ "+"f "*5+"0 5 2 2 _ "+"f "*5+"0 0 0"
        out,_ = console(keys,menu.run)
        self.assertIn("SST corregida",out)
        self.assertIn("SST=Y'Y",out)
        self.assertIn("H0: todos beta=0",out)
        fs = [float(x) for x in re.findall(r"^F ([0-9.]+)\s*$",out,re.M)]
        self.assertEqual(len(fs),2)
        self.assertAlmostEqual(fs[0],30,places=6)
        self.assertAlmostEqual(fs[1],160/9,places=5)
        self.assertIs(session.sets[1],data)

    def test_hlg_prints_w_and_actual_substitution(self):
        session = FDATA.Session()
        data = session.store("REG",(1,True,((1,"x",None),)),[(-2,-2),(-2,-1),(1,0),(2,1),(6,2)])
        menu = RGUI.Menu(session,lambda *_:data)
        out,_ = console("4 2 1 1 1 2 1 0 0 0 1 0 _ "+"f "*15+"0 0 0",menu.run)
        self.assertIn("W[1,1]\nValor 0.2666667",out)
        self.assertIn("W[2,2]\nValor 0.1333333",out)
        self.assertAlmostEqual(read_number(out,"F"),16.875,places=6)
        self.assertAlmostEqual(read_number(out,"Numerador"),33.75,places=6)

    def test_calculation_modules_unchanged(self):
        # REV_04: exact SHA baselines for three intentionally extended REG modules.
        expected = {
            "DECAL":"10b8ec1dcd8bf03a859aab43a099827c167f0c215bdbba624eb5e5aa7d24930c",
            "DEINF":"f36ffe8f27b241eb8aef8fd176befe6185bf0e5dc46c7628776b6a81ca2ec96c",
            "DECAP":"574741b798015ce33ec1865ad7c1d6ca5b2d507999fc9a92c88e852adad22b02",
            "PC4CAL":"aaf1fce14244ada77d4504a953d4c4b4b464e100d9b95324c571c74c9ca2f02e",
            "PROB":"e812b90b0b75d9f4129d040580dd296b0543e72b4ac1178e7d8b39c4ad422145",
            "TSCORE":"22f40c963da06d21d8a168193669e51634ea731ec9c6add43577854ff5def25c",
            "TSADV":"498888c6ccb22c5ffbca5e6b1f069816c1dbe7ee3cb46a9d1597c618bf69d2f0",
            "RGFIT":"732583069204eba007b13f099bcc3144a2d19fc55f08977bbffa01b89c1170f6",
            "RGSEL":"bbe3b76a9c730138e31d24be03630c15d498379af27fa6de4dee72164d101416",
            "FGRAPH":"bcd12b18665cdceaaf37868c1328d39474cecce1971ec6bda8d6b9ea0bf4ae9f",
            "FDATA":"e5135da4bffe2a8c8bee31ae8d77b47c334f6a91d1f74ffb711ea26409ec0b18",
        }
        if RELEASE.name == "FINAL09":
            expected.update({
                "DECAP":"367c3e1b4b9f344dc824a6ce9b23a335514af360e0e46a5c28124f5c83f8982f",
                "RGFIT":"af1868b7d0beabfcc459069fa950696c65017514539efa930438e5be71bf636c",
                "RGSEL":"fb44ebc521da57fbe6ec02f044403309ce01a0706c318bd13ee9437c15dfa478",
                "FDATA":"735f450f8db68462cca443955c8da293ec97e3dd8ed18c6fd6bb88b6467bfd06",
            })
        for name,digest in expected.items():
            self.assertEqual(sha256((RELEASE/(name+".py")).read_bytes()).hexdigest(),digest,name)


if __name__=="__main__":
    unittest.main()
