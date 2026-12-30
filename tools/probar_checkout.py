"""Run historical desktop suites against the public SUB09B source layout."""

import os
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests" / "sub09b"
RELEASE = ROOT / "src" / "micropython" / "SUB09B"


def run(args, env):
    result = subprocess.run(args, cwd=ROOT, env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(result.stdout, flush=True)
    if result.returncode:
        raise SystemExit(result.returncode)
    counts = [int(value) for value in re.findall(r"Ran (\d+) tests", result.stdout)]
    if not counts:
        raise RuntimeError("No unittest result found for " + str(args))
    return sum(counts)


def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10 or newer required")
    if not (RELEASE / "FININI.py").is_file():
        raise SystemExit("Missing public SUB09B source tree")
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["FINAL_PROJECT_ROOT"] = str(ROOT)
    env["FINAL_TEST_RELEASE"] = str(RELEASE)
    legacy = run([sys.executable, "-B", str(TESTS / "test_pc4.py")], env)
    for revision in range(1, 10):
        env.pop("FINAL_TEST_EXAMPLES", None)
        if revision in (3, 4):
            env["FINAL_TEST_EXAMPLES"] = str(TESTS / "Datos" / ("REV%02d" % revision))
        legacy += run([sys.executable, "-B", str(TESTS / ("test_final_rev%02d.py" % revision))], env)
    env.pop("FINAL_TEST_EXAMPLES", None)
    sub = run([sys.executable, "-B", "-m", "unittest", "discover", "-s",
               str(TESTS), "-p", "test_sub_*.py", "-q"], env)
    print("Desktop tests: legacy=%d SUB=%d total=%d" % (legacy, sub, legacy + sub))
    if legacy != 201 or sub != 125:
        raise RuntimeError("Suite counts differ from historical 201+125 inventory")


if __name__ == "__main__":
    main()
