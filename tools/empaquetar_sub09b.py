"""Rebuild the verified SUB09B installer from public, byte-preserved sources.

Desktop tool only. It never writes to the historical 06_Salidas package.
"""

import ast
import hashlib
from pathlib import Path
import sys
from zipfile import ZIP_STORED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src" / "micropython" / "SUB09B"
MANIFEST = ROOT / "tools" / "sub09b_instalador.sha256"
OUTPUT = ROOT / "dist" / "SUB_REV_09B_INSTALAR_CASIO.zip"
HISTORICAL_ZIP_SHA256 = "7548355a8276830c96ae0cc8fabb406c3e5c5e7d0e1a3ae4bb1ff475d94f2734"
EXTERNAL = {"math", "casioplot", "FDATOS"}  # FDATOS is an optional user example.


def digest(data):
    return hashlib.sha256(data).hexdigest()


def expected_files():
    result = {}
    for line in MANIFEST.read_text(encoding="ascii").splitlines():
        value, name = line.split(None, 1)
        if len(value) != 64 or name in result or "/" in name or "\\" in name:
            raise ValueError("Manifest invalid: " + line)
        result[name] = value
    if len(result) != 114 or "FININI.py" not in result:
        raise ValueError("Expected exactly 114 installable modules")
    return result


def checked_sources():
    expected = expected_files()
    actual = {path.name: path for path in SOURCE.glob("*.py")}
    if set(actual) != set(expected):
        raise ValueError("Source names differ from verified installer manifest")
    if len({name.casefold() for name in actual}) != 114:
        raise ValueError("Case-insensitive filename collision")
    data = {}
    trees = {}
    for name, path in actual.items():
        stem = path.stem
        if not stem.isascii() or len(stem) > 8:
            raise ValueError("Calculator filename exceeds ASCII 8.3: " + name)
        content = path.read_bytes()
        if digest(content) != expected[name]:
            raise ValueError("Source bytes differ from installer: " + name)
        content.decode("ascii")
        trees[stem] = ast.parse(content, filename=name)
        data[name] = content
    return data, trees


def check_imports(trees):
    pending = ["FININI"]
    reached = set()
    external = set()
    while pending:
        name = pending.pop()
        if name in reached:
            continue
        if name not in trees:
            raise ValueError("Missing local module: " + name)
        reached.add(name)
        for node in ast.walk(trees[name]):
            if isinstance(node, ast.Import):
                names = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module.split(".")[0]]
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "__import__":
                raise ValueError("Dynamic import in " + name)
            else:
                names = []
            for imported in names:
                if imported in trees:
                    pending.append(imported)
                else:
                    external.add(imported)
    if reached != set(trees) or external != EXTERNAL:
        raise ValueError("Import closure mismatch: local=%r external=%r" %
                         (set(trees) - reached, external))


def build():
    data, trees = checked_sources()
    check_imports(trees)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".zip.tmp")
    if temporary.exists():
        raise FileExistsError(temporary)
    try:
        with ZipFile(temporary, "w", compression=ZIP_STORED) as archive:
            for name in sorted(data):
                entry = ZipInfo(name, (2026, 12, 20, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, data[name], compress_type=ZIP_STORED)
        with ZipFile(temporary) as archive:
            if archive.testzip() is not None or archive.namelist() != sorted(data):
                raise ValueError("ZIP integrity or member order failed")
            for name, content in data.items():
                if archive.read(name) != content:
                    raise ValueError("ZIP member differs: " + name)
        output_bytes = temporary.read_bytes()
        if OUTPUT.exists():
            if OUTPUT.read_bytes() != output_bytes:
                raise FileExistsError("Existing build differs; preserve it: " + str(OUTPUT))
        else:
            temporary.replace(OUTPUT)
        checksum = digest(output_bytes)
        print("Modules: 114; ZIP: %s" % OUTPUT)
        print("SHA-256: " + checksum)
        print("Historical ZIP binary match: " + str(checksum == HISTORICAL_ZIP_SHA256))
    finally:
        if temporary.exists():
            temporary.unlink()


if __name__ == "__main__":
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10 or newer required on desktop")
    build()
