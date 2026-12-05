"""Count declared public API names against the host Python 3.12 reference."""
import ast
import argparse
import importlib
import inspect
import sys
from collections import defaultdict
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from pyscratch_compiler import scratch_runtime as runtime
from pyscratch_compiler.python_bytecode import STDLIB, NATIVE_EXPORTS

ROOT = Path(__file__).parent / "pyscratch_compiler" / "stdlib"


def targets(node):
    if isinstance(node, (ast.List, ast.Tuple)):
        return [target for item in node.elts for target in targets(item)]
    return [node]


def assignments(node):
    if isinstance(node, ast.Assign):
        return [target for item in node.targets for target in targets(item)]
    if isinstance(node, ast.AnnAssign):
        return targets(node.target)
    return []


def constructor_members(node):
    receiver = (*node.args.posonlyargs, *node.args.args)[0].arg
    result = set()
    for statement in node.body:
        result.update(target.attr for target in assignments(statement)
                      if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name)
                      and target.value.id == receiver)
        match statement:
            case ast.Expr(value=ast.Call(
                func=ast.Attribute(value=ast.Name(id="object"), attr="__setattr__"),
                args=[ast.Name(id=owner), ast.Constant(value=str(name)), _],
            )) if owner == receiver:
                result.add(name)
    return result


@dataclass(frozen=True)
class Import:
    module: str
    member: str | None = None


class SourceInventory:
    def __init__(self, legacy=False):
        self.legacy = legacy
        self.sources = {path.stem: ast.parse(path.read_text(encoding="utf-8")).body for path in ROOT.glob("*.py")}
        self.sources["builtins"] = [node for part in ("_builtins", "_types", "_formatting", "_codecs", "_file_builtins")
                                    for node in self.sources.get(part, ())]
        self.native_members = defaultdict(set)
        for table in (runtime.METHODS, runtime.PYTHON_METHODS, getattr(runtime, "NATIVE_PROPERTIES", {})):
            for key in table:
                kind, name = key.split(":", 1)
                if kind == "native":
                    kind, name = name.split(".", 1)
                self.native_members[kind].add(name)
        self.native_members["BaseException"].update(self.native_members["exception"], {"args"})
        self.native_members["StopIteration"].add("value")
        self.native_members["SystemExit"].add("code")

    @cache
    def declarations(self, module):
        result = dict.fromkeys(NATIVE_EXPORTS.get(module, {}))
        for node in self.sources.get(module, ()):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                result[node.name] = node
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                if node.value is not None or self.legacy:
                    for target in assignments(node):
                        if isinstance(target, ast.Name):
                            result[target.id] = node.value
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if self.legacy:
                        result[alias.asname or alias.name] = node
                    elif alias.name == "*":
                        for name in self.declarations(node.module):
                            if not name.startswith("_"):
                                result[name] = Import(node.module, name)
                    else:
                        result[alias.asname or alias.name] = Import(node.module, alias.name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    module_name = alias.name if alias.asname else alias.name.split(".")[0]
                    result[alias.asname or module_name] = node if self.legacy else Import(module_name)
        return result

    @cache
    def attached_members(self, module, name):
        members = set()
        for node in self.sources.get(module, ()):
            for target in assignments(node):
                if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == name:
                    members.add(target.attr)
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                call = node.value
                if (isinstance(call.func, ast.Name) and call.args and isinstance(call.args[0], ast.Name)
                        and call.args[0].id == name):
                    if call.func.id == "_enum_base" and isinstance(call.args[1], ast.Name):
                        members.update(self.native_members[call.args[1].id])
                    elif call.func.id == "_mark_namedtuple":
                        members.update(self.native_members["tuple"])
        return members

    def named_members(self, module, name, seen):
        key = (module, name)
        if key in seen:
            return set()
        declarations = self.declarations(module)
        trail = seen | {key}
        if name not in declarations and not self.legacy:
            if module != "builtins":
                return self.named_members("builtins", name, trail)
            result = set(self.native_members[name])
            parent = runtime.EXCEPTIONS.get(name)
            if parent is not None:
                result.update(self.named_members(module, parent, trail))
            return result
        result = self.members(module, declarations.get(name), trail)
        if not self.legacy:
            result.update(self.attached_members(module, name))
        return result

    def namedtuple_members(self, module, node):
        if not isinstance(node.func, ast.Name) or len(node.args) < 2:
            return set()
        factory = self.declarations(module).get(node.func.id)
        if factory != Import("collections", "namedtuple"):
            return set()
        try:
            fields = ast.literal_eval(node.args[1])
        except (TypeError, ValueError):
            return set()
        if isinstance(fields, str):
            fields = fields.replace(",", " ").split()
        return set(fields) | self.native_members["tuple"]

    def members(self, module, node, seen):
        if isinstance(node, ast.Name):
            return self.named_members(module, node.id, seen)
        if not self.legacy:
            if isinstance(node, Import) and node.member is not None:
                return self.named_members(node.module, node.member, seen)
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                imported = self.declarations(module).get(node.value.id)
                if isinstance(imported, Import) and imported.member is None:
                    return self.named_members(imported.module, node.attr, seen)
            if isinstance(node, ast.Call):
                return self.namedtuple_members(module, node)
        if not isinstance(node, ast.ClassDef):
            return set()
        result = set()
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.ClassDef)):
                result.add(item.name)
                if not self.legacy and isinstance(item, ast.FunctionDef) and item.name == "__init__":
                    result.update(constructor_members(item))
            elif self.legacy or getattr(item, "value", None) is not None:
                result.update(target.id for target in assignments(item) if isinstance(target, ast.Name))
        for base in node.bases:
            result.update(self.members(module, base, seen))
        return result


def inventory(module, source):
    reference = importlib.import_module(module)
    declarations = source.declarations(module)

    public = [name for name in getattr(reference, "__all__", [name for name in dir(reference) if not name.startswith("_")])
              if hasattr(reference, name)]
    missing_names = sorted(set(public) - declarations.keys())
    count_members = count_reference_members = 0
    missing_members = {}
    for name in public:
        obj = getattr(reference, name)
        if inspect.isclass(obj) and getattr(obj, "__module__", "") == module:
            expected = {member for member in dir(obj) if not member.startswith("_")}
            present = expected & source.named_members(module, name, set())
            count_members += len(present)
            count_reference_members += len(expected)
            if expected - present:
                missing_members[name] = sorted(expected - present)
    return len(public) - len(missing_names), len(public), count_members, count_reference_members, missing_names, missing_members


def report(legacy=False):
    source = SourceInventory(legacy)
    rows = {module: inventory(module, source) for module in sorted(STDLIB)}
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
        ("This mode reproduces the earlier direct-declaration inventory. It excludes wildcard imports, "
         "constructor fields, imported base classes, and named tuple factories." if legacy else
         "This inventory counts declared names, including source declarations, imports, inherited members, "
         "constructor fields, named tuple fields, and registered runtime members. The reference uses public "
         "module exports and public class members. A declaration can still have behavioral limitations. "
         "Differential tests verify specific behavior in the Scratch VM."),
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", action="store_true", help="use the v0.7.3 counting rules")
    print(report(parser.parse_args().legacy), end="")
