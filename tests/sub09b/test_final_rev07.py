import io
import math
import os
from pathlib import Path
import sys
import unittest
from contextlib import redirect_stdout
from fractions import Fraction as Q
from unittest.mock import patch

ROOT = Path(os.environ.get("FINAL_PROJECT_ROOT",Path(__file__).resolve().parents[2]))
ARCHIVE = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "02_Desarrollo/Micropython/03_FINAL"
RELEASE = Path(os.environ.get("FINAL_TEST_RELEASE",ARCHIVE/"FINAL07"))
sys.path[:0] = [str(RELEASE)] if (RELEASE/"FININI.py").is_file() else [str(SOURCE),str(ROOT/"06_Salidas/PC4/MicroPython")]

import FBOOK as B
import FDATA as D
import FVIEW as V
import FINUI
import TCAL
import TSADV as A
import TSCORE as S
import TSDS
import TSOUT
import TSSTAT
import TSUI
import TSXUI

INVENTARIO = (6.7,4.9,10,12.7,6.5,4.8,9.8,13.6,6.9,4.3,10.4,13.1,7,5.5,10.8,15)
ZETA_YX = ((83.8,11.30,31.80),(85.6,12.21,32.50),(87.8,12.33,33.20),(93.3,12.58,32.40),
           (89.6,11.64,33.80),(91.,11.32,34.30),(93.9,12.06,35.30),(98.7,13.90,35.70),
           (96.4,12.68,36.40),(96.,12.35,36.30),(98.2,13.29,37.10),(105.8,19.40,36.60),
           (100.1,18.19,37.60),(102.6,18.93,38.30),(105.4,17.68,39.30),(115.4,25.60,40.20),
           (110.1,23.05,41.10),(111.1,24.19,41.40),(110.1,25.96,41.10),(120.7,28.20,41.40))


def ser(session,y,p=4,start=2016,skip=0):
    return S.Data(session.store("SER",(0,p,1,(start,1),"trimestre"),[(i+skip,v) for i,v in enumerate(y)]))


def console(keys,callback):
    inputs = iter("" if k=="_" else k for k in keys.split())
    output = io.StringIO()
    with patch("builtins.input",side_effect=inputs),redirect_stdout(output):
        result = callback()
    if next(inputs,None) is not None:
        raise AssertionError("Interfaz dejo entradas sin consumir")
    return result,output.getvalue()


def oracle(x,y):
    # Independent normal equations with rational elimination for small fixtures.
    x = [[Q(str(v)) for v in row] for row in x]
    y = [Q(str(v)) for v in y]
    cols = list(zip(*x))
    p = len(cols)
    a = [[sum(v*w for v,w in zip(c,d)) for d in cols]+[sum(v*w for v,w in zip(c,y))] for c in cols]
    for i in range(p):
        leading = a[i][i]
        a[i] = [v/leading for v in a[i]]
        for j in range(p):
            if j!=i:
                d = a[j][i]
                a[j] = [u-d*v for u,v in zip(a[j],a[i])]
    beta = [row[-1] for row in a]
    sse = sum((v-sum(w*b for w,b in zip(row,beta)))**2 for row,v in zip(x,y))
    return [float(b) for b in beta], float(sse)


