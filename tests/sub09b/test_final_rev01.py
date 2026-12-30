import ast
import builtins
from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch


ROOT = Path(os.environ["FINAL_PROJECT_ROOT"]) if "FINAL_PROJECT_ROOT" in os.environ else Path(__file__).resolve().parents[2]
SOURCE = ROOT / "02_Desarrollo/Micropython/03_FINAL"
BASE = ROOT / "06_Salidas/PC4/MicroPython"
RELEASE = Path(os.environ["FINAL_TEST_RELEASE"]) if "FINAL_TEST_RELEASE" in os.environ else None
sys.path[:0] = [str(RELEASE)] if RELEASE else [str(SOURCE), str(BASE)]

import FDATA as D
import FEDIT as E
import FIMPORT as I
import FINUI as UI
import FPROC as P
import FVIEW as V


REG_META = (1, True, ((1, "x", None),))
REG_ROWS = ((-2, -2), (-2, -1), (1, 0), (2, 1), (6, 2))
SER_META = (1, 2, 1, 2024, "trimestre")
SER_ROWS = tuple((i, y, i + 1) for i, y in enumerate((2, 4, 3, 6, 4, 7, 5, 9)))


def console(answers, action, *args):
    output = io.StringIO()
    with redirect_stdout(output), patch("builtins.input", side_effect=iter(answers)):
        result = action(*args)
    return result, output.getvalue()


