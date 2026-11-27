from copy import deepcopy as _deepcopy
from typing import ClassVar as _ClassVar, get_origin as _get_origin
from types import MappingProxyType as _MappingProxyType


class _Missing:
    pass


MISSING = _Missing()


class _KwOnly:
    pass


KW_ONLY = _KwOnly()


class FrozenInstanceError(AttributeError):
    pass


class InitVar:
    def __init__(self, type):
        self.type = type

    @classmethod
    def __class_getitem__(cls, type):
        return cls(type)

    def __repr__(self):
        value = self.type.__name__ if isinstance(self.type, type) else repr(self.type)
        return "dataclasses.InitVar[" + value + "]"


class _DataclassParams:
    def __init__(self, init, repr, eq, order, unsafe_hash, frozen):
        self.init, self.repr, self.eq = init, repr, eq
        self.order, self.unsafe_hash, self.frozen = order, unsafe_hash, frozen


class Field:
    def __init__(self, default=MISSING, default_factory=MISSING, init=True, repr=True, hash=None, compare=True, metadata=None, kw_only=MISSING):
        if default is not MISSING and default_factory is not MISSING:
            raise ValueError("cannot specify both default and default_factory")
        self.name = None
        self.type = None
        self.default = default
        self.default_factory = default_factory
        self.init = init
        self.repr = repr
        self.hash = hash
        self.compare = compare
        self.metadata = _MappingProxyType({} if metadata is None else metadata)
        self.kw_only = kw_only
        self._field_type = "field"

    def __repr__(self):
        return "Field(name=" + repr(self.name) + ",type=" + repr(self.type) + ",default=" + repr(self.default) + ",default_factory=" + repr(self.default_factory) + ",init=" + repr(self.init) + ",repr=" + repr(self.repr) + ",hash=" + repr(self.hash) + ",compare=" + repr(self.compare) + ",metadata=" + repr(self.metadata) + ",kw_only=" + repr(self.kw_only) + ",_field_type=" + repr(self._field_type) + ")"


def field(*, default=MISSING, default_factory=MISSING, init=True, repr=True, hash=None, compare=True, metadata=None, kw_only=MISSING):
    return Field(default, default_factory, init, repr, hash, compare, metadata, kw_only)


def _field_value(instance, info, values):
    if info.name in values:
        return values.pop(info.name)
    if info.default_factory is not MISSING:
        return info.default_factory()
    if info.default is not MISSING:
        return info.default
    raise TypeError("missing required argument: " + info.name)


def _initializer(field_list, frozen=False, slots=False):
    init_fields = [info for info in field_list if info._field_type != "classvar"]
    positional = [info for info in init_fields if info.init and not info.kw_only]

    def initialize(self, *args, **kwargs):
        if len(args) > len(positional):
            raise TypeError("too many positional arguments")
        for info, value in zip(positional, args):
            if info.name in kwargs:
                raise TypeError("multiple values for " + info.name)
            kwargs[info.name] = value
        initvars = []
        for info in init_fields:
            if info._field_type == "initvar":
                if info.init:
                    initvars.append(_field_value(self, info, kwargs))
            elif info.init:
                value = _field_value(self, info, kwargs)
                if frozen:
                    object.__setattr__(self, info.name, value)
                else:
                    setattr(self, info.name, value)
            elif info.default_factory is not MISSING or slots and info.default is not MISSING:
                value = info.default_factory() if info.default_factory is not MISSING else info.default
                if frozen:
                    object.__setattr__(self, info.name, value)
                else:
                    setattr(self, info.name, value)
        if kwargs:
            raise TypeError("unexpected argument: " + next(iter(kwargs)))
        post = getattr(self, "__post_init__", None)
        if post is not None:
            post(*initvars)
    return initialize


def _record_hash(self):
    return hash(tuple(getattr(self, info.name) for info in fields(self) if (info.compare if info.hash is None else info.hash)))


def _frozen_methods(cls, records):
    field_names = tuple(info.name for info in records if info._field_type == "field")

    def assign(self, name, value):
        if type(self) is cls or name in field_names:
            raise FrozenInstanceError("cannot assign to field " + repr(name))
        object.__setattr__(self, name, value)

    def remove(self, name):
        if type(self) is cls or name in field_names:
            raise FrozenInstanceError("cannot delete field " + repr(name))
        object.__delattr__(self, name)
    return assign, remove


