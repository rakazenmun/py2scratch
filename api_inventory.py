"""Count declared public API names against the host Python 3.12 reference."""
import ast
import importlib
import inspect
import sys
from pathlib import Path

from pyscratch_compiler.python_bytecode import STDLIB, NATIVE_EXPORTS

ROOT = Path(__file__).parent / "pyscratch_compiler" / "stdlib"


def targets(node):
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, (ast.List, ast.Tuple)):
        return [name for item in node.elts for name in targets(item)]
    return []


def inventory(module):
    reference = importlib.import_module(module)
    declarations = dict.fromkeys(NATIVE_EXPORTS.get(module, {}))
    tree = ast.parse((ROOT / (module + ".py")).read_text())
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            declarations[node.name] = node
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                for name in targets(target):
                    declarations[name] = node.value
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                declarations[alias.asname or alias.name.split(".")[0]] = node

    def members(node, seen=None):
        seen = set() if seen is None else seen
        if isinstance(node, ast.Name):
            if node.id in seen:
                return set()
            seen.add(node.id)
            return members(declarations.get(node.id), seen)
        if not isinstance(node, ast.ClassDef):
            return set()
        result = set()
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.ClassDef)):
                result.add(item.name)
            elif isinstance(item, (ast.Assign, ast.AnnAssign)):
                for target in item.targets if isinstance(item, ast.Assign) else [item.target]:
                    result.update(targets(target))
        for base in node.bases:
            result.update(members(base, seen))
        return result

    public = [name for name in getattr(reference, "__all__", [name for name in dir(reference) if not name.startswith("_")])
              if hasattr(reference, name)]
    missing_names = sorted(set(public) - declarations.keys())
    count_members = count_reference_members = 0
    missing_members = {}
    for name in public:
        obj = getattr(reference, name)
        if inspect.isclass(obj) and getattr(obj, "__module__", "") == module:
            expected = {member for member in dir(obj) if not member.startswith("_")}
            present = expected & members(declarations.get(name))
            count_members += len(present)
            count_reference_members += len(expected)
            if expected - present:
                missing_members[name] = sorted(expected - present)
    return len(public) - len(missing_names), len(public), count_members, count_reference_members, missing_names, missing_members


def report():
    rows = {module: inventory(module) for module in sorted(STDLIB)}
    a, b, c, d = [sum(row[index] for row in rows.values()) for index in range(4)]
    lines = [
        "# API coverage",
        "",
        f"Reference implementation is {sys.implementation.name} {sys.version.split()[0]} on {sys.platform}.",
        "",
        f"- Declared module-level names: **{a}/{b} ({a/b:.1%})**.",
        f"- Declared class members: **{c}/{d} ({c/d:.1%})**.",
        f"- Combined declared surface: **{a+c}/{b+d} ({(a+c)/(b+d):.1%})**.",
        "",
        "This static inventory tracks declared or imported names (including stubs), not runtime compatibility. It excludes wildcard imports, constructor attributes, imported base classes, and dynamic factories. Actual behavior is tested separately using differential Scratch VM tests.",
        "",
        "| Module | Top-level names | Class members |",
        "| --- | ---: | ---: |",
    ]
    lines.extend(f"| `{module}` | {row[0]}/{row[1]} | {row[2]}/{row[3]} |" for module, row in rows.items())
    lines.extend(["", "## Reference names not detected by this inventory", ""])
    for module, row in rows.items():
        if row[4] or row[5]:
            lines.append(f"### {module}")
            lines.append("")
            if row[4]:
                lines.append("- Module names: " + ", ".join(f"`{name}`" for name in row[4]) + ".")
            for klass, missing in row[5].items():
                lines.append(f"- `{klass}`: " + ", ".join(missing) + ".")
            lines.append("")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(report(), end="")
