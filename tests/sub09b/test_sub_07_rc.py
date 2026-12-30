import os
"""Controles focalizados de ayuda, formulario, RAM y captura 07_RC."""
import contextlib
import io
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(os.environ.get("SUB_TEST_RELEASE", Path(__file__).resolve().parents[2]/"src/micropython/SUB09B"))
sys.path.insert(0, str(ROOT))
import FVIEW as V
import SUBCAP
import SUBFORM
import SUBRAM
import SUBDATA
import SUBDUI
import SUB1BUI
import FINUI


class Revision07(unittest.TestCase):
    def test_help_for_menu_option_and_capture_without_data_loss(self):
        out = io.StringIO()
        with patch("builtins.input", side_effect=("h2", "0", "2")), contextlib.redirect_stdout(out):
            self.assertEqual(V.menu("MENU", ("1 GOF", "2 MAS", "0 Volver")), "2")
        self.assertIn("MAS", out.getvalue())
        out = io.StringIO()
        with patch("builtins.input", side_effect=("h", "0", "3")), contextlib.redirect_stdout(out):
            self.assertEqual(SUBCAP.form((("n", "int", 1, 10, "Tamano de muestra"),)), [3])
        self.assertIn("AYUDA", out.getvalue())

    def test_help_paginated_menu_and_form_index(self):
        out = io.StringIO()
        labels = tuple(str(i) + " Opcion" for i in range(1, 10))
        with patch("builtins.input", side_effect=("h8", "0", "f", "8")), contextlib.redirect_stdout(out):
            self.assertEqual(V.menu("LARGO", labels), "8")
        self.assertIn("Opcion: Opcion", out.getvalue())
        self.assertEqual(len(SUBFORM.TOPICS), 14)
        self.assertEqual(len(SUBFORM.CARDS), 14)
        self.assertEqual(len(SUBFORM.ROUTES), 14)
        self.assertTrue(all(SUBFORM.CARDS))

    def test_guide_offers_alternatives(self):
        out = io.StringIO()
        with patch.object(SUBFORM.C, "choose", side_effect=(2, 1)), contextlib.redirect_stdout(out), \
             patch("builtins.input", side_effect=("0",)):
            SUBFORM.guide()
        self.assertIn("Welch", out.getvalue())
        self.assertIn("Mann-Whitney", out.getvalue())

    def test_temporary_calculation_at_six_sets_and_optional_save(self):
        session = SUBRAM.Session()
        for i in range(6):
            session.publish(((SUBDATA.draft("mean", "P", "", ((2, i, 1.),)), ()),),
                            {"title": "dato"}, {"p": i})
        self.assertEqual(len(session.sets), 6)
        data = SUBDATA.draft("D03", "Bern", "", ((.3,),))
        with patch.object(SUBDUI, "view") as shown:
            SUBDUI.publish(session, "Bern CDF", {"quick": ("P=.7",)}, data)
        record = shown.call_args[0][1]
        self.assertEqual(SUBRAM.check(session,record), ((data,()),))
        self.assertEqual(len(session.sets), 6)
        key = SUBRAM.save(session, record, "probabilidad")
        self.assertEqual(key, 1)
        self.assertEqual(session.books[key][2], (0, 0))
        self.assertEqual(len(session.sets), 6)

    def test_bernoulli_successes_summary(self):
        session = SUBRAM.Session()
        values = iter((4, 2))
        with patch.object(SUBDUI.C, "choose", side_effect=(0, 1, 1)), \
             patch.object(SUBDUI.C, "number", side_effect=lambda *a, **k: next(values)), \
             patch.object(SUBDUI, "publish") as published:
            SUBDUI.estimation(session)
        result = published.call_args[0][2]
        self.assertEqual(result["quick"][0], "MM=(0.5)")
        self.assertEqual(result["quick"][1], "MV=(0.5)")

    def test_gof_probabilities_generate_expected(self):
        with patch.object(SUB1BUI, "level", return_value=.05), \
             patch.object(SUB1BUI.C, "choose", side_effect=(3, 0)), \
             patch.object(SUB1BUI, "integer", return_value=3), \
             patch.object(SUB1BUI, "read_counts", return_value=(20, 30, 50)), \
             patch.object(SUB1BUI, "number", side_effect=(.2, .3, .5)), \
             patch.object(SUB1BUI, "preview"), \
             patch.object(V, "report"):
            req, result, _ = SUB1BUI.gof()
        self.assertEqual(result["original"], ((20, 20.), (30, 30.), (50, 50.)))
        self.assertEqual(result["stat"], 0)
        self.assertEqual(result["p"], 1)
        self.assertIn("p_i", req["hypothesis"])

    def test_form_from_finini_without_calculation(self):
        FINUI._session = None
        FINUI._paused = None
        out = io.StringIO()
        with patch("builtins.input", side_effect=("12", "2", "3", "0", "0", "0", "0", "1")), \
             contextlib.redirect_stdout(out):
            runpy.run_path(str(ROOT / "FININI.py"), run_name="__main__")
        self.assertIn("FORMULARIO", out.getvalue())
        self.assertIn("IC media sigma", out.getvalue())
        self.assertIsNone(FINUI._session)

    def test_form_launch_opens_area_without_result(self):
        FINUI._session = None
        FINUI._paused = None
        out = io.StringIO()
        with patch("builtins.input", side_effect=("12", "2", "3", "0", "1", "0", "0", "0", "1")), \
             contextlib.redirect_stdout(out):
            runpy.run_path(str(ROOT / "FININI.py"), run_name="__main__")
        self.assertIn("INFERENCIA SUB", out.getvalue())
        self.assertNotIn("Guardado #", out.getvalue())
        self.assertIsNone(FINUI._session)

    def test_manual_pdf_has_navigation_and_text(self):
        pdf = ROOT.parent / "MANUAL_USUARIO_REV_09.pdf"
        if not pdf.is_file():
            self.skipTest("PDF histórico no incluido en checkout público")
        from pypdf import PdfReader
        reader = PdfReader(str(pdf))
        self.assertGreaterEqual(len(reader.pages), 2)
        self.assertGreaterEqual(len(reader.outline), 8)
        contents = " ".join(page.extract_text() or "" for page in reader.pages)
        self.assertIn("Formulario", contents)
        self.assertIn("SUB09", contents)


if __name__ == "__main__":
    unittest.main(verbosity=2)
