"""Compile Python syntax and lexical bindings into the Scratch runtime's instructions."""

import ast
from dataclasses import dataclass
from pathlib import Path
import tokenize


BINARY = {
    ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.MatMult: "@", ast.Div: "/", ast.FloorDiv: "//",
    ast.Mod: "%", ast.Pow: "**", ast.BitAnd: "&", ast.BitOr: "|", ast.BitXor: "^",
    ast.LShift: "<<", ast.RShift: ">>",
}
COMPARISON = {
    ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">",
    ast.GtE: ">=", ast.Is: "is", ast.IsNot: "is not", ast.In: "in", ast.NotIn: "not in",
}
UNARY = {ast.Not: "not", ast.USub: "-", ast.UAdd: "+", ast.Invert: "~"}
MATH_EXPORTS = ("sqrt", "floor", "ceil", "trunc", "sin", "cos", "tan", "asin", "acos", "atan",
                "atan2", "log", "log2", "log10", "exp", "radians", "degrees", "fabs",
                "isfinite", "isinf", "isnan", "copysign")
STDLIB = frozenset((
    "array", "base64", "binascii", "bisect", "calendar", "codecs", "collections", "colorsys",
    "configparser", "contextlib", "copy", "csv", "datetime", "decimal", "difflib", "fnmatch",
    "fractions", "functools", "getopt", "graphlib", "heapq", "html", "io", "itertools", "json",
    "keyword", "math", "ntpath", "operator", "pathlib", "posixpath", "pprint", "queue", "quopri",
    "random", "re", "shlex", "statistics", "string", "struct", "sys", "textwrap", "types",
    "argparse", "cmath", "copyreg", "dataclasses", "gzip", "inspect", "ipaddress", "logging",
    "reprlib", "stat", "stringprep", "time", "timeit", "token", "tokenize", "typing",
    "unicodedata", "unittest", "uuid", "warnings", "zlib",
))
INTERNAL_MODULES = frozenset(("_vfs", "_errno", "_genericpath", "_enum", "_reflection_members", "_uuid_name"))
STDLIB_DIR = Path(__file__).with_name("stdlib")
NATIVE_EXPORTS = {
    "_vfs": {"_clock": "time.time"},
    "datetime": {"_clock": "time.time"},
    "math": {name: "math." + name for name in MATH_EXPORTS},
    "sys": {"_read_text": "stdin.read", "_read_line": "stdin.readline", "_read_bytes": "stdin.buffer.read",
            "_read_bytes_line": "stdin.buffer.readline", "setrecursionlimit": "sys.setrecursionlimit",
            "getrecursionlimit": "sys.getrecursionlimit", "exit": "sys.exit", "_getframe": "sys._getframe"},
    "random": {"_seed_words": "random.seed_words", "_next_word": "random.next_word",
               "_get_state": "random.get_state", "_set_state": "random.set_state",
               "_entropy_word": "random.entropy_word"},
    "html": {"_entity": "html._entity"},
    "time": {"time": "time.time", "monotonic": "time.monotonic", "perf_counter": "time.monotonic",
             "_sleep": "time.sleep"},
    "unicodedata": {"_property": "unicode.property", "_compose": "unicode.compose", "_version": "unicode.version"},
    "stringprep": {"_mask": "stringprep.mask", "_case_map": "stringprep.case_map"},
}
PRELUDE = """
def _collect_list(source):
    return [value for value in source]

def _collect_tuple(source):
    return tuple(_collect_list(source))

def _collect_set(source):
    return {value for value in source}

def _collect_dict(source):
    result = {}
    for key, value in source:
        result[key] = value
    return result

def _extend_list(target, source):
    for value in source:
        target.append(value)

def _extend_and_return(target, source):
    _extend_list(target, source)
    return target

def any(iterable):
    for item in iterable:
        if item:
            return True
    return False

def all(iterable):
    for item in iterable:
        if not item:
            return False
    return True

def sum(iterable, start=0):
    if isinstance(start, str):
        raise TypeError("sum cannot start from a string")
    for item in iterable:
        start = start + item
    return start

def _enumerate_values(iterator, index):
    for item in iterator:
        yield index, item
        index += 1

def enumerate(iterable, start=0):
    if not isinstance(start, int):
        raise TypeError("enumerate start must be an integer")
    return _enumerate_values(iter(iterable), start)

def _zip_values(iterators, strict):
    if not iterators:
        return
    while True:
        row = []
        for index, iterator in enumerate(iterators):
            try:
                row.append(next(iterator))
            except StopIteration:
                if strict:
                    if row:
                        raise ValueError("zip argument is shorter")
                    for other in iterators[index + 1:]:
                        try:
                            next(other)
                        except StopIteration:
                            continue
                        raise ValueError("zip argument is longer")
                return
        yield tuple(row)

def zip(*iterables, strict=False):
    return _zip_values([iter(value) for value in iterables], strict)

def _map_values(function, rows):
    for row in rows:
        yield function(*row)

def map(function, *iterables):
    if not iterables:
        raise TypeError("map needs at least one iterable")
    return _map_values(function, zip(*iterables))

def _filter_values(function, iterator):
    for value in iterator:
        if (value if function is None else function(value)):
            yield value

def filter(function, iterable):
    return _filter_values(function, iter(iterable))
"""


class CompileError(Exception):
    pass


def read_source(path):
    with tokenize.open(path) as source:
        return source.read()


def string_encoding(value):
    return "".join(f"u{ord(char):07d}" for char in value)


