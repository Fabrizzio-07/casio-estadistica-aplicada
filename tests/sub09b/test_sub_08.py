import os
"""Independent numeric checks and voluntary storage through actual entry points."""
import contextlib
import io
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from scipy import stats

ROOT=Path(os.environ.get("SUB_TEST_RELEASE", Path(__file__).resolve().parents[2]/"src/micropython/SUB09B"))
sys.path.insert(0,str(ROOT))
import FVIEW
import FDATA
import FINUI
import SUBRAM
import SUBDATA
import REGRES8
import REGUI8
import EXPAN8
import PEAR8
import MIX8
import MULTI8


def console(keys, function):
    output=io.StringIO()
    with patch("builtins.input",side_effect=keys),contextlib.redirect_stdout(output):
        function()
    return output.getvalue()


class Final08(unittest.TestCase):
    def test_es24_corrected_anova_two_anchors(self):
        values=REGRES8.table(12,2,True,True,{"SCR":329.961,"R2":.526})
        self.assertAlmostEqual(values["SST"],329.961/.526)
        self.assertAlmostEqual(values["F"],(.526/2)/((1-.526)/9))
        second=REGRES8.table(12,5,True,True,{"SST":values["SST"],"SCE":99.126})
        self.assertAlmostEqual(second["MCE"],99.126/6)
        self.assertAlmostEqual(second["F"],(values["SST"]-99.126)/5/(99.126/6))

    def test_regression_uncorrected_and_insufficient(self):
        values=REGRES8.table(12,3,False,False,{"YY":100.,"SCE":40.,"SUMY":20.})
        self.assertAlmostEqual(values["SST"],100.-400/12)
        self.assertAlmostEqual(values["R2"],.60)
        self.assertNotIn("SST",REGRES8.table(12,3,True,True,{"MCE":.4}))
        with self.assertRaisesRegex(ValueError,"Contradiccion"):
            REGRES8.table(12,3,True,True,{"SST":100.,"SCR":60.,"SCE":55.})

    def test_regression_coefficient_unilateral_and_published_t(self):
        mse=99.126/6
        variance=mse*.0003874
        se=variance**.5
        t=(.143686-.02)/se
        for mode,values in (("Var",(variance,)),("MCE",(mse,.0003874)),
                            ("SCE",(99.126,.0003874)),("T",(.143686/se,0.))):
            got=REGRES8.coefficient(.143686,.02,6,mode,values,"right",.05,True)
            self.assertAlmostEqual(got[0],se)
            self.assertAlmostEqual(got[1],t)
            self.assertAlmostEqual(got[2],stats.t.sf(t,6),places=10)
        self.assertIsNone(REGRES8.coefficient(1.,0.,6,"EE",(.5,),"two",.05,False)[2])
        with self.assertRaises(ValueError):
            REGRES8.coefficient(1.,0.,6,"T",(0.,1.),"two",.05,True)

    def test_experimental_anova_mixed_rows_and_validation(self):
        got=EXPAN8.complete(18,("A","B"),{"Agl":2,"ACM":12.,"AF":6.,"Bgl":2,"BF":2.})
        self.assertAlmostEqual(got["ESC"],26.)
        self.assertAlmostEqual(got["SST"],58.)
        with self.assertRaises(ValueError):
            EXPAN8.complete(18,("A","B"),{"Agl":2,"ACM":12.,"ASC":29.})

    def test_pearson_discrete_continuous_and_uncalibrated(self):
        cuts=(0,2,4)
        sample=(23,50,48,39)
        result=PEAR8.assess(sample,"Poi",(3.,),cuts)
        cdf=stats.poisson(3).cdf(cuts)
        exp=tuple(sum(sample)*p for p in (cdf[0],cdf[1]-cdf[0],cdf[2]-cdf[1],1-cdf[2]))
        expected=stats.chisquare(sample,exp)
        self.assertAlmostEqual(result["stat"],expected.statistic,places=9)
        self.assertAlmostEqual(result["p"],expected.pvalue,places=9)
        res=PEAR8.assess((25,50,25),"Normal",(0.,1.),(-1.,1.),estimated=True)
        self.assertIsNone(res["p"])
        self.assertAlmostEqual(res["probabilities"][0],stats.norm.cdf(-1),places=10)
        with self.assertRaises(ValueError):
            PEAR8.probabilities("Poi",(3.,),(.1,2))

    def test_mixture_and_bayes(self):
        probabilities=(stats.expon(scale=2).cdf(1),.5,stats.norm.cdf(1))
        w,terms,total,posterior=MIX8.compose((1,2,6),probabilities)
        self.assertAlmostEqual(total,(probabilities[0]+2*probabilities[1]+6*probabilities[2])/9)
        self.assertAlmostEqual(sum(posterior),1)
        self.assertAlmostEqual(posterior[1],1/(9*total))
        self.assertIsNone(MIX8.compose((1,1),(0,0))[3])

    def test_multinomial_covariance(self):
        values=MULTI8.contrast((40,30,30),(1.,-1.,0.),0.)
        ee=((.4*.6+.3*.7+2*.4*.3)/100)**.5
        self.assertAlmostEqual(values[0],.1)
        self.assertAlmostEqual(values[1],ee)
        self.assertAlmostEqual(values[3],2*stats.norm.sf(.1/ee))
        self.assertIsNone(MULTI8.contrast((4,3,3),(1.,-1.,0.),0.)[3])

    def test_many_calculations_with_full_data_and_results(self):
        session=SUBRAM.Session()
        draft=SUBDATA.draft("mean","Muestra","",((20,102,16),))
        for _ in range(FDATA.MAX_SETS):
            session.commit(draft[2],draft[3],draft[4])
        for i in range(4):
            SUBRAM.save(session,session.calculate(((draft,()),),{"title":"consulta"},{"i":i}),"")
        before=dict(session.sets),dict(session.books),session.next_id,session.next_book
        for i in range(100):
            record=session.calculate(((draft,()),),{"title":"consulta"},{"i":i})
            self.assertEqual(SUBRAM.check(session,record),((draft,()),))
        with self.assertRaisesRegex(ValueError,"Biblioteca llena"):
            SUBRAM.save(session,record,"",True)
        self.assertEqual(before,(session.sets,session.books,session.next_id,session.next_book))
        self.assertIs(session.sub_last,record)

    def test_result_only_and_linked_sources(self):
        session=SUBRAM.Session()
        draft=SUBDATA.draft("D03","Bern","",((.2,),))
        record=session.calculate(((draft,()),),{"title":"Bern"},{"p":.8})
        only=SUBRAM.save(session,record,"probabilidad")
        self.assertFalse(session.sets)
        linked=SUBRAM.save(session,record,"con datos",True)
        self.assertEqual(len(session.sets),1)
        old=session.sets[1]
        session.replace(old,SUBDATA.draft("D03","Bern","",((.4,),)))
        self.assertIn(only,session.books)
        self.assertNotIn(linked,session.books)

    def test_full_library_historical_capture_and_regression(self):
        import FEDIT
        import RGFIT
        session=SUBRAM.Session()
        for _ in range(FDATA.MAX_SETS):
            session.store("REG",(0,True,()),((1.,),(2.,)))
        keys=("3","2","1","4","2","5","3","4","0","1")
        before=dict(session.sets)
        with patch("builtins.input",side_effect=keys),contextlib.redirect_stdout(io.StringIO()), \
             patch.object(FEDIT,"metadata",return_value=(1,True,((1,"x",None),))):
            data=FEDIT.create(session,"REG",True)
            self.assertLess(data[0],0)
            fit=RGFIT.fit(session,data,RGFIT.defaults(data))
        self.assertAlmostEqual(fit["beta"][1],1.5)
        self.assertEqual(before,session.sets)

    def test_menu_option_help_in_combined_label(self):
        out=console(("h2","0","2"),lambda:FVIEW.menu("REGRESION",("1 Ajuste 2 ANOVA",)))
        self.assertIn("Tema: ANOVA",out)
        self.assertNotIn("Opcion: Ajuste",out)

    def test_direct_formula_to_coefficient_and_cancel(self):
        FINUI._session=None
        FINUI._paused=None
        keys=("12","3","8","2","0","1","x","0","0","1")
        out=console(keys,lambda:runpy.run_path(str(ROOT/"FININI.py"),run_name="__main__"))
        self.assertIn("Coeficiente y EE",out)
        self.assertIn("b estimado",out)
        self.assertIsNone(FINUI._session)

    def test_repeated_probability_and_estimation_from_finini_when_full(self):
        FINUI._paused=None
        session=SUBRAM.Session()
        FINUI._session=session
        for i in range(6):
            session.store("REG",(0,True,()),((float(i),),))
        data=dict(session.sets)
        keys=["11"]
        for _ in range(12):
            keys+=["1","1",".3","2","1","1","f","0","0"]
            keys+=["3","1","2","4","2","2","1","0","0"]
        keys+=["0","0","1"]
        out=console(keys,lambda:runpy.run_path(str(ROOT/"FININI.py"),run_name="__main__"))
        self.assertEqual(out.count("CDF P(X<=x) = 1"),12)
        self.assertEqual(out.count("MM=(0.5)"),12)
        self.assertEqual(session.sets,data)
        self.assertFalse(session.books)

    def test_relative_precision_uses_original_scale(self):
        import SUB1BUI
        with patch.object(SUB1BUI,"level",return_value=.05), \
             patch.object(SUB1BUI.C,"choose",return_value=1), \
             patch.object(SUB1BUI,"finite",return_value=None), \
             patch.object(SUB1BUI,"number",side_effect=(5.,20.,4.)), \
             patch.object(SUB1BUI,"preview"):
            _,result,_=SUB1BUI.margin(True)
        self.assertEqual(result["requested"],1.)
        self.assertEqual(result["n"],16)
        self.assertAlmostEqual(result["margin"],stats.norm.isf(.025)*2/4)

    def test_formula_family_consultation_does_not_create_sources(self):
        import SUBFORM
        session=SUBRAM.Session()
        out=console(("4","1","2","0","0","0"),lambda:SUBFORM.menu(session))
        self.assertIn("p_MM=p_MV=xbar",out)
        self.assertFalse(session.sets)
        self.assertFalse(session.books)


if __name__=="__main__":
    unittest.main()
