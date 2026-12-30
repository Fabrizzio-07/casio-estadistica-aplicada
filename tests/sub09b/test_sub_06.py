"""Integracion SUB09B: arranque, rutas, instalacion e imports diferidos."""
import ast
import contextlib
import io
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[2] / "src" / "micropython"
ROOT = BASE / "SUB09B"
sys.path.insert(0, str(ROOT))
import FINUI
import SUBRAM
import SUBDATA


def console(keys):
    values = iter(keys)
    output = io.StringIO()
    FINUI._session = None
    FINUI._paused = None
    with patch("builtins.input", lambda prompt="": next(values)), contextlib.redirect_stdout(output):
        runpy.run_path(str(ROOT / "FININI.py"), run_name="__main__")
    return output.getvalue()


class Integration(unittest.TestCase):
    def test_main_routes_and_return(self):
        output = console(("8", "0", "9", "0", "10", "0", "11", "0",
                          "2", "0", "5", "0", "6", "0", "0", "1"))
        for title in ("FB405 SUB REV09", "INFERENCIA SUB", "PLAN Y PEARSON",
                      "PROB Y VECTORES", "PROCEDIMIENTOS"):
            self.assertIn(title, output)
        self.assertIsNone(FINUI._session)

    def test_import_closure_matches_install_folder(self):
        modules = {p.stem: p for p in ROOT.glob("*.py")}
        seen = set()
        queue = ["FININI"]
        external = set()
        while queue:
            name = queue.pop()
            if name in seen:
                continue
            seen.add(name)
            tree = ast.parse(modules[name].read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [alias.name.split(".")[0] for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names = [node.module.split(".")[0]]
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "__import__":
                    self.fail("Import dinamico no resuelto: " + name)
                for child in names:
                    if child in modules:
                        queue.append(child)
                    else:
                        external.add(child)
        self.assertEqual(external, {"math", "casioplot", "FDATOS"})
        installed = {p.stem for p in (ROOT).glob("*.py")}
        self.assertEqual(installed, seen)
        self.assertEqual(len(installed), 114)
        for name in installed:
            self.assertEqual((ROOT / (name + ".py")).read_bytes(), modules[name].read_bytes())
        self.assertEqual(len({name.casefold() for name in installed}), len(installed))
        self.assertTrue(all(len(name) <= 8 and name.isascii() for name in installed))

    def test_no_cpython_only_imports_in_install(self):
        forbidden = {"numpy", "scipy", "statistics", "subprocess", "pathlib", "unittest"}
        for file in (ROOT).glob("*.py"):
            tree = ast.parse(file.read_text(encoding="utf-8"))
            names = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names.update(x.name.split(".")[0] for x in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names.add(node.module.split(".")[0])
            self.assertFalse(names & forbidden, file.name)

    def test_shared_ram_survives_area_changes_and_invalidates(self):
        session = SUBRAM.Session()
        source = SUBDATA.draft("D03", "Bern", "", ((.3,),))
        request = {"target": "d03", "title": "Bern", "origin": "entrada", "source": "U"}
        result = {"kind": "distribution", "family": "Bern", "quick": ("P=.7",)}
        record = session.publish(((source, ()),), request, result)
        key = SUBRAM.save(session, record, "resultado")
        self.assertEqual(key, 1)
        for area in ("1", "2", "3", "1"):
            self.assertIsNotNone(FINUI.area(session, area))
            self.assertIn(key, session.books)
        old = session.sets[1]
        session.replace(old, SUBDATA.draft("D03", "Bern", "", ((.4,),)))
        self.assertNotIn(key, session.books)
        self.assertIsNone(session.sub_last)

    def test_cancel_and_help_do_not_leave_session(self):
        output = console(("10", "1", "1", "muestra", "g", "1", "3", "x",
                          "0", "11", "1", "1", "c", "0", "x", "0", "0", "1"))
        self.assertIn("Ayuda", output)
        self.assertIn("NORMALIDAD Y NP", output)
        self.assertIn("PROB Y VECTORES", output)
        self.assertIsNone(FINUI._session)


if __name__ == "__main__":
    unittest.main(verbosity=2)
