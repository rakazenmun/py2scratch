from types import MappingProxyType as _MappingProxyType
from _enum import IntFlag as _IntFlag
from collections import namedtuple as _namedtuple
from _reflection_members import _members, getmembers as _getmembers


def isclass(object):
    return _is_type(object)


def isfunction(object):
    return _object_kind(object) == "function"


def ismethod(object):
    return _object_kind(object) == "method"


def isbuiltin(object):
    return _object_kind(object) in ("native", "native_method") and not _is_type(object)


def ismodule(object):
    return _object_kind(object) == "module"


def isgenerator(object):
    return _object_kind(object) == "generator"


def isroutine(object):
    return isfunction(object) or ismethod(object) or isbuiltin(object) or ismethoddescriptor(object)


def getmro(cls):
    return cls.__mro__


def getmembers(object, predicate=None):
    return _getmembers(object, predicate)


def getmembers_static(object, predicate=None):
    attributes = _members(object)
    return [(name, attributes[name]) for name in sorted(attributes)
            if predicate is None or predicate(attributes[name])]


class _Empty:
    pass


_empty = _Empty
_missing = object()


def getattr_static(obj, attr, default=_missing):
    values = _members(obj)
    if attr in values:
        return values[attr]
    if default is not _missing:
        return default
    raise AttributeError(attr)


def get_annotations(obj, *, globals=None, locals=None, eval_str=False):
    if ismethod(obj):
        result = dict(_function_details(obj)[1])
    elif isclass(obj) or ismodule(obj) or callable(obj):
        result = dict(getattr(obj, "__annotations__", {}))
    else:
        raise TypeError("annotations require a module, class, or callable")
    if eval_str:
        for name, value in result.items():
            if isinstance(value, str):
                if locals is not None and value in locals:
                    result[name] = locals[value]
                elif globals is not None and value in globals:
                    result[name] = globals[value]
                else:
                    raise NotImplementedError("string annotations require explicitly supplied names")
    return result


def formatannotation(annotation, base_module=None):
    if isclass(annotation):
        return annotation.__name__
    if isinstance(annotation, str):
        return repr(annotation)
    return repr(annotation)


class Parameter:
    POSITIONAL_ONLY = 0
    POSITIONAL_OR_KEYWORD = 1
    VAR_POSITIONAL = 2
    KEYWORD_ONLY = 3
    VAR_KEYWORD = 4
    empty = _empty

    def __init__(self, name, kind, *, default=_empty, annotation=_empty):
        if kind not in (0, 1, 2, 3, 4):
            raise ValueError("invalid parameter kind")
        if kind in (2, 4) and default is not _empty:
            raise ValueError("variadic parameters cannot have defaults")
        if not isinstance(name, str):
            raise TypeError("name must be a string")
        if name.startswith(".") and name[1:].isdigit() and kind == self.POSITIONAL_OR_KEYWORD:
            name = "implicit" + name[1:]
            kind = self.POSITIONAL_ONLY
        if not name.isidentifier():
            raise ValueError("invalid parameter name")
        self._name, self._kind = name, kind
        self._default, self._annotation = default, annotation

    @property
    def name(self):
        return self._name

    @property
    def kind(self):
        return self._kind

    @property
    def default(self):
        return self._default

    @property
    def annotation(self):
        return self._annotation

    def __eq__(self, other):
        if not isinstance(other, Parameter):
            return NotImplemented
        return (self.name, self.kind, self.default, self.annotation) == (other.name, other.kind, other.default, other.annotation)

    def __hash__(self):
        return hash((self.name, self.kind, self.default, self.annotation))

    def __str__(self):
        prefix = "*" if self.kind == 2 else "**" if self.kind == 4 else ""
        result = prefix + self.name
        if self.annotation is not _empty:
            result += ": " + formatannotation(self.annotation)
        if self.default is not _empty:
            result += ("=" if self.annotation is _empty else " = ") + repr(self.default)
        return result

    def __repr__(self):
        return "<Parameter " + repr(str(self)) + ">"

    def replace(self, *, name=_missing, kind=_missing, default=_missing, annotation=_missing):
        return Parameter(self.name if name is _missing else name,
                         self.kind if kind is _missing else kind,
                         default=self.default if default is _missing else default,
                         annotation=self.annotation if annotation is _missing else annotation)


