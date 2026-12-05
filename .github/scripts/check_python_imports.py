"""Smoke test: every third-party package the Python code imports still loads.

Finds imports by reading the source (no code is run), skips the standard
library and this project's own modules, then imports each package. It
catches broken installs and packages removed from requirements.txt after a
dependency update; it does not test behavior.

Usage: python check_python_imports.py <dir> [<dir-to-skip> ...]
"""

import ast
import importlib
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
skip = {".venv", "__pycache__", "node_modules", *sys.argv[2:]}

imported, local = set(), set()
for path in root.rglob("*.py"):
    rel = path.relative_to(root)
    if skip & set(rel.parts):
        continue
    local.add(path.stem)
    local.update(rel.parts[:-1])
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])

third_party = sorted(imported - local - set(sys.stdlib_module_names))
failures = []
for name in third_party:
    try:
        importlib.import_module(name)
    except Exception as exc:  # report every failure, not just the first
        failures.append(f"{name}: {type(exc).__name__}: {exc}")

print(f"Checked {len(third_party)} third-party imports: {', '.join(third_party)}")
if failures:
    print("Failed to import:", *failures, sep="\n  ")
    sys.exit(1)
print("All load.")