class Bindings(ast.NodeVisitor):
    def __init__(self, body):
        self.local = set()
        self.declared_global = set()
        self.nonlocal_names = set()
        self.generator = False
        self.annotations = False
        for statement in body:
            self.visit(statement)
        self.local.difference_update(self.declared_global, self.nonlocal_names)

    def visit_Name(self, node):
        if isinstance(node.ctx, (ast.Store, ast.Del)):
            self.local.add(node.id)

    def visit_AnnAssign(self, node):
        if node.simple:
            self.annotations = True
        self.generic_visit(node)

    def visit_Global(self, node):
        self.declared_global.update(node.names)

    def visit_Nonlocal(self, node):
        self.nonlocal_names.update(node.names)

    def visit_FunctionDef(self, node):
        self.local.add(node.name)
        for expression in (*node.decorator_list, *node.args.defaults, *node.args.kw_defaults):
            if expression is not None:
                self.visit(expression)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node):
        for expression in (*node.args.defaults, *node.args.kw_defaults):
            if expression is not None:
                self.visit(expression)

    def visit_ClassDef(self, node):
        self.local.add(node.name)
        for expression in (*node.bases, *node.keywords, *node.decorator_list):
            self.visit(expression)

    def visit_ListComp(self, node):
        self.visit(node.generators[0].iter)

    visit_SetComp = visit_DictComp = visit_GeneratorExp = visit_ListComp

    def visit_ExceptHandler(self, node):
        if node.name is not None:
            self.local.add(node.name)
        self.generic_visit(node)

    def visit_MatchAs(self, node):
        if node.name is not None:
            self.local.add(node.name)
        self.generic_visit(node)

    visit_MatchStar = visit_MatchAs

    def visit_MatchMapping(self, node):
        if node.rest is not None:
            self.local.add(node.rest)
        self.generic_visit(node)

    def visit_Import(self, node):
        for alias in node.names:
            self.local.add(alias.asname or alias.name.split(".")[0])

    visit_ImportFrom = visit_Import

    def visit_Yield(self, node):
        self.generator = True
        self.generic_visit(node)

    visit_YieldFrom = visit_Yield


@dataclass
class Scope:
    kind: str
    bindings: Bindings
    parent: "Scope | None" = None

    def address(self, name, store=False):
        if name in self.bindings.declared_global or self.kind == "module":
            return -1
        if name in self.bindings.local:
            return -2 if self.kind == "class" and not store else 0
        if store and name not in self.bindings.nonlocal_names:
            return 0
        parent = self.parent
        depth = 1
        while parent is not None and parent.kind != "module":
            if name in parent.bindings.declared_global:
                break
            if name in parent.bindings.local:
                return depth
            parent = parent.parent
            depth += 1
        return -2 if self.kind == "class" else -1


@dataclass
class Region:
    scope: Scope
    body: list
    filename: str
    entry: int = 0
    parameter_names: tuple = ()
    positional: int = 0
    positional_only: int = 0
    defaults: tuple = ()
    vararg: str | None = None
    varkw: str | None = None
    module_name: str = "__main__"
    name: str = ""
    parent_region: int = 0
    first_line: int = 1
    last_line: int = 0