class BoundArguments:
    def __init__(self, signature, arguments):
        self._signature = signature
        self._arguments = arguments

    @property
    def signature(self):
        return self._signature

    @property
    def arguments(self):
        return self._arguments

    @arguments.setter
    def arguments(self, value):
        self._arguments = value

    def apply_defaults(self):
        values = {}
        for parameter in self.signature.parameters.values():
            name = parameter.name
            if name in self.arguments:
                values[name] = self.arguments[name]
            elif parameter.default is not _empty:
                values[name] = parameter.default
            elif parameter.kind == 2:
                values[name] = ()
            elif parameter.kind == 4:
                values[name] = {}
        self.arguments = values

    @property
    def args(self):
        values = []
        for parameter in self.signature.parameters.values():
            if parameter.kind >= 3 or parameter.name not in self.arguments:
                break
            value = self.arguments[parameter.name]
            if parameter.kind == 2:
                values.extend(value)
            else:
                values.append(value)
        return tuple(values)

    @property
    def kwargs(self):
        values = {}
        positional = True
        for parameter in self.signature.parameters.values():
            if parameter.kind >= 3 or parameter.name not in self.arguments:
                positional = False
            if parameter.name in self.arguments:
                value = self.arguments[parameter.name]
                if parameter.kind == 4:
                    values.update(value)
                elif not positional and parameter.kind != 2:
                    values[parameter.name] = value
        return values


class Signature:
    empty = _empty

    def __init__(self, parameters=None, *, return_annotation=_empty):
        self._parameters = _MappingProxyType({parameter.name: parameter for parameter in (parameters if parameters is not None else ())})
        self._return_annotation = return_annotation

    @property
    def parameters(self):
        return self._parameters

    @property
    def return_annotation(self):
        return self._return_annotation

    @classmethod
    def from_callable(cls, obj, *, follow_wrapped=True, globals=None, locals=None, eval_str=False):
        result = signature(obj, follow_wrapped=follow_wrapped, globals=globals, locals=locals, eval_str=eval_str)
        return cls(result.parameters.values(), return_annotation=result.return_annotation)

    def __str__(self):
        parts = []
        last_kind = -1
        variadic = False
        for parameter in self.parameters.values():
            if last_kind == 0 and parameter.kind != 0:
                parts.append("/")
            if parameter.kind == 2:
                variadic = True
            if parameter.kind == 3 and not variadic:
                parts.append("*")
                variadic = True
            parts.append(str(parameter))
            last_kind = parameter.kind
        if last_kind == 0:
            parts.append("/")
        result = "(" + ", ".join(parts) + ")"
        if self.return_annotation is not _empty:
            result += " -> " + formatannotation(self.return_annotation)
        return result

    def __repr__(self):
        return "<Signature " + str(self) + ">"

    def replace(self, *, parameters=_missing, return_annotation=_missing):
        return type(self)(self.parameters.values() if parameters is _missing else parameters,
                         return_annotation=self.return_annotation if return_annotation is _missing else return_annotation)

    def _bind(self, args, kwargs, partial):
        values = {}
        index = 0
        rest = None
        for parameter in self.parameters.values():
            name, kind = parameter.name, parameter.kind
            if kind < 2 and index < len(args):
                if kind == 1 and name in kwargs:
                    raise TypeError("multiple values for " + name)
                values[name] = args[index]
                index += 1
            elif kind == 2:
                if index < len(args):
                    values[name] = tuple(args[index:])
                    index = len(args)
            elif kind == 4:
                rest = name
            elif kind in (1, 3) and name in kwargs:
                values[name] = kwargs.pop(name)
            elif parameter.default is _empty and not partial:
                raise TypeError("missing required argument: " + name)
        if index < len(args):
            raise TypeError("too many positional arguments")
        if kwargs:
            if rest is None:
                raise TypeError("unexpected keyword argument")
            values[rest] = kwargs
        return BoundArguments(self, values)

    def bind(self, /, *args, **kwargs):
        return self._bind(args, kwargs, False)

    def bind_partial(self, /, *args, **kwargs):
        return self._bind(args, kwargs, True)