class FinalRev01(unittest.TestCase):
    def setUp(self):
        self.session = D.Session()

    def test_create_and_confirm(self):
        answers = ["1", "2", "1", "-2", "3", "0", "4", "0", "1"]
        data, output = console(answers, E.create, self.session, "REG")
        self.assertEqual(data, (1, 1, "REG", REG_META, ((1., -2.), (3., 0.))))
        self.assertIn("Fila 2/2 X1", output)

    def test_back_at_start_of_row_and_correct(self):
        draft = [(None, None)] * 2
        _, output = console(["1", "2", "B", "-.5", "3", "C", "0", "4"],
                            E.capture, "REG", ("Y", "X1"), draft, 0, 4)
        self.assertEqual(draft, [(1., -.5), (3., 4.)])
        self.assertEqual(output.count("Fila 1/2 X1"), 2)
        self.assertIn("Antes 2", output)
        self.assertIn("Pagina 1/1", output)

    def test_first_cell_back_and_invalid_number(self):
        draft = [(None,)]
        console(["B", "NaN", "inf", "-12.5"], E.capture, "REG", ("Y",), draft, 0, 1)
        self.assertEqual(draft, [(-12.5,)])

    def test_insert_delete_and_commit(self):
        data = self.session.store("REG", REG_META, ((1, 10), (3, 30)))
        draft = list(data[4])
        updated, _ = console(["2", "1", "2", "2", "20", "2", "2", "3", "1", "4", "0", "1"],
                             E.edit, self.session, "REG", data[3], draft, data)
        self.assertEqual(updated[:2], (1, 2))
        self.assertEqual(updated[4], ((1., 10.), (2., 20.)))
        self.assertEqual(data[4], ((1., 10.), (3., 30.)))

    def test_shift_preserves_keys_in_both_directions(self):
        rows = list(SER_ROWS[:4])
        E.shift(rows, 1, 0, 2)
        self.assertEqual(rows, [(0, 4, 1), (1, 3, 2), (2, 2, 3), (3, 6, 4)])
        E.shift(rows, 1, 2, 0)
        self.assertEqual(rows, list(SER_ROWS[:4]))

    def test_column_and_cell_edits(self):
        current = self.session.store("REG", REG_META, ((1, 10), (3, 30)))
        answers = ["1", "4", "2", "11", "31", "1", "2", "2", "1", "4", "4", "0", "1"]
        changed, _ = console(answers, E.edit, self.session, "REG",
                             current[3], list(current[4]), current)
        self.assertEqual(changed[4], ((1., 11.), (4., 31.)))

    def test_cancel_keeps_committed_rows_and_result(self):
        original = self.session.store("REG", REG_META, REG_ROWS)
        self.session.remember("reg", original, ("old", "detail"))
        draft = list(original[4])
        with self.assertRaises(V.Cancel):
            console(["2", "1", "2", "4", "X"], E.edit, self.session, "REG", original[3], draft, original)
        self.assertIs(self.session.sets[1], original)
        self.assertEqual(self.session.result("reg", original)[0], "old")

    def test_revisions_noop_duplicate_and_invalidation(self):
        data = self.session.store("REG", REG_META, REG_ROWS)
        self.session.remember("reg", data, "result")
        other = self.session.duplicate(data[0])
        self.assertEqual(other[:2], (2, 1))
        self.assertIs(other[4], data[4])
        self.assertIs(self.session.store("REG", REG_META, REG_ROWS, 1), data)
        changed = self.session.store("REG", REG_META, REG_ROWS[:-1], 1)
        self.assertEqual(changed[:2], (1, 2))
        self.assertIsNone(self.session.result("reg", changed))
        self.assertIsNone(self.session.result("reg", data))
        with self.assertRaises(ValueError):
            self.session.remember("reg", data, "stale")
        self.assertEqual(len(other[4]), 5)

    def test_invalid_structures_cannot_commit(self):
        for kind, meta, rows in (
            ("SER", SER_META, (SER_ROWS[0], SER_ROWS[0])),
            ("REG", REG_META, ((1, float("inf")),)),
            ("REG", REG_META, ((1,),)),
            ("REG", (1, False, ()), ((1, 2),)),
            ("EXP", ("A", "Fila"), ((1, 1, 1),)),
            ("EXP", ("A", "Orden"), ((1, 1, 1), (2, 1, 1))),
        ):
            with self.subTest(kind=kind, meta=meta), self.assertRaises(ValueError):
                self.session.store(kind, meta, rows)
        self.assertFalse(self.session.sets)

    def test_originals_and_transform_recipe(self):
        meta = (2, False, ((1, "pot", 2), (2, "mul", 1), (2, "dummy", 1)))
        data = self.session.store("REG", meta, ((1, 2, 1), (2, 3, 2)))
        self.assertEqual(D.reg_columns(data[4], data[3][2]), [[4, 9], [2, 6], [1, 0]])
        self.assertEqual(data[4], ((1., 2., 1.), (2., 3., 2.)))
        with self.assertRaises(ValueError):
            self.session.store("REG", (2, True, ((1, "log", None),)), ((1, -1, 2),), data[0])
        self.assertIs(data, self.session.sets[data[0]])

    def test_reuse_series_in_forecast_and_regression(self):
        data = self.session.store("SER", SER_META, SER_ROWS)
        self.assertIn("Pronostico 6.761905", P.series(data, .05, False, 1, 1)[0])
        self.assertIn("F=", " ".join(P.regression(data, .05)[0]))
        self.assertIs(data, self.session.sets[1])
        self.assertEqual(data[4][7][0], 7)
        with self.assertRaisesRegex(ValueError, "pasos seguidos"):
            P.series(self.session.store("SER", SER_META, SER_ROWS[:3] + SER_ROWS[4:]),
                     .05, False, 1, 1)

    def test_modalities_use_one_capture_and_calculation(self):
        self.session.store("REG", REG_META, REG_ROWS)
        with patch.object(P, "compute", wraps=P.compute) as compute:
            _, output = console(["1", "0", "1", "", "0", "2", "0", "3", "0", "0"],
                                UI.procedure, self.session, "reg")
        self.assertEqual(compute.call_count, 1)
        self.assertIn("F=30", output)
        self.assertIn("MCO por QR", output)
        self.assertIn("Regresion lineal", output)

    def test_theory_without_data_and_catalog(self):
        with patch.object(P, "compute", side_effect=AssertionError("no calculate")):
            _, output = console(["3", "0", "0"], UI.procedure, self.session, "exp")
        self.assertFalse(self.session.sets)
        self.assertIn("Datos de experimento", output)
        self.assertNotIn("ID o 0", output)
        _, catalog = console(["3", "F36", "0", "0", "0", "1"], UI.main)
        self.assertIn("Media y prediccion", catalog)
        self.assertIn("y resultados RAM", catalog)

    def test_view_pagination_both_directions(self):
        _, output = console(["7", "9", "9", "7", "0"], V.view, ["linea %d" % i for i in range(11)])
        self.assertEqual([line for line in output.splitlines() if line.startswith("Pagina")],
                         ["Pagina 1/3", "Pagina 1/3", "Pagina 2/3", "Pagina 3/3", "Pagina 2/3"])

    def test_fd_imports_all_three_schemas_and_makes_independent_rows(self):
        source = Path(__file__).resolve().parent/"Datos/REV01/FDATOS.py"
        if not source.is_file():
            source = SOURCE / "Ejemplos/FDATOS.py"
        module = ModuleType("FDATOS")
        exec(compile(source.read_text(), str(source), "exec"), module.__dict__)
        with patch.dict(sys.modules, {"FDATOS": module}):
            for key, kind in (("1", "REG"), ("2", "SER"), ("3", "EXP")):
                _, output = console([key, "0", "1"], I.load, self.session)
                self.assertIn(kind, output)
        self.assertEqual([self.session.sets[i][2] for i in (1, 2, 3)], ["REG", "SER", "EXP"])
        self.assertIsNot(self.session.sets[2][4][0], module.SER[1][0])

    def test_fd_invalid_missing_and_startup(self):
        module = ModuleType("FDATOS")
        module.VERSION = 1
        module.REG = (REG_META, ((1,),))
        with patch.dict(sys.modules, {"FDATOS": module}):
            self.assertIn("Longitud", console(["1"], I.load, self.session)[1])
            self.assertIn("falta", console(["2"], I.load, self.session)[1])
        with patch.dict(sys.modules, {"FDATOS": None}):
            title = "FINAL REV09 CAND." if RELEASE.name == "FINAL09" else "FB405 SUB REV09"
            self.assertIn(title, console(["0", "1"], UI.main)[1])
            self.assertIn("no disponible", console([], I.load, self.session)[1])
        self.assertFalse(self.session.sets)

    def test_dependency_closure_and_ascii(self):
        pending = ["FININI"]
        done = set()
        while pending:
            name = pending.pop()
            if name in done or name in {"math", "casioplot", "FDATOS"}:
                continue
            path = next((base / (name + ".py") for base in ([RELEASE] if RELEASE else [SOURCE, BASE])
                         if (base / (name + ".py")).is_file()), None)
            self.assertIsNotNone(path, name)
            code = path.read_bytes().decode("ascii")
            self.assertLessEqual(len(name), 8)
            self.assertTrue(all(len(line) <= 255 for line in code.splitlines()))
            if (SOURCE / path.name).is_file():
                self.assertLessEqual(len(code.splitlines()), 300)
            for item in ast.walk(ast.parse(code)):
                if isinstance(item, ast.Import):
                    pending.extend(alias.name for alias in item.names)
                elif isinstance(item, ast.ImportFrom):
                    pending.append(item.module)
            done.add(name)
        self.assertIn("PC4CAL", done)
        self.assertIn("DATOS", done)
        self.assertIn("FTHEORY", done)

    def test_launcher_without_enumerate_or_fd(self):
        allowed = dict(vars(builtins))
        allowed.pop("enumerate")
        answers = iter(["2", "1", "1", "3", "0", "0", "0", "0", "0", "1"])
        allowed["input"] = lambda prompt="": next(answers)
        loaded = {}
        paths = [RELEASE] if RELEASE else [SOURCE, BASE]

        def local_import(name, *args):
            if name == "math":
                return builtins.__import__(name)
            if name in loaded:
                return loaded[name]
            for directory in paths:
                path = directory / (name + ".py")
                if path.is_file() and name != "FDATOS":
                    module = ModuleType(name)
                    loaded[name] = module
                    module.__dict__["__builtins__"] = allowed
                    exec(compile(path.read_text(), str(path), "exec"), module.__dict__)
                    return module
            raise ImportError(name)

        allowed["__import__"] = local_import
        output = io.StringIO()
        with redirect_stdout(output):
            local_import("FININI")
        self.assertIn("OBJETIVO: explicar Y", output.getvalue())
        self.assertNotIn("PC4CAL", loaded)
        self.assertNotIn("FDATOS", loaded)


if __name__ == "__main__":
    unittest.main()