class Rev07(unittest.TestCase):
    def tearDown(self):
        FINUI._session = FINUI._paused = None

    def test_cycle_docente_and_mmc_recombine_in_both_schemes(self):
        for mult in (False,True):
            data = ser(D.Session(),INVENTARIO)
            fit = S.fit(data,data.n,S.config(mult=mult))
            rows = list(A.cycle(data,fit,"docente"))
            relative = [des/t if mult else des-t for _,_,_,_,des,t,*_ in rows]
            self.assertIsNone(rows[0][7])
            self.assertIsNone(rows[-1][-1])
            for i,row in enumerate(rows[1:-1],1):
                expected = (relative[i-1]+2*relative[i]+relative[i+1])/4
                self.assertAlmostEqual(row[7],expected)
                self.assertAlmostEqual(row[-1],data.y(i))
            old = list(A.cycle(data,fit,"mm"))
            self.assertIsNone(old[1][7])
            self.assertNotAlmostEqual(old[5][7],rows[5][7])
            self.assertAlmostEqual(old[5][-1],data.y(5))
            self.assertAlmostEqual(S.prediction(data,fit,data.last+1)[0],
                                   S.original(data,fit,data.last+1,sum(x*b for x,b in zip(S.vector(fit,data.last+1),fit["model"]["beta"]))))

    def test_manual_cycle_ui_and_method_selection(self):
        create = "2 2 4 2 1 2 0 2 1 3 2024 1 8 1 0 2 4 3 6 4 7 5 9 4 0 1"
        _,out = console(create+" f f 0 8 4 2 1 f 0 0 0 0 0 1",FINUI.main)
        self.assertIn("1-2-1 / 4",out)
        self.assertIn("Media movil REV06",out)
        self.assertIn("C ND",out)

    def test_raw_multiplicative_keeps_scheme_and_no_extra_ie(self):
        data = ser(D.Session(),INVENTARIO)
        menu = TSUI.Menu(D.Session(),None)
        console("1 2 3 2 2 0",lambda:TSXUI.configure(menu))
        self.assertTrue(menu.cfg[0] and menu.cfg[6])
        fit = S.fit(data,data.n,menu.cfg)
        self.assertIsNone(fit["idx"])
        self.assertEqual(fit["cfg"][7],"y")
        self.assertEqual(len(S.indices(data,data.n,menu.cfg[0])["E"]),4)
        raw = ser(D.Session(),(-2,-3,-4,-5,-6,-8,-9,-10),p=2)
        fit = S.fit(raw,raw.n,S.config(mult=True,raw=True))
        self.assertLess(S.prediction(raw,fit,8)[0],0)
        with self.assertRaises(ValueError):
            S.fit(data,data.n,S.config(raw=True,kind="exponencial",scale="y"))

    def test_inventory_real_annual_f_partial_and_diagnostics(self):
        session = D.Session()
        data = ser(session,INVENTARIO)
        a = S.Data(A.annual_save(session,data,"promedio",None))
        self.assertEqual(a.p,1)
        expected = (8.575,8.675,8.675,9.575)
        for i,avg in enumerate(expected):
            self.assertAlmostEqual(a.y(i),avg)
        t = (-6,-4,-2,0)
        cfg = S.config(coding=(3.,2.,6.),raw=True)
        fit = S.fit(a,a.n,cfg)
        coeff, small = oracle([[1,j] for j in t],expected)
        _, large = oracle([[1,j,j*j] for j in t],expected)
        self.assertAlmostEqual(fit["model"]["beta"][1],coeff[1])
        result = S.compare_curvature(a,fit,.05)
        self.assertAlmostEqual(result["F"],(small-large)/large)
        self.assertEqual((result["gl1"],result["gl2"]),(1,1))
        no_intercept = S.fit(a,a.n,S.config(coding=(3.,2.,6.),raw=True,intercept=False))
        result_b0 = S.compare_curvature(a,no_intercept,.05)
        _, aerr = oracle([[j] for j in t],expected)
        _, berr = oracle([[j,j*j] for j in t],expected)
        self.assertAlmostEqual(result_b0["F"],(aerr-berr)/(berr/2))
        self.assertEqual((result_b0["gl1"],result_b0["gl2"]),(1,2))
        self.assertEqual(len(TSSTAT.diagnostics(a,fit,.05)),6)
        self.assertEqual(session.derived[a.data[0]][:3],(data.data[0],1,"promedio"))

    def test_annual_partial_years_totals_levels_and_invalidation(self):
        session = D.Session()
        data = ser(session,tuple(range(1,11)),skip=1)
        self.assertEqual(A.annual_rows(data,"total"),[(2016,6,3,4),(2017,22,4,4),(2018,27,3,4)])
        a = A.annual_save(session,data,"nivel",None)
        self.assertEqual(a[4],((0,7.),))
        edit = list(data.rows)
        edit[0] = (1,100.)
        session.store("SER",data.meta,edit,data.data[0])
        self.assertNotIn(a[0],session.sets)

    def test_annual_ui_save_activate_reopen(self):
        session = D.Session()
        data = ser(session,INVENTARIO)
        menu = TSUI.Menu(session,lambda *_:data.data)
        _,out = console("5 8 4 3 1 1 0 2 1 _ 0 8 4 1 0 0 0",menu.run)
        self.assertIn("Anual promedio",out)
        self.assertIn("Mismas filas y escala",out)
        self.assertEqual(menu.data.p,1)

    def test_affine_coordinates_polynomial_exponential_and_covariance(self):
        data = ser(D.Session(),INVENTARIO)
        for kind,deg in (("polinomio",4),("exponencial",1),("potencia",1)):
            cfg = S.config(kind=kind,degree=deg,coding=4,raw=True)
            fit = S.fit(data,data.n,cfg)
            a,b = (0.,.5) if kind=="potencia" else (-1.,.5)
            beta,cov,_ = A.reexpress(fit,a,b)
            x = 6.
            v = ([1.,math.log(x)] if kind=="potencia" else [x**j for j in range(deg+1)])
            old = ([1.,math.log(a+b*x)] if kind=="potencia" else [(a+b*x)**j for j in range(deg+1)])
            self.assertAlmostEqual(sum(q*w for q,w in zip(beta,v)),sum(q*w for q,w in zip(fit["model"]["beta"],old)))
            var_old = fit["model"]["MSE"]*sum(old[i]*old[j]*u for i,row in enumerate(fit["model"]["inv"]) for j,u in enumerate(row))
            var_new = sum(v[i]*v[j]*u for i,row in enumerate(cov) for j,u in enumerate(row))
            self.assertAlmostEqual(var_new,var_old,places=9)
            if kind=="potencia":
                with self.assertRaises(ValueError):
                    A.reexpress(fit,1,b)
        fit = S.fit(data,data.n,S.config(raw=True,degree=2))
        same,_,_ = A.reexpress(fit,0,.25)
        divided,_,_ = A.reexpress(fit,0,.25,4)
        for x,b in zip(same,divided):
            self.assertAlmostEqual(x/4,b)

    def test_custom_month_boundary_and_codes(self):
        session = D.Session()
        data = ser(session,INVENTARIO)
        self.assertEqual(TCAL.axis(0,8,1),(3.5,1))
        self.assertEqual(TCAL.axis(0,8,2),(3.5,2))
        self.assertEqual(TCAL.axis(0,7,2),(3,1))
        a = S.Data(A.annual_save(session,data,"promedio",None))
        cfg,_ = console("5 2019 7 2 2",lambda:TSXUI.calendar_axis(a))
        self.assertEqual(cfg,(3.,2.,6.))
        as_mid = S.fit(a,a.n,S.config(raw=True,coding=cfg))
        self.assertIn("t -6",list(flatten(TSOUT.coding(a,as_mid))))

    def test_dummy_zeta_regression_against_independent_solver(self):
        session = D.Session()
        data = S.Data(session.store("SER",(2,4,1,(2021,1),"trimestre"),[(i,)+row for i,row in enumerate(ZETA_YX)]))
        fit = TSDS.fit(data,(S.config(raw=True,coding=3),2,()))
        labels = [1,3,4]
        x = [[1,i]+[int(i%4+1==k) for k in labels] for i in range(data.n)]
        y = [row[0] for row in ZETA_YX]
        beta,large = oracle(x,y)
        _,small = oracle([row[:2] for row in x],y)
        for a,b in zip(fit["model"]["beta"],beta):
            self.assertAlmostEqual(a,b,places=8)
        self.assertAlmostEqual(S.nested(fit["small"],fit["model"],.05)["F"],((small-large)/3)/(large/15))
        self.assertEqual(len(TSSTAT.diagnostics(data,fit,.05)),6)
        self.assertEqual(TSDS.anova_model(data)["model"]["resid"][0],y[0]-sum(y[::4])/5)

    def test_dummy_log_quadratic_extra_no_intercept_and_capacity(self):
        session = D.Session()
        n = 12
        xs = [i%3 +.4*(i%4) for i in range(n)]
        rows = [(i,math.exp(.08*i+.003*i*i+.25*(i%2)+.12*xs[i]+.012*(i%5)),xs[i]) for i in range(n)]
        data = S.Data(session.store("SER",(1,2,1,(2024,1),"trimestre"),rows))
        cfg = S.config(raw=True,coding=3,degree=2,scale="log",intercept=False)
        fit = TSDS.fit(data,(cfg,1,(1,)))
        beta,_ = oracle([[i,i*i,xs[i],i%2] for i in range(n)],[math.log(row[1]) for row in rows])
        for a,b in zip(fit["model"]["beta"],beta):
            self.assertAlmostEqual(a,b,places=8)
        self.assertFalse(fit["model"]["intercept"])
        with self.assertRaisesRegex(ValueError,"hasta 4"):
            TSDS.fit(data,(S.config(raw=True,degree=3),1,(1,)))

    def test_dummy_options_diagnostic_and_graph_point_to_the_same_fit(self):
        session = D.Session()
        data = ser(session,INVENTARIO)
        menu = TSUI.Menu(session,lambda *_:data.data)
        keys = ("2 8 4 4 2 1 1 1 2 3 2 _ "+"f "*10+"0 0 8 8 4 2 2 _ 0 0 "
                "9 8 4 8 1")
        graph,out = console(keys,menu.run)
        self.assertIn("Fase ref 2",out)
        self.assertIn("Residuos dummy",out)
        self.assertEqual(graph[0],"QQ dummy")
        self.assertEqual(len(graph[1][-1][1]),data.n)
        self.assertIsNone(menu.selected_fit)

    def test_reexpress_annual_ui_books_numeric_covariance(self):
        session = D.Session()
        data = ser(session,INVENTARIO)
        annual = A.annual_save(session,data,"promedio",None)
        menu = TSUI.Menu(session,lambda *_:annual)
        keys = "5 8 4 2 2019 7 3 2 f f 0 1 Mid 0 0"
        _,out = console(keys,menu.run)
        self.assertIn("t viejo = a+b*t nuevo",out)
        self.assertEqual(session.books[1][0],"eje")
        self.assertEqual(len(session.books[1][4][-1]),2)
        self.assertEqual(len(session.books[1][4][-1][0]),2)

    def test_diagnostic_shape_and_paged_matrices(self):
        skew,k,ee1,ee2 = TSOUT.shape((1,2,3,4,5))
        self.assertEqual(skew,0)
        self.assertAlmostEqual(k,34/(5*2.5**2))
        self.assertAlmostEqual(ee1,math.sqrt(6/5))
        self.assertAlmostEqual(ee2,math.sqrt(24/5))
        with self.assertRaises(ValueError):
            TSOUT.shape((2,2,2))
        data = ser(D.Session(),INVENTARIO)
        model = S.fit(data,data.n,S.config(raw=True,intercept=False))
        rows = list(TSOUT.matrices(model["model"],*A.design(data,model)))
        for label in ("Inversa X'X","Cov(beta)","Rxx centrada"):
            self.assertIn(label,rows)
        self.assertTrue(all(len(s)<=V.WIDTH for s in V.pages(list(flatten(rows)))))

    def test_book_ui_lifetime_compare_and_max(self):
        session = D.Session()
        data = ser(session,INVENTARIO)
        c1,c2 = S.config(raw=True),S.config(raw=True,degree=2)
        for cfg in (c1,c2,c1,c2):
            B.put(session,"tendencia",data.data,cfg,S.fit(data,data.n,cfg))
        with self.assertRaisesRegex(ValueError,"maximo 4"):
            B.put(session,"indices",data.data,c1,{})
        f = B.compare(session.books[1],session.books[2],.05)
        self.assertEqual(f["gl2"],13)
        ui = TSUI.Menu(session,None)
        _,out = console("2 0 1 0 5 0 1 Recta 3 0 1 6 0 1 0 0",lambda:B.menu(session,ui))
        self.assertIn("Activado",out)
        self.assertEqual(session.books[1][1],"Recta")
        self.assertIs(ui.fit(),session.books[1][4])
        rows = [(i,v+1) for i,v in data.rows]
        session.store("SER",data.meta,rows,data.data[0])
        self.assertFalse(session.books)

    def test_integrated_ie_and_trend_solucion(self):
        session = D.Session()
        data = ser(session,INVENTARIO)
        menu = TSUI.Menu(session,lambda *_:data.data)
        _,out = console("10 2 0 _ "+"f "*36+"0 1 Ejercicio 0",menu.run)
        self.assertIn("Solucion 1/",out)
        self.assertIn("MMC",out)
        self.assertIn("Modelo",out)
        self.assertIn("Guardado",out)
        self.assertEqual(session.books[1][0:2],("tendencia","Ejercicio"))


def flatten(rows):
    return (line for row in rows for line in (row if type(row)==tuple else (row,)))


if __name__=="__main__":
    unittest.main()
