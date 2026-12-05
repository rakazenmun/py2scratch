"""Generate smaller Scratch-shareable scripts from the full showcase."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "examples"
tree = ast.parse((ROOT / "showcase.py").read_text())
main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
show = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "show")
imports = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))]
groups = []
current = []
for statement in main.body[2:-1]:
    current.append(statement)
    calls = [node for node in ast.walk(statement) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "show"]
    if calls:
        assert len(calls) == 1
        groups.append((calls[0].args[0].value, current))
        current = []
assert not current and len(groups) == 64
boundaries = (0, 5, 10, 16, 24, 26, 27, 28, 32, 33, 34, 40, 44, 47, 48, 56, 60, 61, 62, 63, 64)
parts = [groups[start:end] for start, end in zip(boundaries, boundaries[1:])]
for index, part in enumerate(parts, 1):
    body = [node for name, statements in part for node in statements]
    referenced = {node.id for statement in body for node in ast.walk(statement) if isinstance(node, ast.Name)}
    required = [node for node in imports if any((alias.asname or alias.name.split('.')[0]) in referenced for alias in node.names)]
    header = ast.parse(f'print("PYTHON TO SCRATCH")\nprint("Showcase part {index} of {len(parts)}: {len(part)} modules")').body
    out = ast.Module(body=required+[show]+header+body+ast.parse(f'print("All {len(part)} demos finished")').body, type_ignores=[])
    source = ast.unparse(ast.fix_missing_locations(out)) + "\n"
    destination = ROOT / f"showcase_part{index}.py"
    if not destination.exists() or destination.read_text() != source:
        destination.write_text(source)
    print(destination.relative_to(ROOT.parent).as_posix())
