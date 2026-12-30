"""Run portable SUB suites against the owner's current 119-file source tree."""

import os
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests" / "sub09b"
SOURCE = ROOT / "src" / "micropython" / "SUB09B_DESARROLLO"
CASES = ("01a", "01b", "02", "03", "04", "05", "07_rc", "08", "09", "09b")


def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10 or newer required")
    if len(list(SOURCE.glob("*.py"))) != 119:
        raise SystemExit("Expected 119 current SUB09B source modules")
    env = os.environ.copy()
    env["SUB_TEST_RELEASE"] = str(SOURCE)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    counts = []
    for case in CASES:
        path = TESTS / ("test_sub_" + case + ".py")
        result = subprocess.run([sys.executable, "-B", str(path)], cwd=ROOT, env=env,
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(path.name + "\n" + result.stdout, flush=True)
        if result.returncode:
            raise SystemExit(result.returncode)
        numbers = re.findall(r"Ran (\d+) tests", result.stdout)
        if not numbers:
            raise RuntimeError("No unittest result from " + path.name)
        counts.append(int(numbers[-1]))
    print("Current 119-file tree: %d test cases completed in 10 suites" % sum(counts))
    print("Historical installer closure test remains in tools/probar_checkout.py")


if __name__ == "__main__":
    main()
