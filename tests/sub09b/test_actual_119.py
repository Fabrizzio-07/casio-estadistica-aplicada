"""Independent desktop oracles for the owner's 119-file SUB09B update."""

import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from scipy import stats


SOURCE = Path(__file__).resolve().parents[2] / "src" / "micropython" / "SUB09B_DESARROLLO"
sys.path.insert(0, str(SOURCE))

import CPF09
import SUBFIN
import SUBNCT
import SUBPLAN
import SUB1BREP
import SUB1BUI
import SUBUI


class CurrentNumerical(unittest.TestCase):
    def test_import_origins(self):
        for module in (CPF09, SUBFIN, SUBNCT, SUBPLAN, SUB1BREP, SUB1BUI, SUBUI):
            self.assertEqual(Path(module.__file__).resolve().parent, SOURCE.resolve())

    def test_nct_cdf_and_survival(self):
        for df in (1, 2, 5, 20, 100):
            for ncp in (-4., 0., 3.):
                for x in (-3., 0., 2.):
                    with self.subTest(df=df, ncp=ncp, x=x):
                        self.assertAlmostEqual(SUBNCT.cdf(x, df, ncp),
                                               stats.nct.cdf(x, df, ncp), delta=3e-4)
                        self.assertAlmostEqual(SUBNCT.sf(x, df, ncp),
                                               stats.nct.sf(x, df, ncp), delta=3e-4)

    def test_nct_invalid(self):
        for args in ((0., 0, 1.), (math.nan, 4, 1.), (0., 4, math.inf)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                SUBNCT.cdf(*args)

    def test_student_power_all_tails(self):
        for tail, theta1 in (("left", -0.8), ("right", 0.8), ("two", 0.8)):
            for n in (3, 10, 30):
                with self.subTest(tail=tail, n=n):
                    result = SUBPLAN.student_power(0., theta1, 1.44, n, .05, tail)
                    df = n - 1
                    ncp = theta1 * math.sqrt(n / 1.44)
                    critical = stats.t.ppf(.025 if tail == "two" else .05, df)
                    want = (stats.nct.cdf(critical, df, ncp)
                            if tail in ("left", "two") else 0.)
                    if tail in ("right", "two"):
                        want += stats.nct.sf(-critical, df, ncp)
                    self.assertAlmostEqual(result["power"], want, delta=3e-4)
                    self.assertAlmostEqual(result["beta"], 1 - want, delta=3e-4)

    def test_student_size_is_minimal(self):
        for tail, alternative in (("left", -0.8), ("right", 0.8), ("two", 0.8)):
            with self.subTest(tail=tail):
                result = SUBPLAN.student_size(0., alternative, 1., .05, .2, tail)
                n = result["n"]
                self.assertGreaterEqual(result["power"], .8 - 1e-8)
                if n > 2:
                    self.assertLess(SUBPLAN.student_power(0., alternative, 1., n-1,
                                                           .05, tail)["power"], .8)

    def test_student_finite_design_limits(self):
        result = SUBPLAN.student_power(0., 1., 1., 10, .05, "right", 30)
        want = math.sqrt((30-10)/30/10)
        self.assertAlmostEqual(result["se"], want)
        self.assertIn("APROXIMACION", result["model"])
        with self.assertRaises(ValueError):
            SUBPLAN.student_power(0., 1., 1., 10, .05, "right", 10)

    def test_finite_mean_known_variance(self):
        result = SUBFIN.one_result((10, 2., None, 4.), 30, .05, 0, 0., "right")
        se = math.sqrt(4/10*(30-10)/(30-1))
        self.assertEqual(result["law"], "Normal")
        self.assertAlmostEqual(result["se"], se)
        self.assertAlmostEqual(result["p"], stats.norm.sf(2/se), delta=2e-6)
        self.assertAlmostEqual(result["ci"][0], 2-stats.norm.isf(.05)*se,
                               delta=2e-6)

    def test_finite_mean_estimated_variance(self):
        result = SUBFIN.one_result((10, 2., 4., None), 30, .05, 0, 0., "two")
        se = math.sqrt(4/10*(30-10)/30)
        self.assertEqual(result["law"], "t")
        self.assertEqual(result["df"], 9)
        self.assertAlmostEqual(result["se"], se)
        self.assertAlmostEqual(result["p"], 2*stats.t.sf(abs(2/se), 9),
                               delta=2e-6)

    def test_finite_proportion_and_census(self):
        result = SUBFIN.one_result((30, 100), 200, .05, 1, .5, "two")
        se = math.sqrt(.5*.5/100*(200-100)/199)
        self.assertAlmostEqual(result["se"], se)
        self.assertAlmostEqual(result["p"], 2*stats.norm.sf(abs((.3-.5)/se)),
                               delta=2e-6)
        census = SUBFIN.one_result((10, 1., 4., None), 10, .05, 0)
        self.assertEqual(census["law"], "Censo")
        self.assertIsNone(census["p"])
        self.assertEqual(census["ci"], (1., 1.))

    def test_two_finite_means_welch(self):
        samples = ((12, 3., (4., "N-1")), (17, 2., (9., "N")))
        result = CPF09.analyze(samples, (30, 40), 0., "right", .05)
        first = 4/12*(30-12)/(30-1)
        second = 9/17*(40-17)/40
        se = math.sqrt(first+second)
        df = (first+second)**2/(second**2/(17-1))
        self.assertEqual(result["law"], "t")
        self.assertAlmostEqual(result["se"], se)
        self.assertAlmostEqual(result["df"], df)
        self.assertAlmostEqual(result["p"], stats.t.sf(1/se, df), delta=2e-6)

    def test_two_finite_census_and_invalid(self):
        samples = ((12, 3., (4., "N-1")), (17, 2., (9., "N")))
        result = CPF09.analyze(samples, (12, 17), 0., "two", .05)
        self.assertEqual(result["law"], "Censo")
        self.assertIsNone(result["p"])
        for populations in ((11, 40), (30, 16)):
            with self.subTest(populations=populations), self.assertRaises(ValueError):
                CPF09.analyze(samples, populations, 0., "two", .05)

    def test_two_finite_known_variances_and_interval(self):
        samples = ((10, 3., (4., "N-1")), (12, 2., (9., "N-1")))
        result = CPF09.analyze(samples, (30, 40), 0., "two", .05, interval=True)
        se = math.sqrt(4/10*20/29 + 9/12*28/39)
        critical = stats.norm.isf(.025)
        self.assertEqual(result["law"], "Normal")
        self.assertIsNone(result["p"])
        self.assertAlmostEqual(result["se"], se)
        self.assertAlmostEqual(result["ci"][0], 1-critical*se, delta=2e-6)
        self.assertAlmostEqual(result["ci"][1], 1+critical*se, delta=2e-6)

    def test_two_finite_proportions(self):
        samples = ((100, .4, ()), (100, .5, ()))
        result = CPF09.analyze(samples, (200, 250), 0., "two", .05, prop=True)
        pooled = .45
        se = math.sqrt(pooled*(1-pooled)/100*(100/199 + 150/249))
        self.assertEqual(result["law"], "Normal")
        self.assertAlmostEqual(result["se"], se)
        self.assertAlmostEqual(result["p"], 2*stats.norm.sf(abs(-.1/se)),
                               delta=2e-6)

    def test_invalid_finite_inputs(self):
        for n, population in ((0, 30), (10, 9)):
            with self.subTest(n=n, population=population), self.assertRaises(ValueError):
                SUBFIN.one_result((n, 1., 4., None), population, .05, 0)
        with self.assertRaises(ValueError):
            SUBFIN.one_result((2, 1), 30, .05, 1, .5)
        with self.assertRaises(ValueError):
            SUBPLAN.student_power(0., 1., 0., 10)

    def test_finite_menu_routes_and_restrictions(self):
        with patch.object(SUBUI, "_finite_route") as route:
            SUBUI.one(None, "CPF_FINITO")
            SUBUI.two(None, "CPF_FINITO", True)
            self.assertEqual(route.call_args_list[0].args, (None, 0, False))
            self.assertEqual(route.call_args_list[1].args, (None, 2, True))
        with patch.object(SUBUI, "design", return_value="CPF_FINITO"), \
                patch.object(SUBUI.C, "choose", return_value=6), \
                patch.object(SUBUI, "_finite_route") as route:
            SUBUI.intervals(None)
            route.assert_called_once_with(None, 1, True)
        with self.assertRaisesRegex(ValueError, "CPF no implementada"):
            SUBUI.paired(None, "CPF_FINITO")

    def test_power_report_and_return_without_saving(self):
        result = SUBPLAN.student_power(0., 0.8, 1., 12, .05, "right")
        request = {"type": "power", "title": "Potencia t", "alpha": .05,
                   "trace": (), "hypothesis": "H0"}
        lines = tuple(SUB1BREP.summary(request, result))
        self.assertTrue(any("No centralidad" in line for line in lines))
        self.assertTrue(any("Potencia" in line for line in lines))
        with patch.object(SUB1BREP.V, "menu", return_value="0"), \
                patch.object(SUB1BREP.R, "offer") as save:
            SUB1BREP.view(None, (request, result, ()))
            save.assert_not_called()


if __name__ == "__main__":
    unittest.main()
