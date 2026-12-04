TYPE_CHECKING = False


class _SpecialForm:
    def __init__(self, name):
        self._name = name

    def __repr__(self):
        return "typing." + self._name

    def __getitem__(self, arguments):
        if not isinstance(arguments, tuple):
            arguments = (arguments,)
        if self is Optional:
            if len(arguments) != 1:
                raise TypeError("Optional requires one type")
            return Union[arguments[0], type(None)]
        if self is Union:
            members = []
            for argument in arguments:
                if argument is None:
                    argument = type(None)
                candidates = argument.__args__ if get_origin(argument) is Union else (argument,)
                for member in candidates:
                    if not any(member == previous for previous in members):
                        members.append(member)
            return members[0] if len(members) == 1 else _GenericAlias(self, tuple(members))
        return _GenericAlias(self, arguments)


class _ContainerForm:
    def __init__(self, name, origin):
        self._name = name
        self._origin = origin

    def __repr__(self):
        return "typing." + self._name

    def __getitem__(self, arguments):
        return _GenericAlias(self._origin, arguments)


Any = _SpecialForm("Any")
Union = _SpecialForm("Union")
Optional = _SpecialForm("Optional")
Literal = _SpecialForm("Literal")
ClassVar = _SpecialForm("ClassVar")
Final = _SpecialForm("Final")
Annotated = _SpecialForm("Annotated")
Callable = _SpecialForm("Callable")
Iterable = _SpecialForm("Iterable")
Iterator = _SpecialForm("Iterator")
Generator = _SpecialForm("Generator")
Sequence = _SpecialForm("Sequence")
Mapping = _SpecialForm("Mapping")
MutableMapping = _SpecialForm("MutableMapping")
MutableSequence = _SpecialForm("MutableSequence")
List = _ContainerForm("List", list)
Dict = _ContainerForm("Dict", dict)
Tuple = _ContainerForm("Tuple", tuple)
Set = _ContainerForm("Set", set)
Type = _ContainerForm("Type", type)
Never = _SpecialForm("Never")
NoReturn = _SpecialForm("NoReturn")
Self = _SpecialForm("Self")


class TypeVar:
    def __init__(self, name, *constraints, bound=None, covariant=False, contravariant=False, infer_variance=False):
        if len(constraints) == 1:
            raise TypeError("a single constraint is not allowed")
        if constraints and bound is not None:
            raise TypeError("constraints and bound are mutually exclusive")
        if covariant and contravariant:
            raise ValueError("type variable cannot be both covariant and contravariant")
        self.__name__ = name
        self.__constraints__ = constraints
        self.__bound__ = bound
        self.__covariant__ = covariant
        self.__contravariant__ = contravariant
        self.__infer_variance__ = infer_variance

    def __repr__(self):
        prefix = "+" if self.__covariant__ else "-" if self.__contravariant__ else "~"
        return prefix + self.__name__


class NewType:
    def __init__(self, name, tp):
        self.__name__ = name
        self.__supertype__ = tp

    def __call__(self, value):
        return value


class Generic:
    @classmethod
    def __class_getitem__(cls, item):
        return cls


def cast(typ, val):
    return val


def assert_type(val, typ, /):
    return val


def assert_never(arg, /):
    raise AssertionError("unreachable code was reached")




def no_type_check(function):
    function.__no_type_check__ = True
    return function


def final(function):
    function.__final__ = True
    return function


def override(function):
    function.__override__ = True
    return function


def get_origin(tp):
    if isinstance(tp, (ParamSpecArgs, ParamSpecKwargs)):
        return tp.__origin__
    if isinstance(tp, _TypeUnion):
        return _TypeUnion
    if isinstance(tp, _GenericAlias):
        return tp.__origin__
    if isinstance(tp, _ContainerForm):
        return tp._origin
    return None


def get_args(tp):
    return tp.__args__ if isinstance(tp, (_GenericAlias, _TypeUnion)) else ()


def get_type_hints(obj, globalns=None, localns=None, include_extras=False):
    if getattr(obj, "__no_type_check__", False):
        return {}
    result = {}
    if _is_type(obj):
        for base in reversed(obj.__mro__):
            result.update(getattr(base, "__annotations__", {}))
    else:
        result.update(getattr(obj, "__annotations__", {}))
    for key, value in result.items():
        if value is None:
            result[key] = type(None)
        elif isinstance(value, str):
            if localns is not None and value in localns:
                result[key] = localns[value]
            elif globalns is not None and value in globalns:
                result[key] = globalns[value]
            else:
                raise NotImplementedError("string annotations require explicitly supplied names")
        elif not include_extras and get_origin(value) is Annotated:
            result[key] = get_args(value)[0]
    return result


