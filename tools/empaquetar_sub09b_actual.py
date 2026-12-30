"""Build the owner's 119-file SUB09B update without replacing historical ZIPs."""

import ast
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZIP_STORED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src" / "micropython" / "SUB09B_DESARROLLO"
MANIFEST = ROOT / "tools" / "sub09b_actual_119.sha256"
OUTPUT = ROOT / "dist" / "SUB_REV_09B_ACTUAL_119_INSTALAR_CASIO.zip"
UNREACHED = {"PC4DATA", "PC4INI", "PC4PY", "PC4SUP"}
EXTERNAL = {"math", "casioplot", "FDATOS"}


def build():
    records = {}
    for line in MANIFEST.read_text(encoding="ascii").splitlines():
        digest, name = line.split(None, 1)
        if len(digest) != 64 or name in records or "/" in name or "\\" in name:
            raise ValueError("Invalid manifest entry: " + line)
        records[name] = digest
    files = {path.name: path for path in SOURCE.glob("*.py")}
    if len(records) != 119 or set(records) != set(files) or "FININI.py" not in files:
        raise ValueError("Expected exactly the owner's 119 current sources")
    if len({name.casefold() for name in files}) != 119:
        raise ValueError("Case-insensitive name collision")
    data = {}
    trees = {}
    for name, path in files.items():
        if not name.endswith(".py") or not name[:-3].isascii() or len(name[:-3]) > 8:
            raise ValueError("Calculator filename exceeds ASCII 8.3: " + name)
        content = path.read_bytes()
        if sha256(content).hexdigest() != records[name]:
            raise ValueError("Source bytes differ from manifest: " + name)
        trees[name[:-3]] = ast.parse(content.decode("ascii"), filename=name)
        data[name] = content
    reached = set()
    pending = ["FININI"]
    external = set()
    while pending:
        name = pending.pop()
        if name in reached:
            continue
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
            for dependency in names:
                if dependency in trees:
                    pending.append(dependency)
                else:
                    external.add(dependency)
    if set(trees) - reached != UNREACHED or external != EXTERNAL:
        raise ValueError("Import closure differs: unreached=%r external=%r" %
                         (set(trees) - reached, external))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".zip.tmp")
    if temporary.exists():
        raise FileExistsError(temporary)
    try:
        with ZipFile(temporary, "w", compression=ZIP_STORED) as archive:
            for name in sorted(data):
                entry = ZipInfo(name, (2026, 12, 29, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, data[name], compress_type=ZIP_STORED)
        with ZipFile(temporary) as archive:
            if archive.testzip() is not None or archive.namelist() != sorted(data):
                raise ValueError("ZIP integrity or names failed")
            for name, content in data.items():
                if archive.read(name) != content:
                    raise ValueError("ZIP entry differs: " + name)
        output_bytes = temporary.read_bytes()
        if OUTPUT.exists():
            if OUTPUT.read_bytes() != output_bytes:
                raise FileExistsError("Existing build differs: " + str(OUTPUT))
        else:
            temporary.replace(OUTPUT)
        print("Current SUB09B: 119 source files; 115 reached from FININI")
        print("ZIP: %s\nSHA-256: %s" % (OUTPUT, sha256(output_bytes).hexdigest()))
    finally:
        if temporary.exists():
            temporary.unlink()


if __name__ == "__main__":
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10 or newer required on desktop")
    build()