def _annotation_kind(annotation):
    if annotation is KW_ONLY:
        return "kwonly"
    if annotation is _ClassVar or _get_origin(annotation) is _ClassVar:
        return "classvar"
    if annotation is InitVar or isinstance(annotation, InitVar):
        return "initvar"
    if isinstance(annotation, str):
        head = annotation.split("[", 1)[0].strip().split(".")[-1]
        if head == "KW_ONLY":
            return "kwonly"
        if head == "ClassVar":
            return "classvar"
        if head == "InitVar":
            return "initvar"
    return "field"


def _field_tuple(instance):
    return tuple(getattr(instance, info.name) for info in fields(instance) if info.compare)


def _equals(self, other):
    if type(self) is type(other):
        return _field_tuple(self) == _field_tuple(other)
    return NotImplemented


def _lt(self, other):
    if type(self) is type(other):
        return _field_tuple(self) < _field_tuple(other)
    return NotImplemented


def _le(self, other):
    if type(self) is type(other):
        return _field_tuple(self) <= _field_tuple(other)
    return NotImplemented


def _gt(self, other):
    if type(self) is type(other):
        return _field_tuple(self) > _field_tuple(other)
    return NotImplemented


def _ge(self, other):
    if type(self) is type(other):
        return _field_tuple(self) >= _field_tuple(other)
    return NotImplemented


_running_repr = set()


def _record_repr(self):
    address = id(self)
    if address in _running_repr:
        return "..."
    _running_repr.add(address)
    try:
        return type(self).__qualname__ + "(" + ", ".join(info.name + "=" + repr(getattr(self, info.name)) for info in fields(self) if info.repr) + ")"
    finally:
        _running_repr.remove(address)


def _decorate(cls, init, repr, eq, order, kw_only, match_args, unsafe_hash, frozen, slots):
    own = _instance_fields(cls)
    records = {}
    bases = []
    for base in reversed(cls.__mro__[1:]):
        if hasattr(base, "__dataclass_fields__"):
            bases.append(base)
            records.update(getattr(base, "__dataclass_fields__"))
    if any(base.__dataclass_params__.frozen != frozen for base in bases):
        raise TypeError("cannot inherit frozen and non-frozen dataclasses")
    annotations = own.get("__annotations__", {})
    kw_marker = False
    for name, annotation in annotations.items():
        kind = _annotation_kind(annotation)
        if kind == "kwonly":
            if kw_marker:
                raise TypeError("KW_ONLY may only be specified once")
            kw_marker, kw_only = True, True
            continue
        value = own.get(name, getattr(cls, name, MISSING))
        info = value if isinstance(value, Field) else Field(default=value)
        info.name, info.type, info._field_type = name, annotation, kind
        if info.kw_only is MISSING:
            info.kw_only = kw_only if kind != "classvar" else MISSING
        elif kind == "classvar":
            raise TypeError("ClassVar fields cannot be keyword-only")
        if kind != "field" and info.default_factory is not MISSING:
            raise TypeError("ClassVar and InitVar cannot have default factories")
        if kind == "field" and isinstance(info.default, (list, dict, set)):
            raise ValueError("mutable default requires a default_factory")
        if isinstance(value, Field):
            if info.default is MISSING:
                if name in own:
                    delattr(cls, name)
            else:
                setattr(cls, name, info.default)
        records[name] = info
    field_list = list(records.values())
    default_seen = False
    for info in field_list:
        if info.init and not info.kw_only and info._field_type != "classvar":
            if info.default is not MISSING or info.default_factory is not MISSING:
                default_seen = True
            elif default_seen:
                raise TypeError("non-default field follows default field")
    cls.__dataclass_fields__ = records
    cls.__dataclass_params__ = _DataclassParams(init, repr, eq, order, unsafe_hash, frozen)
    if init and "__init__" not in own:
        cls.__init__ = _initializer(field_list, frozen, slots)
    if repr and "__repr__" not in own:
        cls.__repr__ = _record_repr
    if eq and "__eq__" not in own:
        cls.__eq__ = _equals
    if order:
        for name in ("__lt__", "__le__", "__gt__", "__ge__"):
            if name in own:
                raise TypeError("cannot overwrite comparison method")
        cls.__lt__, cls.__le__, cls.__gt__, cls.__ge__ = _lt, _le, _gt, _ge
    if unsafe_hash:
        if "__hash__" in own:
            raise TypeError("cannot overwrite __hash__")
        cls.__hash__ = _record_hash
    elif "__hash__" not in own:
        if eq and frozen:
            cls.__hash__ = _record_hash
        elif eq:
            cls.__hash__ = None
    if frozen:
        if "__setattr__" in own or "__delattr__" in own:
            raise TypeError("cannot overwrite frozen dataclass attribute hooks")
        cls.__setattr__, cls.__delattr__ = _frozen_methods(cls, field_list)
    if match_args and "__match_args__" not in own:
        cls.__match_args__ = tuple(info.name for info in field_list if info.init and not info.kw_only and info._field_type != "classvar")
    if slots:
        if "__slots__" in own:
            raise TypeError("already specifies __slots__")
        inherited_slots = []
        for base in cls.__mro__[1:]:
            value = getattr(base, "__slots__", ())
            inherited_slots.extend([value] if isinstance(value, str) else value)
        slot_names = tuple(info.name for info in field_list if info._field_type == "field" and info.name not in inherited_slots)
        cls.__slots__ = slot_names
        if all(base is object or getattr(base, "_pyscratch_slots", None) is not None for base in cls.__mro__[1:]):
            cls._pyscratch_slots = tuple(inherited_slots) + slot_names
        else:
            cls._pyscratch_slots = None
        for name in slot_names:
            if name in _instance_fields(cls):
                delattr(cls, name)
    else:
        cls._pyscratch_slots = None
    return cls