def signature(obj, *, follow_wrapped=True, globals=None, locals=None, eval_str=False):
    if follow_wrapped:
        visited = set()
        while hasattr(obj, "__wrapped__"):
            if id(obj) in visited:
                raise ValueError("wrapper loop")
            visited.add(id(obj))
            obj = obj.__wrapped__
    explicit = getattr(obj, "__signature__", None)
    if explicit is not None:
        if not isinstance(explicit, Signature):
            raise TypeError("__signature__ must be a Signature")
        return explicit
    drop_first = False
    if isclass(obj):
        initializer = getattr(obj, "__init__", None)
        if initializer is None:
            raise ValueError("no portable signature for this class")
        obj = initializer
        drop_first = True
    elif not (isfunction(obj) or ismethod(obj)):
        target = getattr(obj, "__call__", None)
        if not ismethod(target):
            raise ValueError("no portable signature for this callable")
        obj = target
    rows, annotations = _function_details(obj)
    if drop_first:
        rows = rows[1:]
    if eval_str:
        annotations = get_annotations(obj, globals=globals, locals=locals, eval_str=True)
    parameters = [Parameter(name, kind, default=value if present else _empty, annotation=annotations.get(name, _empty))
                  for name, kind, value, present in rows]
    return Signature(parameters, return_annotation=annotations.get("return", _empty))




def _tuple_field(index):
    return property(lambda self: self[index])


class _RecordMethods:
    count = tuple.count
    index = tuple.index


class FullArgSpec(_namedtuple("FullArgSpec", "args varargs varkw defaults kwonlyargs kwonlydefaults annotations", module="inspect"), _RecordMethods):
    args = _tuple_field(0)
    varargs = _tuple_field(1)
    varkw = _tuple_field(2)
    defaults = _tuple_field(3)
    kwonlyargs = _tuple_field(4)
    kwonlydefaults = _tuple_field(5)
    annotations = _tuple_field(6)


class ArgInfo(_namedtuple("ArgInfo", "args varargs keywords locals", module="inspect"), _RecordMethods):
    args = _tuple_field(0)
    varargs = _tuple_field(1)
    keywords = _tuple_field(2)
    locals = _tuple_field(3)


class Arguments(_namedtuple("Arguments", "args varargs varkw", module="inspect"), _RecordMethods):
    args = _tuple_field(0)
    varargs = _tuple_field(1)
    varkw = _tuple_field(2)


class Attribute(_namedtuple("Attribute", "name kind defining_class object", module="inspect"), _RecordMethods):
    name = _tuple_field(0)
    kind = _tuple_field(1)
    defining_class = _tuple_field(2)
    object = _tuple_field(3)


class ClosureVars(_namedtuple("ClosureVars", "nonlocals globals builtins unbound", module="inspect"), _RecordMethods):
    nonlocals = _tuple_field(0)
    globals = _tuple_field(1)
    builtins = _tuple_field(2)
    unbound = _tuple_field(3)


class FrameInfo(_namedtuple("FrameInfo", "frame filename lineno function code_context index", module="inspect"), _RecordMethods):
    frame = _tuple_field(0)
    filename = _tuple_field(1)
    lineno = _tuple_field(2)
    function = _tuple_field(3)
    code_context = _tuple_field(4)
    index = _tuple_field(5)


class Traceback(_namedtuple("Traceback", "filename lineno function code_context index", module="inspect"), _RecordMethods):
    filename = _tuple_field(0)
    lineno = _tuple_field(1)
    function = _tuple_field(2)
    code_context = _tuple_field(3)
    index = _tuple_field(4)


class BufferFlags(_IntFlag):
    SIMPLE = 0
    WRITABLE = 1
    FORMAT = 4
    ND = 8
    STRIDES = 24
    C_CONTIGUOUS = 56
    F_CONTIGUOUS = 88
    ANY_CONTIGUOUS = 152
    INDIRECT = 280
    CONTIG = 9
    CONTIG_RO = 8
    STRIDED = 25
    STRIDED_RO = 24
    RECORDS = 29
    RECORDS_RO = 28
    FULL = 285
    FULL_RO = 284
    READ = 256
    WRITE = 512


CO_ASYNC_GENERATOR = 512
CO_COROUTINE = 128
CO_GENERATOR = 32
CO_ITERABLE_COROUTINE = 256
CO_NESTED = 16
CO_NEWLOCALS = 2
CO_NOFREE = 64
CO_OPTIMIZED = 1
CO_VARARGS = 4
CO_VARKEYWORDS = 8
GEN_CLOSED = 'GEN_CLOSED'
GEN_CREATED = 'GEN_CREATED'
GEN_RUNNING = 'GEN_RUNNING'
GEN_SUSPENDED = 'GEN_SUSPENDED'
TPFLAGS_IS_ABSTRACT = 1048576


