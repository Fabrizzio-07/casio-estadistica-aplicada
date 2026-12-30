"""Run every public desktop suite in separate processes and retain all results."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime


ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests" / "sub09b"
FINAL = ROOT / "src" / "micropython" / "FINAL09"
HISTORICAL = ROOT / "src" / "micropython" / "SUB09B"
CURRENT = ROOT / "src" / "micropython" / "SUB09B_DESARROLLO"
SUB_CASES = ("01a", "01b", "02", "03", "04", "05", "06", "07_rc", "08", "09", "09b")


def count(output, pattern):
    matches = re.findall(pattern, output)
    return int(matches[-1]) if matches else 0


def main():
    if sys.version_info[:2] != (3, 11):
        raise SystemExit("Use the isolated CPython 3.11 environment")
    destination = ROOT / "07_Backups" / ("VALIDACION_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    destination.mkdir(parents=True, exist_ok=False)
    jobs = [("PC4", "test_pc4.py", FINAL)]
    for revision in (FINAL, HISTORICAL):
        jobs += [(revision.name, "test_final_rev%02d.py" % number, revision)
                 for number in range(1, 10)]
    jobs += [("SUB09B_HISTORICO", "test_sub_" + case + ".py", HISTORICAL)
             for case in SUB_CASES]
    jobs += [("SUB09B_ACTUAL_119", "test_sub_" + case + ".py", CURRENT)
             for case in SUB_CASES if case != "06"]
    jobs.append(("SUB09B_ACTUAL_119", "test_actual_119.py", CURRENT))
    results = []
    for group, filename, source in jobs:
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["FINAL_PROJECT_ROOT"] = str(ROOT)
        environment["FINAL_TEST_RELEASE"] = str(source)
        environment["SUB_TEST_RELEASE"] = str(source)
        if filename in ("test_final_rev03.py", "test_final_rev04.py"):
            environment["FINAL_TEST_EXAMPLES"] = str(TESTS / "Datos" / ("REV" + filename[-5:-3]))
        else:
            environment.pop("FINAL_TEST_EXAMPLES", None)
        result = subprocess.run([sys.executable, "-B", str(TESTS / filename)],
                                cwd=ROOT, env=environment, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log = destination / (group + "_" + filename + ".log")
        log.write_text(result.stdout, encoding="utf-8")
        record = {"group": group, "suite": filename, "source": str(source.relative_to(ROOT)),
                  "exit": result.returncode,
                  "ran": count(result.stdout, r"Ran (\d+) tests?"),
                  "failures": count(result.stdout, r"failures=(\d+)"),
                  "errors": count(result.stdout, r"errors=(\d+)"),
                  "skipped": count(result.stdout, r"skipped=(\d+)"),
                  "log": str(log.relative_to(ROOT))}
        results.append(record)
        print("%s %s: %d run, %d failed, %d errors, exit %d" %
              (group, filename, record["ran"], record["failures"], record["errors"],
               record["exit"]), flush=True)
    (destination / "resultados.json").write_text(
        json.dumps({"python": sys.version, "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print("Logs: " + str(destination), flush=True)
    print("Total: %d suites; %d tests; %d failures; %d errors; %d skipped" %
          (len(results), sum(row["ran"] for row in results),
           sum(row["failures"] for row in results), sum(row["errors"] for row in results),
           sum(row["skipped"] for row in results)), flush=True)
    return int(any(row["exit"] for row in results))


if __name__ == "__main__":
    raise SystemExit(main())