LiteralString = _SpecialForm("LiteralString")
TypeAlias = _SpecialForm("TypeAlias")
TypeGuard = _SpecialForm("TypeGuard")
Required = _SpecialForm("Required")
NotRequired = _SpecialForm("NotRequired")
Unpack = _SpecialForm("Unpack")
Concatenate = _SpecialForm("Concatenate")
AbstractSet = _SpecialForm("AbstractSet")
MutableSet = _SpecialForm("MutableSet")
Collection = _SpecialForm("Collection")
Container = _SpecialForm("Container")
Hashable = _SpecialForm("Hashable")
Sized = _SpecialForm("Sized")
Reversible = _SpecialForm("Reversible")
MappingView = _SpecialForm("MappingView")
KeysView = _SpecialForm("KeysView")
ItemsView = _SpecialForm("ItemsView")
ValuesView = _SpecialForm("ValuesView")
Awaitable = _SpecialForm("Awaitable")
Coroutine = _SpecialForm("Coroutine")
AsyncIterable = _SpecialForm("AsyncIterable")
AsyncIterator = _SpecialForm("AsyncIterator")
AsyncGenerator = _SpecialForm("AsyncGenerator")
ContextManager = _SpecialForm("ContextManager")
AsyncContextManager = _SpecialForm("AsyncContextManager")
ByteString = _SpecialForm("ByteString")
Text = str
FrozenSet = _ContainerForm("FrozenSet", frozenset)
AnyStr = TypeVar("AnyStr", bytes, str)


from collections import (Counter as _Counter, defaultdict as _defaultdict, deque as _deque,
                         ChainMap as _ChainMap, OrderedDict as _OrderedDict, namedtuple as _namedtuple)
Counter = _ContainerForm("Counter", _Counter)
DefaultDict = _ContainerForm("DefaultDict", _defaultdict)
Deque = _ContainerForm("Deque", _deque)
ChainMap = _ContainerForm("ChainMap", _ChainMap)
OrderedDict = _ContainerForm("OrderedDict", _OrderedDict)
from re import Pattern as _Pattern, Match as _Match
Pattern = _ContainerForm("Pattern", _Pattern)
Match = _ContainerForm("Match", _Match)


class TypeVarTuple:
    def __init__(self, name):
        self.__name__ = name

    def __repr__(self):
        return self.__name__

    def __iter__(self):
        yield Unpack[self]


class ParamSpecArgs:
    def __init__(self, origin):
        self.__origin__ = origin

    def __repr__(self):
        return self.__origin__.__name__ + ".args"


class ParamSpecKwargs:
    def __init__(self, origin):
        self.__origin__ = origin

    def __repr__(self):
        return self.__origin__.__name__ + ".kwargs"


class ParamSpec:
    def __init__(self, name, *, bound=None, covariant=False, contravariant=False):
        self.__name__ = name
        self.__bound__ = bound
        self.__covariant__ = covariant
        self.__contravariant__ = contravariant

    @property
    def args(self):
        return ParamSpecArgs(self)

    @property
    def kwargs(self):
        return ParamSpecKwargs(self)

    def __repr__(self):
        return ("+" if self.__covariant__ else "-" if self.__contravariant__ else "~") + self.__name__


class ForwardRef:
    def __init__(self, arg, is_argument=True, module=None, *, is_class=False):
        if not isinstance(arg, str):
            raise TypeError("ForwardRef must be a string")
        self.__forward_arg__, self.__forward_module__ = arg, module
        self.__forward_evaluated__ = False
        self.__forward_value__ = None

    def __repr__(self):
        return "ForwardRef(" + repr(self.__forward_arg__) + ")"

    def __eq__(self, other):
        return isinstance(other, ForwardRef) and self.__forward_arg__ == other.__forward_arg__ and self.__forward_module__ == other.__forward_module__

    def _evaluate(self, globalns, localns, type_params=(), recursive_guard=None):
        for namespace in (localns, globalns):
            if namespace is not None and self.__forward_arg__ in namespace:
                self.__forward_value__ = namespace[self.__forward_arg__]
                self.__forward_evaluated__ = True
                return self.__forward_value__
        raise NameError(self.__forward_arg__)