def isgeneratorfunction(obj):
    return (isfunction(obj) or ismethod(obj)) and _function_metadata(obj)[0]


def iscoroutinefunction(obj):
    return False


def iscoroutine(obj):
    return False


def isasyncgenfunction(obj):
    return False


def isasyncgen(obj):
    return False


def isawaitable(obj):
    return False


def isframe(obj):
    return _object_kind(obj) == "frame"


def istraceback(obj):
    return _object_kind(obj) == "traceback"


def iscode(obj):
    return _object_kind(obj) == "code"


def ismethoddescriptor(obj):
    if isclass(obj) or isfunction(obj) or ismethod(obj):
        return False
    if _object_kind(obj) == "native_descriptor":
        return True
    return hasattr(type(obj), "__get__") and not hasattr(type(obj), "__set__")


def isdatadescriptor(obj):
    return hasattr(type(obj), "__set__") or hasattr(type(obj), "__delete__") or _object_kind(obj) == "property"


def isgetsetdescriptor(obj):
    return False


def ismemberdescriptor(obj):
    return False


def ismethodwrapper(obj):
    return False


def isabstract(obj):
    return isclass(obj) and bool(getattr(obj, "__abstractmethods__", ()))


def getfullargspec(func):
    if ismethod(func):
        func = func.__func__
    rows, annotations = _function_details(func)
    args, kwonlyargs, defaults, kwdefaults = [], [], [], {}
    varargs = varkw = None
    for name, kind, value, present in rows:
        if kind in (0, 1):
            args.append(name)
            if present:
                defaults.append(value)
        elif kind == 2:
            varargs = name
        elif kind == 3:
            kwonlyargs.append(name)
            if present:
                kwdefaults[name] = value
        elif kind == 4:
            varkw = name
    return FullArgSpec(args, varargs, varkw, tuple(defaults) if defaults else None, kwonlyargs, kwdefaults or None, annotations)


def getcallargs(func, /, *positional, **named):
    spec = getfullargspec(func)
    args, varargs, varkw, defaults, kwonlyargs, kwdefaults, annotations = tuple(spec)
    if ismethod(func):
        positional = (func.__self__,) + positional
    values = dict(zip(args, positional))
    if varargs:
        values[varargs] = tuple(positional[len(args):])
    elif len(positional) > len(args):
        raise TypeError("too many positional arguments")
    if varkw:
        values[varkw] = {}
    for key, value in named.items():
        if key not in args and key not in kwonlyargs:
            if not varkw:
                raise TypeError("unexpected keyword argument " + key)
            values[varkw][key] = value
        elif key in values:
            raise TypeError("multiple values for " + key)
        else:
            values[key] = value
    default_map = dict(zip(args[len(args) - len(defaults or ()):], defaults or ()))
    default_map.update(kwdefaults or {})
    for name in args + kwonlyargs:
        if name not in values:
            if name not in default_map:
                raise TypeError("missing required argument " + name)
            values[name] = default_map[name]
    return values


def unwrap(func, *, stop=None):
    visited = set()
    while hasattr(func, "__wrapped__") and (stop is None or not stop(func)):
        if id(func) in visited:
            raise ValueError("wrapper loop when unwrapping")
        visited.add(id(func))
        func = func.__wrapped__
    return func


def cleandoc(doc):
    lines = doc.expandtabs().split("\n")
    margin = None
    for line in lines[1:]:
        stripped = line.lstrip()
        if stripped:
            indentation = len(line) - len(stripped)
            margin = indentation if margin is None else min(indentation, margin)
    if lines:
        lines[0] = lines[0].lstrip()
    if margin is not None:
        for i in range(1, len(lines)):
            lines[i] = lines[i][margin:]
    while lines and not lines[-1]:
        lines.pop()
    while lines and not lines[0]:
        lines.pop(0)
    return "\n".join(lines)


def getdoc(object):
    doc = getattr(object, "__doc__", None)
    return cleandoc(doc) if isinstance(doc, str) else None