def dataclass(cls=None, /, *, init=True, repr=True, eq=True, order=False, unsafe_hash=False, frozen=False, match_args=True, kw_only=False, slots=False, weakref_slot=False):
    if weakref_slot and not slots:
        raise TypeError("weakref_slot requires slots")
    if weakref_slot:
        raise NotImplementedError("weak references are unavailable in Scratch")
    if order and not eq:
        raise ValueError("eq must be true when order is true")

    def wrap(target):
        return _decorate(target, init, repr, eq, order, kw_only, match_args, unsafe_hash, frozen, slots)

    return wrap if cls is None else wrap(cls)


def fields(class_or_instance):
    cls = class_or_instance if _is_type(class_or_instance) else type(class_or_instance)
    if not hasattr(cls, "__dataclass_fields__"):
        raise TypeError("fields requires a dataclass")
    return tuple(info for info in cls.__dataclass_fields__.values() if info._field_type == "field")


def is_dataclass(obj):
    return hasattr(obj if _is_type(obj) else type(obj), "__dataclass_fields__")


def _convert(value, factory, dictionary):
    if is_dataclass(value) and not _is_type(value):
        pairs = [(info.name, _convert(getattr(value, info.name), factory, dictionary)) for info in fields(value)]
        return factory(pairs) if dictionary else factory(item for name, item in pairs)
    if isinstance(value, list):
        return [_convert(item, factory, dictionary) for item in value]
    if isinstance(value, tuple):
        return tuple(_convert(item, factory, dictionary) for item in value)
    if isinstance(value, dict):
        return {_convert(key, factory, dictionary): _convert(item, factory, dictionary) for key, item in value.items()}
    return _deepcopy(value)


def asdict(obj, *, dict_factory=dict):
    if _is_type(obj) or not is_dataclass(obj):
        raise TypeError("asdict requires a dataclass instance")
    return _convert(obj, dict_factory, True)


def astuple(obj, *, tuple_factory=tuple):
    if _is_type(obj) or not is_dataclass(obj):
        raise TypeError("astuple requires a dataclass instance")
    return _convert(obj, tuple_factory, False)


def replace(obj, /, **changes):
    if not is_dataclass(obj) or _is_type(obj):
        raise TypeError("replace requires a dataclass instance")
    for info in obj.__dataclass_fields__.values():
        if info._field_type == "classvar":
            continue
        if not info.init:
            if info.name in changes:
                raise ValueError("cannot replace init=False field")
        elif info.name not in changes:
            if info._field_type == "initvar" and info.default is MISSING:
                raise ValueError("InitVar " + info.name + " must be specified")
            changes[info.name] = getattr(obj, info.name)
    return type(obj)(**changes)


def make_dataclass(cls_name, fields, *, bases=(), namespace=None, init=True, repr=True, eq=True, order=False, unsafe_hash=False, frozen=False, match_args=True, kw_only=False, slots=False, weakref_slot=False):
    attributes = {} if namespace is None else dict(namespace)
    annotations = {}
    for item in fields:
        if isinstance(item, str):
            name, annotation = item, object
        elif len(item) == 2:
            name, annotation = item
        else:
            name, annotation, default = item
            attributes[name] = default
        if name in annotations:
            raise TypeError("duplicate field")
        annotations[name] = annotation
    attributes["__annotations__"] = annotations
    cls = type(cls_name, bases, attributes)
    return dataclass(cls, init=init, repr=repr, eq=eq, order=order, unsafe_hash=unsafe_hash, frozen=frozen, match_args=match_args, kw_only=kw_only, slots=slots, weakref_slot=weakref_slot)
