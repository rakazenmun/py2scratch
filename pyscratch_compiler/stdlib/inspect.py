from types import MappingProxyType as _MappingProxyType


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
    return isfunction(object) or ismethod(object) or isbuiltin(object)


def getmro(cls):
    return cls.__mro__


def _members(object):
    attributes = {}
    if isclass(object) and hasattr(object, "__mro__"):
        for base in reversed(object.__mro__):
            attributes.update(_instance_fields(base))
    elif _object_kind(object) == "instance":
        for base in reversed(type(object).__mro__):
            attributes.update(_instance_fields(base))
    attributes.update(_instance_fields(object))
    return attributes


def getmembers(object, predicate=None):
    result = []
    for name in sorted(_members(object)):
        try:
            value = getattr(object, name)
        except AttributeError:
            continue
        if predicate is None or predicate(value):
            result.append((name, value))
    return result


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
        self.name, self.kind = name, kind
        self.default, self.annotation = default, annotation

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
        self.signature = signature
        self.arguments = arguments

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
        self.parameters = _MappingProxyType({parameter.name: parameter for parameter in (parameters if parameters is not None else ())})
        self.return_annotation = return_annotation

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
        return Signature(self.parameters.values() if parameters is _missing else parameters,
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
    rows, annotations = _function_details(obj)
    if eval_str:
        annotations = get_annotations(obj, globals=globals, locals=locals, eval_str=True)
    parameters = [Parameter(name, kind, default=value if present else _empty, annotation=annotations.get(name, _empty))
                  for name, kind, value, present in rows]
    return Signature(parameters, return_annotation=annotations.get("return", _empty))


from collections import namedtuple as _namedtuple
FullArgSpec = _namedtuple("FullArgSpec", "args varargs varkw defaults kwonlyargs kwonlydefaults annotations", module="inspect")
ArgInfo = _namedtuple("ArgInfo", "args varargs keywords locals", module="inspect")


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
    return False


def istraceback(obj):
    return False


def iscode(obj):
    return False


def ismethoddescriptor(obj):
    return _object_kind(obj) == "native_method" and not hasattr(obj, "__self__")


def isdatadescriptor(obj):
    return hasattr(type(obj), "__set__") or hasattr(type(obj), "__delete__") or isinstance(obj, property)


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
    def walk(group):
        result = []
        for cls in sorted(group, key=lambda cls: (cls.__module__, cls.__name__)):
            result.append((cls, cls.__bases__))
            if cls in children:
                result.append(walk(children[cls]))
        return result
    return walk(roots)