def getmodule(object, _filename=None):
    import sys
    if ismodule(object):
        return object
    return sys.modules.get(getattr(object, "__module__", _function_metadata(object)[1]))


def getfile(object):
    path = _function_metadata(object)[2]
    if path is None:
        raise TypeError("object has no portable source file")
    return path


def getsourcefile(object):
    return getfile(object)


def getmodulename(path):
    path = path.replace("\\", "/").rsplit("/", 1)[-1]
    return path[:-3] if path.endswith(".py") else None


def getclasstree(classes, unique=False):
    children = {}
    roots = []
    for klass in classes:
        bases = klass.__bases__
        if not bases:
            roots.append(klass)
        for base in bases:
            children.setdefault(base, []).append(klass)
            if base not in classes and base not in roots:
                roots.append(base)
            if unique and base in classes:
                break
    return walktree(roots, children, None)

def _get_source(obj):
    data = _source_metadata(obj)
    if data is None:
        raise OSError("source is unavailable for this object")
    return data


def findsource(object):
    source, first, _ = _get_source(object)
    return source.splitlines(True), first - 1


def getsourcelines(object):
    object = unwrap(object)
    source, first, last = _get_source(object)
    lines = source.splitlines(True)
    if ismodule(object) or isframe(object) and object.f_code.co_name == "<module>" or iscode(object) and object.co_name == "<module>":
        return lines, 0
    return lines[first - 1:last], first


def getsource(object):
    return "".join(getsourcelines(object)[0])


def getabsfile(object, _filename=None):
    import posixpath
    return posixpath.normcase(posixpath.abspath(getfile(object) if _filename is None else _filename))


def getcomments(object):
    try:
        lines, index = findsource(object)
    except (OSError, TypeError):
        return None
    if ismodule(object):
        if lines and lines[0].startswith("#!"):
            index = 1
        while index < len(lines) and lines[index].strip() in ("", "#"):
            index += 1
        end = index
        while end < len(lines) and lines[end].startswith("#"):
            end += 1
        return "".join(lines[index:end]) or None
    if not index or not lines:
        return None
    indent = indentsize(lines[index])
    start = index
    while start > 0 and lines[start - 1].lstrip().startswith("#") and indentsize(lines[start - 1]) == indent:
        start -= 1
    return "".join(line.expandtabs().lstrip() for line in lines[start:index]) or None


def indentsize(line):
    expanded = line.expandtabs()
    return len(expanded) - len(expanded.lstrip())


def currentframe():
    from sys import _getframe
    return _getframe(1)


def getlineno(frame):
    return frame.f_lineno


def getargvalues(frame):
    args, varargs, varkw = getargs(frame.f_code)
    return ArgInfo(args, varargs, varkw, frame.f_locals)


def getclosurevars(func):
    return ClosureVars(*_closure_bindings(func))


def getgeneratorstate(generator):
    if generator.gi_running:
        return GEN_RUNNING
    if generator.gi_suspended:
        return GEN_SUSPENDED
    if generator.gi_frame is None:
        return GEN_CLOSED
    return GEN_CREATED


def getgeneratorlocals(generator):
    if not isgenerator(generator):
        raise TypeError("a generator is required")
    frame = generator.gi_frame
    return {} if frame is None else frame.f_locals