class TypeAliasType:
    def __init__(self, name, value, *, type_params=()):
        self.__name__, self.__value__, self.__type_params__ = name, value, tuple(type_params)
        self.__parameters__ = self.__type_params__

    def __repr__(self):
        return self.__name__

    def __getitem__(self, parameters):
        return _GenericAlias(self, parameters)


def _named_tuple(typename, fields=None, **kwargs):
    fields = list(kwargs.items()) if fields is None else list(fields)
    cls = _namedtuple(typename, [name for name, tp in fields])
    cls.__annotations__ = dict(fields)
    return cls


class NamedTuple:
    _pyscratch_factory = staticmethod(_named_tuple)

    @classmethod
    def __init_subclass__(cls):
        annotations = dict(cls.__annotations__)
        own = _instance_fields(cls)
        defaults = []
        started = False
        for name in annotations:
            if name in own:
                started = True
                defaults.append(own[name])
            elif started:
                raise TypeError("Non-default named tuple field follows default")
        implementation = _namedtuple(cls.__name__, list(annotations), defaults=defaults, module=cls.__module__)
        for name, value in _instance_fields(implementation).items():
            if name != "__module__" and name not in own:
                setattr(cls, name, value)
        _mark_namedtuple(cls)


def _typed_dict(typename, fields=None, *, total=True, **kwargs):
    fields = kwargs if fields is None else fields
    cls = type(typename, (TypedDict,), {"__annotations__": dict(fields), "__typed_total__": total})
    return cls


class TypedDict:
    _pyscratch_factory = staticmethod(_typed_dict)

    @classmethod
    def __init_subclass__(cls):
        annotations = {}
        required, optional = set(), set()
        for base in cls.__mro__[1:]:
            if getattr(base, "__typed_dict__", False):
                annotations.update(base.__annotations__)
                required.update(base.__required_keys__)
                optional.update(base.__optional_keys__)
        own = dict(cls.__annotations__)
        total = getattr(cls, "__typed_total__", True)
        for key, value in own.items():
            annotations[key] = value
            origin = get_origin(value)
            if origin is Required or origin is not NotRequired and total:
                required.add(key)
                optional.discard(key)
            else:
                optional.add(key)
                required.discard(key)
        cls.__annotations__ = annotations
        cls.__required_keys__, cls.__optional_keys__ = frozenset(required), frozenset(optional)
        cls.__total__ = total
        cls.__typed_dict__ = True
        cls._pyscratch_factory = dict


def is_typeddict(tp):
    return _is_type(tp) and bool(getattr(tp, "__typed_dict__", False))


class Protocol(Generic):
    @classmethod
    def __init_subclass__(cls):
        cls._is_protocol = Protocol in cls.__bases__


def runtime_checkable(cls):
    if not getattr(cls, "_is_protocol", False):
        raise TypeError("runtime_checkable requires a protocol")
    attrs = set()
    for base in cls.__mro__:
        if base not in (object, Protocol, Generic):
            attrs.update(name for name in _instance_fields(base) if not name.startswith("_") or name in ("__abs__", "__bytes__", "__complex__", "__float__", "__index__", "__int__", "__round__", "__iter__", "__len__", "__call__"))
            attrs.update(getattr(base, "__annotations__", {}))
    cls._pyscratch_protocol_attrs = tuple(sorted(attrs))
    cls._is_runtime_protocol = True
    return cls


class SupportsAbs(Protocol):
    def __abs__(self): raise NotImplementedError


class SupportsBytes(Protocol):
    def __bytes__(self): raise NotImplementedError


class SupportsComplex(Protocol):
    def __complex__(self): raise NotImplementedError


class SupportsFloat(Protocol):
    def __float__(self): raise NotImplementedError


class SupportsIndex(Protocol):
    def __index__(self): raise NotImplementedError


class SupportsInt(Protocol):
    def __int__(self): raise NotImplementedError


class SupportsRound(Protocol):
    def __round__(self, ndigits=0): raise NotImplementedError


for _protocol in (SupportsAbs, SupportsBytes, SupportsComplex, SupportsFloat, SupportsIndex, SupportsInt, SupportsRound):
    _method = next(name for name in _instance_fields(_protocol) if name in ("__abs__","__bytes__","__complex__","__float__","__index__","__int__","__round__"))
    _protocol._pyscratch_protocol_attrs = (_method,)
    _protocol._is_runtime_protocol = True