class BytecodeCompiler:
    def __init__(self, source, path=None, *, stdin=None, files=None):
        self.path = Path(path).resolve() if path is not None else None
        self.project_directory = self.path.parent if self.path else None
        self.source = source
        self.stdin = stdin
        self.files = dict(files or {})
        self.filename = self.path.name if self.path else "<source>"
        self.symbols = {}
        self.constants = []
        self.constant_ids = {}
        self.characters = dict.fromkeys("0123456789-.+einfnaTrueFlsNo ()[]{},:'\"\\\n\t\r")
        self.characters.update(dict.fromkeys(chr(code) for code in range(32, 127)))
        self.code = []
        self.regions = []
        self.module_regions = []
        self.module_sources = []
        self.module_ids = {}
        self.module_packages = set()
        self.bundled_modules = {}
        self.postponed_annotations = set()
        self.call_keywords = []
        self.temp_index = 0
        self.loops = []
        self.depth = 0

    def fail(self, node, message):
        raise CompileError(f"{self.filename}:{getattr(node, 'lineno', 1)}: {message}")

    def parse(self, source, filename):
        # CPython checks placement of return, break, globals and nonlocals without executing the input.
        compile(source, filename, "exec", dont_inherit=True)
        return ast.parse(source, filename=filename)

    def symbol(self, name):
        return self.symbols.setdefault(name, len(self.symbols) + 1)

    def constant(self, value):
        key = (type(value), value)
        if key in self.constant_ids:
            return self.constant_ids[key]
        if value is None:
            entry = ("none", 0, "", 0)
        elif type(value) is bool:
            entry = ("bool", int(value), "", 0)
        elif type(value) is int:
            wide = abs(value) > 2**53 - 1
            if wide:
                try:
                    decimal = str(value)
                except ValueError as exc:
                    raise CompileError(f"{self.filename}: integer literal is too large to convert to decimal") from exc
                entry = ("int", decimal, 1, 0)
            else:
                entry = ("int", value, 0, 0)
        elif type(value) is float:
            payload = value
            if abs(value) == float("inf"):
                payload = "-Infinity" if value < 0 else "Infinity"
            entry = ("float", payload, "", 0)
        elif isinstance(value, str):
            if "\b" in value:
                raise CompileError(f"{self.filename}: Scratch removes backspace from saved project strings")
            if any(0xD800 <= ord(char) <= 0xDFFF for char in value):
                raise CompileError(f"{self.filename}: isolated Unicode surrogates are unsupported")
            self.characters.update(dict.fromkeys(value))
            entry = ("str", value, string_encoding(value), len(value))
        elif isinstance(value, bytes):
            entry = ("bytes", "".join(f"{byte:03d}" for byte in value), 0, len(value))
        else:
            raise CompileError(f"{self.filename}: unsupported literal type {type(value).__name__}")
        self.constants.append(entry)
        self.constant_ids[key] = len(self.constants)
        return len(self.constants)

    def emit(self, op, a=0, b=0, c=0, *, node=None):
        self.code.append([op, a, b, c, getattr(node, "lineno", 0)])
        return len(self.code)

    def location(self):
        return len(self.code) + 1

    def patch(self, instruction, target):
        self.code[instruction - 1][1] = target

    def temporary(self):
        self.temp_index += 1
        name = f"$temp{self.temp_index}"
        self.scope.bindings.local.add(name)
        return name

    def name(self, op, name, node=None):
        self.emit(op, self.symbol(name), self.scope.address(name, store=op != "LOAD"), node=node)

    def register_module(self, name, source, filename, *, package=False):
        body = self.parse(source, filename).body
        if any(isinstance(node, ast.ImportFrom) and node.module == "__future__"
               and any(alias.name == "annotations" for alias in node.names) for node in body):
            self.postponed_annotations.add(name)
        scope = Scope("module", Bindings(body))
        self.regions.append(Region(scope, body, filename, module_name=name, name="<module>",
                                   last_line=len(source.splitlines())))
        self.module_regions.append((name, len(self.regions)))
        self.module_sources.append(source if not filename.startswith("<bundled ") else None)
        module_id = len(self.module_regions)
        self.module_ids[name] = module_id
        if package:
            self.module_packages.add(name)
        return module_id

    def module_file(self, name):
        if not self.project_directory or not all(part.isidentifier() for part in name.split(".")):
            return None
        local = self.project_directory.joinpath(*name.split("."))
        for candidate in (local / "__init__.py", local.with_suffix(".py")):
            if candidate.resolve().is_relative_to(self.project_directory) and candidate.is_file():
                return candidate
        return None

    def resolve_module(self, node, name, *, required=True):
        if name in self.module_ids:
            return self.module_ids[name]
        module = None if name == "sys" else self.module_file(name)
        if module is None:
            if name in STDLIB or name in INTERNAL_MODULES:
                source = read_source(STDLIB_DIR / (name + ".py"))
                if name == "_vfs" and self.files:
                    source += "\n_seed_files(" + repr(list(self.files.items())) + ")\n"
                module_id = self.register_module(name, source, f"<bundled {name}>")
                self.bundled_modules[name] = module_id
                return module_id
            if required:
                self.fail(node, f"module {name!r} is unavailable in Scratch and has no local source")
            return 0
        if "." in name:
            parent = name.rsplit(".", 1)[0]
            self.resolve_module(node, parent)
            if parent not in self.module_packages:
                self.fail(node, f"{parent!r} is not a package")
        return self.register_module(name, read_source(module),
                                    module.relative_to(self.project_directory).as_posix(),
                                    package=module.name == "__init__.py")

    def import_module(self, name, node):
        self.resolve_module(node, name)
        parts = name.split(".")
        for length in range(1, len(parts) + 1):
            part = ".".join(parts[:length])
            self.emit("IMPORT", self.module_ids[part], node=node)
            if length < len(parts):
                self.emit("DROP")

    def imported_name(self, node):
        if node.level == 0:
            return node.module
        name = self.module_name
        package = name if name in self.module_packages else name.rpartition(".")[0]
        parts = package.split(".") if package else []
        if len(parts) < node.level:
            self.fail(node, "relative import is outside the bundled package")
        parts = parts[:len(parts) - node.level + 1]
        if node.module:
            parts.append(node.module)
        return ".".join(parts)

    def register_function(self, node, body, label):
        args = node.args
        if getattr(node, "type_params", []):
            self.fail(node, "type parameter syntax is unsupported")
        all_args = (*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg)
        positional_count = len(args.posonlyargs) + len(args.args)
        parameters = tuple(arg.arg for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs))
        defaults = tuple(range(positional_count - len(args.defaults), positional_count))
        defaults += tuple(positional_count + index for index, val in enumerate(args.kw_defaults) if val is not None)
        for expression in (*args.defaults, *(val for val in args.kw_defaults if val is not None)):
            self.expression(expression)
        bindings = Bindings(body)
        bindings.local.update(arg.arg for arg in all_args if arg is not None)
        parent = self.scope.parent if self.scope.kind == "class" else self.scope
        scope = Scope("function", bindings, parent)
        self.regions.append(Region(scope, body, self.filename, parameter_names=parameters,
                                   positional=positional_count, positional_only=len(args.posonlyargs),
                                   defaults=defaults, vararg=args.vararg.arg if args.vararg else None,
                                   varkw=args.kwarg.arg if args.kwarg else None, module_name=self.module_name, name=label,
                                   parent_region=self.region_index if self.scope.kind != "module" else 0,
                                   first_line=min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", ())]),
                                   last_line=node.end_lineno))
        self.emit("MAKE_FUNCTION", len(self.regions), len(defaults), self.symbol(label), node=node)
        annotations = [(arg.arg, arg.annotation) for arg in all_args if arg is not None and arg.annotation is not None]
        if getattr(node, "returns", None) is not None:
            annotations.append(("return", node.returns))
        if annotations:
            self.emit("DUP")
            self.emit("BUILD_SEQUENCE", 0, "dict")
            for name, expression in annotations:
                self.emit("DUP")
                self.emit("CONST", self.constant(name))
                self.annotation(expression)
                self.emit("SET_ITEM", node=node)
            self.emit("SET_ATTR", self.symbol("__annotations__"), node=node)

    def annotation(self, node):
        if self.module_name in self.postponed_annotations:
            self.emit("CONST", self.constant(ast.unparse(node)), node=node)
        else:
            self.expression(node)

    def call(self, args, keywords, node):
        if any(isinstance(arg, ast.Starred) for arg in args) or any(kw.arg is None for kw in keywords):
            self.packed_call(args, keywords, node)
            return
        for arg in args:
            self.expression(arg)
        start = len(self.call_keywords) + 1
        for keyword in keywords:
            self.call_keywords.append(self.symbol(keyword.arg))
        for keyword in keywords:
            self.expression(keyword.value)
        self.emit("CALL", len(args), len(keywords), start, node=node)

    def packed_call(self, args, keywords, node):
        positional = self.temporary()
        self.emit("BUILD_SEQUENCE", 0, "list")
        self.name("STORE", positional)
        for arg in args:
            if isinstance(arg, ast.Starred):
                iterator, value = self.temporary(), self.temporary()
                self.expression(arg.value)
                self.emit("ITER", node=arg)
                self.name("STORE", iterator)
                start = self.location()
                self.name("LOAD", iterator)
                end = self.emit("ITER_NEXT", node=arg)
                self.name("STORE", value)
                self.name("LOAD", positional)
                self.name("LOAD", value)
                self.emit("APPEND_ARG")
                self.emit("JUMP", start)
                self.patch(end, self.location())
            else:
                self.name("LOAD", positional)
                self.expression(arg)
                self.emit("APPEND_ARG")
        self.name("LOAD", positional)
        self.emit("BUILD_SEQUENCE", 0, "dict")
        for keyword in keywords:
            self.emit("DUP")
            if keyword.arg is None:
                self.expression(keyword.value)
                self.emit("MERGE_KW", node=keyword)
            else:
                self.emit("CONST", self.constant(keyword.arg))
                self.expression(keyword.value)
                self.emit("SET_KW", node=keyword)
        self.emit("CALL_PACKED", node=node)

    def expression(self, node):
        if isinstance(node, ast.Constant) and node.value is Ellipsis:
            self.name("LOAD", "Ellipsis", node)
        elif isinstance(node, ast.Constant):
            if isinstance(node.value, complex):
                self.name("LOAD", "$complex_literal", node)
                self.emit("CONST", self.constant(node.value.real), node=node)
                self.emit("CONST", self.constant(node.value.imag), node=node)
                self.emit("CALL", 2, node=node)
            else:
                self.emit("CONST", self.constant(node.value), node=node)
        elif isinstance(node, ast.Name):
            if node.id == "__class__" and self.scope.kind == "function" and self.scope.address(node.id) == -1:
                self.emit("LOAD_CLASS", self.symbol(node.id), node=node)
            else:
                self.name("LOAD", node.id, node)
        elif isinstance(node, ast.BinOp) and type(node.op) in BINARY:
            self.expression(node.left)
            self.expression(node.right)
            self.emit("BINARY", BINARY[type(node.op)], node=node)
        elif isinstance(node, ast.UnaryOp) and type(node.op) in UNARY:
            self.expression(node.operand)
            self.emit("UNARY", UNARY[type(node.op)], node=node)
        elif isinstance(node, ast.Compare):
            self.expression(node.left)
            exits = []
            for index, (operation, right) in enumerate(zip(node.ops, node.comparators, strict=True)):
                self.expression(right)
                if index < len(node.ops) - 1:
                    temp = self.temporary()
                    self.emit("DUP")
                    self.name("STORE", temp)
                self.emit("COMPARE", COMPARISON[type(operation)], node=node)
                if index < len(node.ops) - 1:
                    self.emit("DUP")
                    exits.append(self.emit("JUMP_FALSE"))
                    self.emit("DROP")
                    self.name("LOAD", temp)
            for exit_jump in exits:
                self.patch(exit_jump, self.location())
        elif isinstance(node, ast.BoolOp):
            exits = []
            jump = "JUMP_FALSE" if isinstance(node.op, ast.And) else "JUMP_TRUE"
            for value in node.values[:-1]:
                self.expression(value)
                self.emit("DUP")
                exits.append(self.emit(jump))
                self.emit("DROP")
            self.expression(node.values[-1])
            for exit_jump in exits:
                self.patch(exit_jump, self.location())
        elif isinstance(node, ast.IfExp):
            self.expression(node.test)
            alternate = self.emit("JUMP_FALSE")
            self.expression(node.body)
            exit_jump = self.emit("JUMP")
            self.patch(alternate, self.location())
            self.expression(node.orelse)
            self.patch(exit_jump, self.location())
        elif isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            for value in node.elts:
                self.expression(value)
            self.emit("BUILD_SEQUENCE", len(node.elts), type(node).__name__.lower(), node=node)
        elif isinstance(node, ast.Dict):
            self.emit("BUILD_SEQUENCE", 0, "dict", node=node)
            for key, value in zip(node.keys, node.values, strict=True):
                if key is None:
                    self.fail(node, "dictionary unpacking is unsupported")
                self.emit("DUP")
                self.expression(key)
                self.expression(value)
                self.emit("SET_ITEM", node=node)
        elif isinstance(node, ast.Subscript):
            self.expression(node.value)
            self.expression(node.slice)
            self.emit("GET_ITEM", node=node)
        elif isinstance(node, ast.Slice):
            for part in (node.lower, node.upper, node.step):
                if part is None:
                    self.emit("CONST", self.constant(None))
                else:
                    self.expression(part)
            self.emit("SLICE", node=node)
        elif isinstance(node, ast.Attribute):
            self.expression(node.value)
            self.emit("GET_ATTR", self.symbol(node.attr), node=node)
        elif isinstance(node, ast.Call):
            self.expression(node.func)
            self.call(node.args, node.keywords, node)
        elif isinstance(node, ast.NamedExpr):
            self.expression(node.value)
            self.emit("DUP")
            self.name("STORE", node.target.id, node)
        elif isinstance(node, ast.JoinedStr):
            self.emit("CONST", self.constant(""))
            for value in node.values:
                self.expression(value)
                self.emit("BINARY", "+", node=value)
        elif isinstance(node, ast.FormattedValue):
            if node.conversion not in {-1, ord("s"), ord("r"), ord("a")}:
                self.fail(node, "invalid f-string conversion")
            self.expression(node.value)
            if node.format_spec is not None:
                self.expression(node.format_spec)
            else:
                self.emit("CONST", self.constant(""))
            self.emit("FORMAT", node.conversion, node=node)
        elif isinstance(node, ast.Lambda):
            self.register_function(node, [ast.copy_location(ast.Return(node.body), node)], "<lambda>")
        elif isinstance(node, ast.Yield):
            if node.value is None:
                self.emit("CONST", self.constant(None))
            else:
                self.expression(node.value)
            self.emit("YIELD", node=node)
        elif isinstance(node, ast.YieldFrom):
            self.expression(node.value)
            self.emit("ITER", node=node)
            self.emit("YIELD_FROM", node=node)
        elif isinstance(node, (ast.ListComp, ast.DictComp, ast.SetComp, ast.GeneratorExp)):
            self.comprehension(node)
        else:
            self.fail(node, f"unsupported expression {type(node).__name__}")

    def comprehension(self, node):
        if any(gen.is_async for gen in node.generators):
            self.fail(node, "async comprehensions are unsupported")
        if any(isinstance(child, ast.NamedExpr) for child in ast.walk(node)):
            self.fail(node, "assignment expressions inside comprehensions are unsupported")
        # The outer iterable is evaluated in the surrounding scope before entering the comprehension.
        iterable, result = self.temporary(), self.temporary()
        first_iter = ast.Name(iterable, ast.Load())
        output = ast.Name(result, ast.Load())
        if isinstance(node, ast.GeneratorExp):
            initial = []
            action = ast.Expr(ast.Yield(node.elt))
            finish = []
        else:
            if isinstance(node, ast.DictComp):
                collection = ast.Dict([], [])
                key = self.temporary()
                action = [
                    ast.Assign([ast.Name(key, ast.Store())], node.key),
                    ast.Assign([ast.Subscript(output, ast.Name(key, ast.Load()), ast.Store())], node.value),
                ]
            else:
                collection = ast.List([], []) if isinstance(node, ast.ListComp) else ast.Set([])
                method = "append" if isinstance(node, ast.ListComp) else "add"
                action = [ast.Expr(ast.Call(ast.Attribute(output, method, ast.Load()), [node.elt], []))]
            initial = [ast.Assign([ast.Name(result, ast.Store())], collection)]
            finish = [ast.Return(output)]
        body = [action] if isinstance(action, ast.AST) else action
        for index, gen in reversed(list(enumerate(node.generators))):
            for test in reversed(gen.ifs):
                body = [ast.If(test, body, [])]
            body = [ast.For(gen.target, first_iter if index == 0 else gen.iter, body, [])]
        args = ast.arguments(posonlyargs=[], args=[ast.arg(iterable)], kwonlyargs=[], kw_defaults=[], defaults=[])
        wrapper = ast.copy_location(ast.Lambda(args, ast.Constant(None)), node)
        self.register_function(wrapper, initial + body + finish, "<comprehension>")
        self.expression(node.generators[0].iter)
        self.emit("ITER", node=node)
        self.emit("CALL", 1, node=node)

    def store(self, target):
        if isinstance(target, ast.Name):
            self.name("STORE", target.id, target)
        elif isinstance(target, ast.Attribute):
            self.expression(target.value)
            self.emit("SWAP")
            self.emit("SET_ATTR", self.symbol(target.attr), node=target)
        elif isinstance(target, ast.Subscript):
            self.expression(target.value)
            self.expression(target.slice)
            self.emit("ROTATE")
            self.emit("SET_ITEM", node=target)
        elif isinstance(target, (ast.Tuple, ast.List)):
            self.emit("UNPACK", len(target.elts), node=target)
            for item in target.elts:
                self.store(item)
        else:
            self.fail(target, f"unsupported assignment target {type(target).__name__}")

    def augmented(self, node):
        target = node.target
        if isinstance(target, ast.Name):
            self.name("LOAD", target.id, node)
        elif isinstance(target, ast.Attribute):
            self.expression(target.value)
            self.emit("DUP")
            self.emit("GET_ATTR", self.symbol(target.attr), node=node)
        elif isinstance(target, ast.Subscript):
            owner, key = self.temporary(), self.temporary()
            self.expression(target.value)
            self.name("STORE", owner)
            self.expression(target.slice)
            self.name("STORE", key)
            self.name("LOAD", owner)
            self.name("LOAD", key)
            self.name("LOAD", owner)
            self.name("LOAD", key)
            self.emit("GET_ITEM", node=node)
        else:
            self.fail(node, "unsupported augmented assignment target")
        self.expression(node.value)
        self.emit("INPLACE", BINARY[type(node.op)], node=node)
        if isinstance(target, ast.Name):
            self.name("STORE", target.id, node)
        elif isinstance(target, ast.Attribute):
            self.emit("SET_ATTR", self.symbol(target.attr), node=node)
        else:
            self.emit("SET_ITEM", node=node)

    def suite(self, body):
        for node in body:
            self.statement(node)

    def loop(self, node):
        iterator = None
        if isinstance(node, ast.For):
            iterator = self.temporary()
            self.expression(node.iter)
            self.emit("ITER", node=node)
            self.name("STORE", iterator)
        start = self.location()
        loop = (start, self.depth, [])
        if iterator is not None:
            self.name("LOAD", iterator)
            exit_jump = self.emit("ITER_NEXT", node=node)
            self.store(node.target)
        else:
            self.expression(node.test)
            exit_jump = self.emit("JUMP_FALSE", node=node)
        self.loops.append(loop)
        self.suite(node.body)
        self.loops.pop()
        self.emit("JUMP", start)
        self.patch(exit_jump, self.location())
        self.suite(node.orelse)
        for jump in loop[2]:
            self.patch(jump, self.location())

    def try_statement(self, node):
        before_finally = self.depth
        if node.finalbody:
            finally_jump = self.emit("HANDLER", 0, "finally", node=node)
            self.depth += 1
        if node.handlers:
            handler_jump = self.emit("HANDLER", 0, "except", node=node)
            self.depth += 1
        self.suite(node.body)
        if node.handlers:
            self.emit("END_HANDLER")
            self.depth -= 1
        self.suite(node.orelse)
        no_exception = self.emit("JUMP") if node.handlers else None
        if node.handlers:
            self.patch(handler_jump, self.location())
            self.depth += 1
            exits = []
            for handler in node.handlers:
                if handler.type is not None:
                    self.expression(handler.type)
                    self.emit("MATCH_EXCEPTION", node=handler)
                    skip = self.emit("JUMP_FALSE")
                else:
                    skip = None
                if handler.name:
                    self.emit("BIND_EXCEPTION", self.symbol(handler.name),
                              self.scope.address(handler.name, store=True), node=handler)
                self.suite(handler.body)
                self.emit("END_EXCEPT")
                exits.append(self.emit("JUMP"))
                if skip is not None:
                    self.patch(skip, self.location())
            self.emit("RERAISE")
            for jump in (*exits, no_exception):
                self.patch(jump, self.location())
            self.depth -= 1
        if node.finalbody:
            after = self.emit("UNWIND_JUMP", 0, before_finally)
            self.patch(finally_jump, self.location())
            self.suite(node.finalbody)
            self.emit("END_FINALLY")
            self.depth -= 1
            self.patch(after, self.location())

    def with_items(self, items, body, node):
        if not items:
            self.suite(body)
            return
        item = items[0]
        manager, enter, exit_method, value = (self.temporary() for _ in range(4))
        self.expression(item.context_expr)
        self.name("STORE", manager)
        for method, slot in (("__enter__", enter), ("__exit__", exit_method)):
            self.name("LOAD", manager)
            self.emit("GET_SPECIAL", self.symbol(method), node=node)
            self.name("STORE", slot)
        self.name("LOAD", enter)
        self.emit("CALL", 0, node=node)
        self.name("STORE", value)
        handler = self.emit("HANDLER", 0, "with", node=node)
        self.depth += 1
        if item.optional_vars is not None:
            self.name("LOAD", value)
            self.store(item.optional_vars)
        self.with_items(items[1:], body, node)
        after = self.emit("UNWIND_JUMP", 0, self.depth - 1)
        self.patch(handler, self.location())
        self.name("LOAD", exit_method)
        self.emit("WITH_ARGS", node=node)
        self.emit("CALL", 3, node=node)
        self.emit("END_WITH", node=node)
        self.depth -= 1
        self.patch(after, self.location())

    def match_statement(self, node):
        subject = self.temporary()
        self.expression(node.subject)
        self.name("STORE", subject)
        exits = []
        for case in node.cases:
            captures = {}
            failures = []
            self.pattern(case.pattern, subject, captures, failures)
            for name, captured in captures.items():
                self.name("LOAD", captured)
                self.name("STORE", name)
            if case.guard is not None:
                self.expression(case.guard)
                failures.append(self.emit("JUMP_FALSE", node=case.guard))
            self.suite(case.body)
            exits.append(self.emit("JUMP"))
            for jump in failures:
                self.patch(jump, self.location())
        for jump in exits:
            self.patch(jump, self.location())

    def capture(self, captures, name, value):
        if name is not None:
            if name not in captures:
                captures[name] = self.temporary()
            self.name("LOAD", value)
            self.name("STORE", captures[name])

    def pattern(self, node, subject, captures, failures):
        if isinstance(node, (ast.MatchSingleton, ast.MatchValue)):
            self.name("LOAD", subject)
            if isinstance(node, ast.MatchSingleton):
                self.emit("CONST", self.constant(node.value))
                self.emit("COMPARE", "is", node=node)
            else:
                self.expression(node.value)
                self.emit("COMPARE", "==", node=node)
            failures.append(self.emit("JUMP_FALSE"))
        elif isinstance(node, ast.MatchAs):
            if node.pattern is not None:
                self.pattern(node.pattern, subject, captures, failures)
            self.capture(captures, node.name, subject)
        elif isinstance(node, ast.MatchOr):
            exits = []
            for choice in node.patterns[:-1]:
                alternatives = []
                self.pattern(choice, subject, captures, alternatives)
                exits.append(self.emit("JUMP"))
                for jump in alternatives:
                    self.patch(jump, self.location())
            self.pattern(node.patterns[-1], subject, captures, failures)
            for jump in exits:
                self.patch(jump, self.location())
        elif isinstance(node, ast.MatchSequence):
            star = next((i for i, item in enumerate(node.patterns) if isinstance(item, ast.MatchStar)), None)
            count = len(node.patterns) - int(star is not None)
            self.name("LOAD", subject)
            self.emit("TEST_SEQUENCE", count, int(star is not None), node=node)
            failures.append(self.emit("JUMP_FALSE"))
            for index, child in enumerate(node.patterns):
                if isinstance(child, ast.MatchStar):
                    if child.name is not None:
                        extracted = self.temporary()
                        self.name("LOAD", subject)
                        self.emit("MATCH_SLICE", index, len(node.patterns) - index - 1, node=child)
                        self.name("STORE", extracted)
                        self.capture(captures, child.name, extracted)
                    continue
                offset = index if star is None or index < star else index - len(node.patterns)
                self.name("LOAD", subject)
                self.emit("CONST", self.constant(offset))
                self.emit("GET_ITEM", node=child)
                extracted = self.temporary()
                self.name("STORE", extracted)
                self.pattern(child, extracted, captures, failures)
        elif isinstance(node, ast.MatchMapping):
            self.match_mapping(node, subject, captures, failures)
        elif isinstance(node, ast.MatchClass):
            candidate = self.temporary()
            self.expression(node.cls)
            self.name("STORE", candidate)
            self.name("LOAD", subject)
            self.name("LOAD", candidate)
            self.emit("TEST_INSTANCE", node=node)
            failures.append(self.emit("JUMP_FALSE"))
            for index, child in enumerate(node.patterns):
                self.name("LOAD", subject)
                self.name("LOAD", candidate)
                failures.append(self.emit("MATCH_POSITION", 0, index, node=child))
                extracted = self.temporary()
                self.name("STORE", extracted)
                self.pattern(child, extracted, captures, failures)
            for name, child in zip(node.kwd_attrs, node.kwd_patterns, strict=True):
                self.name("LOAD", subject)
                failures.append(self.emit("MATCH_ATTR", 0, self.symbol(name), node=child))
                extracted = self.temporary()
                self.name("STORE", extracted)
                self.pattern(child, extracted, captures, failures)
        else:
            self.fail(node, f"unsupported pattern {type(node).__name__}")

    def match_mapping(self, node, subject, captures, failures):
        self.name("LOAD", subject)
        self.emit("TEST_MAPPING")
        failures.append(self.emit("JUMP_FALSE"))
        matched = self.temporary()
        self.emit("BUILD_SEQUENCE", 0, "dict")
        self.name("STORE", matched)
        keys = []
        for key, child in zip(node.keys, node.patterns, strict=True):
            temporary = self.temporary()
            keys.append(temporary)
            self.expression(key)
            self.name("STORE", temporary)
            self.name("LOAD", matched)
            self.name("LOAD", temporary)
            self.emit("CONST", self.constant(None))
            self.emit("SET_PATTERN_KEY", node=node)
            self.name("LOAD", temporary)
            self.name("LOAD", subject)
            self.emit("COMPARE", "in", node=node)
            failures.append(self.emit("JUMP_FALSE"))
            self.name("LOAD", subject)
            self.name("LOAD", temporary)
            self.emit("GET_ITEM")
            extracted = self.temporary()
            self.name("STORE", extracted)
            self.pattern(child, extracted, captures, failures)
        if node.rest is not None:
            rest = self.temporary()
            self.emit("NATIVE", "dict")
            self.name("LOAD", subject)
            self.emit("CALL", 1, node=node)
            self.name("STORE", rest)
            for key in keys:
                self.name("LOAD", rest)
                self.name("LOAD", key)
                self.emit("DEL_ITEM")
            self.capture(captures, node.rest, rest)

    def statement(self, node):
        if isinstance(node, ast.Expr):
            self.expression(node.value)
            self.emit("DROP")
        elif isinstance(node, ast.Assign):
            self.expression(node.value)
            for index, target in enumerate(node.targets):
                if index < len(node.targets) - 1:
                    self.emit("DUP")
                self.store(target)
        elif isinstance(node, ast.AnnAssign):
            if node.value is not None:
                self.expression(node.value)
                self.store(node.target)
            if self.scope.kind in {"module", "class"}:
                if node.simple:
                    self.name("LOAD", "__annotations__", node)
                    self.emit("CONST", self.constant(node.target.id))
                    self.annotation(node.annotation)
                    self.emit("SET_ITEM", node=node)
                elif node.value is None:
                    self.fail(node, "annotation-only attribute and subscript targets are unsupported")
                elif self.module_name not in self.postponed_annotations:
                    self.expression(node.annotation)
                    self.emit("DROP")
        elif isinstance(node, ast.AugAssign) and type(node.op) in BINARY:
            self.augmented(node)
        elif isinstance(node, ast.Delete):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self.name("DELETE", target.id, target)
                elif isinstance(target, ast.Subscript):
                    self.expression(target.value)
                    self.expression(target.slice)
                    self.emit("DEL_ITEM", node=target)
                elif isinstance(target, ast.Attribute):
                    self.expression(target.value)
                    self.emit("DEL_ATTR", self.symbol(target.attr), node=target)
                else:
                    self.fail(target, "unsupported delete target")
        elif isinstance(node, ast.If):
            self.expression(node.test)
            alternate = self.emit("JUMP_FALSE", node=node)
            self.suite(node.body)
            if node.orelse:
                exit_jump = self.emit("JUMP")
                self.patch(alternate, self.location())
                self.suite(node.orelse)
                self.patch(exit_jump, self.location())
            else:
                self.patch(alternate, self.location())
        elif isinstance(node, (ast.While, ast.For)):
            self.loop(node)
        elif isinstance(node, (ast.Break, ast.Continue)):
            if not self.loops:
                self.fail(node, "loop control outside a supported loop")
            start, depth, exits = self.loops[-1]
            op = "JUMP" if depth == self.depth else "UNWIND_JUMP"
            jump = self.emit(op, start if isinstance(node, ast.Continue) else 0, depth, node=node)
            if isinstance(node, ast.Break):
                exits.append(jump)
        elif isinstance(node, ast.FunctionDef):
            for item in node.decorator_list:
                self.expression(item)
            self.register_function(node, node.body, node.name)
            for item in node.decorator_list:
                self.emit("CALL", 1, node=item)
            self.name("STORE", node.name, node)
        elif isinstance(node, ast.ClassDef):
            if node.keywords or getattr(node, "type_params", []):
                self.fail(node, "class keywords and type parameters are unsupported")
            for item in node.decorator_list:
                self.expression(item)
            for base in node.bases:
                if isinstance(base, ast.Starred):
                    self.fail(node, "starred class base lists are unsupported")
                self.expression(base)
            self.emit("BUILD_SEQUENCE", len(node.bases), "tuple", node=node)
            parent = self.scope.parent if self.scope.kind == "class" else self.scope
            scope = Scope("class", Bindings(node.body), parent)
            self.regions.append(Region(scope, node.body, self.filename, module_name=self.module_name, name=node.name,
                                       parent_region=self.region_index if self.scope.kind != "module" else 0,
                                       first_line=min([node.lineno] + [d.lineno for d in node.decorator_list]),
                                       last_line=node.end_lineno))
            self.emit("MAKE_CLASS", len(self.regions), self.symbol(node.name), node=node)
            self.emit("FINALIZE_CLASS", node=node)
            for item in node.decorator_list:
                self.emit("CALL", 1, node=item)
            self.name("STORE", node.name, node)
        elif isinstance(node, ast.Return):
            if node.value is None:
                self.emit("CONST", self.constant(None))
            else:
                self.expression(node.value)
            self.emit("RETURN", node=node)
        elif isinstance(node, ast.Raise):
            if node.exc is None:
                self.emit("RERAISE", node=node)
            else:
                self.expression(node.exc)
                if node.cause is None:
                    self.emit("RAISE", node=node)
                else:
                    self.expression(node.cause)
                    self.emit("RAISE_FROM", node=node)
        elif isinstance(node, ast.Try):
            self.try_statement(node)
        elif isinstance(node, ast.With):
            self.with_items(node.items, node.body, node)
        elif isinstance(node, ast.Match):
            self.match_statement(node)
        elif isinstance(node, ast.Assert):
            self.expression(node.test)
            skip = self.emit("JUMP_TRUE")
            self.name("LOAD", "AssertionError", node)
            self.call([node.msg] if node.msg else [], [], node)
            self.emit("RAISE", node=node)
            self.patch(skip, self.location())
        elif isinstance(node, ast.Import):
            for alias in node.names:
                self.import_module(alias.name, node)
                target = alias.asname or alias.name.split(".")[0]
                if alias.asname is None and "." in alias.name:
                    self.emit("DROP")
                    self.emit("IMPORT", self.module_ids[target], node=node)
                self.name("STORE", target, node)
        elif isinstance(node, ast.ImportFrom):
            if node.module == "__future__":
                if any(alias.name != "annotations" for alias in node.names):
                    self.fail(node, "only the annotations future import is supported")
                return
            imported = self.imported_name(node)
            self.import_module(imported, node)
            names = node.names
            if names[0].name == "*":
                if imported not in self.bundled_modules:
                    self.fail(node, "wildcard imports require a bundled standard-library module")
                region = self.regions[self.module_regions[self.module_ids[imported] - 1][1] - 1]
                exports = region.scope.bindings.local | NATIVE_EXPORTS.get(imported, {}).keys()
                names = [ast.alias(name) for name in sorted(exports) if not name.startswith("_")]
            for alias in names:
                possible_module = 0
                if imported in self.module_packages:
                    possible_module = self.resolve_module(node, imported + "." + alias.name, required=False)
                self.emit("DUP")
                self.emit("IMPORT_MEMBER", self.symbol(alias.name), possible_module, node=node)
                self.name("STORE", alias.asname or alias.name, node)
            self.emit("DROP")
        elif isinstance(node, (ast.Pass, ast.Global, ast.Nonlocal)):
            return
        else:
            self.fail(node, f"unsupported statement {type(node).__name__}")

    def compile(self):
        self.register_module("__main__", self.source, self.filename)
        self.compile_regions(0)
        builtin_sources = [PRELUDE, *(read_source(STDLIB_DIR / name)
                                     for name in ("_builtins.py", "_codecs.py", "_types.py", "_formatting.py"))]
        if "open" in self.symbols:
            builtin_sources.append(read_source(STDLIB_DIR / "_file_builtins.py"))
        builtin_body = self.parse("\n".join(builtin_sources), "<builtins>").body
        start = len(self.regions)
        self.regions.append(Region(Scope("module", Bindings(builtin_body)), builtin_body, "<builtins>",
                                   module_name="<builtins>"))
        self.builtin_region = len(self.regions)
        self.compile_regions(start)
        return self

    def compile_regions(self, start):
        index = start
        while index < len(self.regions):
            region = self.regions[index]
            self.region_index = index + 1
            self.scope = region.scope
            self.filename = region.filename
            self.module_name = region.module_name
            self.depth = 0
            region.entry = self.location()
            if region.filename == f"<bundled {region.module_name}>":
                for name, operation in NATIVE_EXPORTS.get(region.module_name, {}).items():
                    self.emit("NATIVE", operation)
                    self.name("STORE", name)
            if region.scope.kind in {"module", "class"} and region.scope.bindings.annotations:
                region.scope.bindings.local.add("__annotations__")
                self.emit("BUILD_SEQUENCE", 0, "dict")
                self.name("STORE", "__annotations__")
            self.suite(region.body)
            if region.module_name == "<builtins>" and region.scope.kind == "module":
                self.name("LOAD", "complex")
                self.name("STORE", "$complex_literal")
            self.emit("CONST", self.constant(None))
            self.emit("RETURN")
            index += 1