def getframeinfo(frame, context=1):
    if istraceback(frame):
        lineno = frame.tb_lineno
        frame = frame.tb_frame
    elif isframe(frame):
        lineno = frame.f_lineno
    else:
        raise TypeError("a frame or traceback is required")
    code_context = index = None
    if context > 0:
        try:
            lines, _ = findsource(frame)
        except OSError:
            pass
        else:
            start = max(0, min(lineno - 1 - context // 2, len(lines) - context))
            code_context = lines[start:start + context]
            index = lineno - 1 - start
    return Traceback(frame.f_code.co_filename, lineno, frame.f_code.co_name, code_context, index)


def getouterframes(frame, context=1):
    result = []
    while frame is not None:
        result.append(FrameInfo(frame, *getframeinfo(frame, context)))
        frame = frame.f_back
    return result


def stack(context=1):
    from sys import _getframe
    return getouterframes(_getframe(1), context)


def getinnerframes(tb, context=1):
    frames = []
    while tb is not None:
        frames.append(FrameInfo(tb.tb_frame, *getframeinfo(tb, context)))
        tb = tb.tb_next
    return frames


def trace(context=1):
    from sys import exc_info
    return getinnerframes(exc_info()[2], context)


def classify_class_attrs(cls):
    if not isclass(cls):
        raise TypeError("a class is required")
    attributes = {}
    for base in cls.__mro__:
        for name, value in _instance_fields(base).items():
            if name not in attributes:
                if _object_kind(value) == "staticmethod":
                    kind = "static method"
                elif _object_kind(value) == "classmethod":
                    kind = "class method"
                elif _object_kind(value) == "property":
                    kind = "property"
                elif isroutine(value):
                    kind = "method"
                else:
                    kind = "data"
                attributes[name] = Attribute(name, kind, base, value if kind in ("property", "static method", "class method") else getattr(cls, name))
    return [attributes[name] for name in sorted(attributes)]


class EndOfBlock(Exception):
    pass


class BlockFinder:

    def __init__(self):
        self.indent = 0
        self.islambda = False
        self.started = False
        self.passline = False
        self.indecorator = False
        self.last = 1
        self.body_col0 = None

    def tokeneater(self, type, token, srowcol, erowcol, line):
        import tokenize
        if not self.started and (not self.indecorator):
            if token == '@':
                self.indecorator = True
            elif token in ('def', 'class', 'lambda'):
                if token == 'lambda':
                    self.islambda = True
                self.started = True
            self.passline = True
        elif type == tokenize.NEWLINE:
            self.passline = False
            self.last = srowcol[0]
            if self.islambda:
                raise EndOfBlock
            if self.indecorator:
                self.indecorator = False
        elif self.passline:
            pass
        elif type == tokenize.INDENT:
            if self.body_col0 is None and self.started:
                self.body_col0 = erowcol[1]
            self.indent = self.indent + 1
            self.passline = True
        elif type == tokenize.DEDENT:
            self.indent = self.indent - 1
            if self.indent <= 0:
                raise EndOfBlock
        elif type == tokenize.COMMENT:
            if self.body_col0 is not None and srowcol[1] >= self.body_col0:
                self.last = srowcol[0]
        elif self.indent == 0 and type not in (tokenize.COMMENT, tokenize.NL):
            raise EndOfBlock

def getargs(co):
    if not iscode(co):
        raise TypeError('{!r} is not a code object'.format(co))
    names = co.co_varnames
    nargs = co.co_argcount
    nkwargs = co.co_kwonlyargcount
    args = list(names[:nargs])
    kwonlyargs = list(names[nargs:nargs + nkwargs])
    nargs += nkwargs
    varargs = None
    if co.co_flags & CO_VARARGS:
        varargs = co.co_varnames[nargs]
        nargs = nargs + 1
    varkw = None
    if co.co_flags & CO_VARKEYWORDS:
        varkw = co.co_varnames[nargs]
    return Arguments(args + kwonlyargs, varargs, varkw)

def walktree(classes, children, parent):
    results = []
    classes.sort(key=lambda cls: (cls.__module__, cls.__name__))
    for c in classes:
        results.append((c, c.__bases__))
        if c in children:
            results.append(walktree(children[c], children, c))
    return results

def formatargvalues(args, varargs, varkw, locals, formatarg=str, formatvarargs=lambda name: '*' + name, formatvarkw=lambda name: '**' + name, formatvalue=lambda value: '=' + repr(value)):

    def convert(name, locals=locals, formatarg=formatarg, formatvalue=formatvalue):
        return formatarg(name) + formatvalue(locals[name])
    specs = []
    for i in range(len(args)):
        specs.append(convert(args[i]))
    if varargs:
        specs.append(formatvarargs(varargs) + formatvalue(locals[varargs]))
    if varkw:
        specs.append(formatvarkw(varkw) + formatvalue(locals[varkw]))
    return '(' + ', '.join(specs) + ')'

def formatannotationrelativeto(object):
    module = getattr(object, '__module__', None)

    def _formatannotation(annotation):
        return formatannotation(annotation, module)
    return _formatannotation

def getblock(lines):
    import tokenize
    finder = BlockFinder()
    iterator = iter(lines)
    try:
        for token in tokenize.generate_tokens(lambda: next(iterator, "")):
            finder.tokeneater(*token)
    except (EndOfBlock, IndentationError):
        pass
    return lines[:finder.last]