_overload_registry = {}


def overload(function):
    key = (function.__module__, function.__qualname__)
    _overload_registry.setdefault(key, []).append(function)
    def unavailable(*args, **kwargs):
        raise NotImplementedError("overload declarations cannot be called")
    return unavailable


def get_overloads(func):
    return list(_overload_registry.get((func.__module__, func.__qualname__), []))


def clear_overloads():
    _overload_registry.clear()


def no_type_check_decorator(decorator):
    def wrapped(*args, **kwargs):
        return no_type_check(decorator(*args, **kwargs))
    return wrapped


def reveal_type(obj, /):
    import sys
    sys.stderr.write("Runtime type is " + repr(type(obj).__name__) + "\n")
    return obj


def dataclass_transform(*, eq_default=True, order_default=False, kw_only_default=False, frozen_default=False, field_specifiers=(), **kwargs):
    def apply(obj):
        obj.__dataclass_transform__ = dict(eq_default=eq_default, order_default=order_default,
            kw_only_default=kw_only_default, frozen_default=frozen_default, field_specifiers=field_specifiers, kwargs=kwargs)
        return obj
    return apply


def _abstract_io(method):
    method.__isabstractmethod__ = True
    return method


class _IOAlias(_GenericAlias):
    def __repr__(self):
        return "typing." + super().__repr__()


class IO(Generic):
    __parameters__ = (AnyStr,)
    __orig_bases__ = (_GenericAlias(Generic, (AnyStr,)),)

    @classmethod
    def __class_getitem__(cls, item):
        if not cls.__parameters__:
            raise TypeError('this IO class is not generic')
        if isinstance(item, tuple):
            if len(item) != 1:
                raise TypeError('IO requires exactly one type argument')
            item = item[0]
        return _IOAlias(cls, (item,))
    __slots__ = ()

    @property
    @_abstract_io
    def mode(self) -> str:
        pass

    @property
    @_abstract_io
    def name(self) -> str:
        pass

    @_abstract_io
    def close(self) -> None:
        pass

    @property
    @_abstract_io
    def closed(self) -> bool:
        pass

    @_abstract_io
    def fileno(self) -> int:
        pass

    @_abstract_io
    def flush(self) -> None:
        pass

    @_abstract_io
    def isatty(self) -> bool:
        pass

    @_abstract_io
    def read(self, n: int=-1) -> AnyStr:
        pass

    @_abstract_io
    def readable(self) -> bool:
        pass

    @_abstract_io
    def readline(self, limit: int=-1) -> AnyStr:
        pass

    @_abstract_io
    def readlines(self, hint: int=-1) -> List[AnyStr]:
        pass

    @_abstract_io
    def seek(self, offset: int, whence: int=0) -> int:
        pass

    @_abstract_io
    def seekable(self) -> bool:
        pass

    @_abstract_io
    def tell(self) -> int:
        pass

    @_abstract_io
    def truncate(self, size: int=None) -> int:
        pass

    @_abstract_io
    def writable(self) -> bool:
        pass

    @_abstract_io
    def write(self, s: AnyStr) -> int:
        pass

    @_abstract_io
    def writelines(self, lines: List[AnyStr]) -> None:
        pass

    @_abstract_io
    def __enter__(self) -> 'IO[AnyStr]':
        pass

    @_abstract_io
    def __exit__(self, type, value, traceback) -> None:
        pass

class BinaryIO(IO):
    __parameters__ = ()
    __orig_bases__ = (IO[bytes],)
    __slots__ = ()

    @_abstract_io
    def write(self, s: bytes) -> int:
        pass

    @_abstract_io
    def __enter__(self) -> 'BinaryIO':
        pass

class TextIO(IO):
    __parameters__ = ()
    __orig_bases__ = (IO[str],)
    __slots__ = ()

    @property
    @_abstract_io
    def buffer(self) -> BinaryIO:
        pass

    @property
    @_abstract_io
    def encoding(self) -> str:
        pass

    @property
    @_abstract_io
    def errors(self) -> Optional[str]:
        pass

    @property
    @_abstract_io
    def line_buffering(self) -> bool:
        pass

    @property
    @_abstract_io
    def newlines(self) -> Any:
        pass

    @_abstract_io
    def __enter__(self) -> 'TextIO':
        pass
