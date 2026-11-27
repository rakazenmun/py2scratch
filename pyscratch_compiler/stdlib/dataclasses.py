from copy import deepcopy as _deepcopy
from typing import ClassVar as _ClassVar, get_origin as _get_origin


class _Missing:
    pass


MISSING = _Missing()


class _KwOnly:
    pass


KW_ONLY = _KwOnly()


class FrozenInstanceError(AttributeError):
    pass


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
        self.metadata = {} if metadata is None else dict(metadata)
        self.kw_only = kw_only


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


def _initializer(field_list):
    positional = [info for info in field_list if info.init and not info.kw_only]

    def initialize(self, *args, **kwargs):
        if len(args) > len(positional):
            raise TypeError("too many positional arguments")
        for info, value in zip(positional, args):
            if info.name in kwargs:
                raise TypeError("multiple values for " + info.name)
            kwargs[info.name] = value
        for info in field_list:
            if info.init:
                setattr(self, info.name, _field_value(self, info, kwargs))
            elif info.default_factory is not MISSING:
                setattr(self, info.name, info.default_factory())
        if kwargs:
            raise TypeError("unexpected argument: " + next(iter(kwargs)))
        post = getattr(self, "__post_init__", None)
        if post is not None:
            post()
    return initialize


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


def _decorate(cls, init, repr, eq, order, kw_only, match_args):
    own = _instance_fields(cls)
    records = {}
    for base in reversed(cls.__mro__[1:]):
        records.update(getattr(base, "__dataclass_fields__", {}))
    annotations = own.get("__annotations__", {})
    for name, annotation in annotations.items():
        if annotation is KW_ONLY:
            kw_only = True
            continue
        if annotation is _ClassVar or _get_origin(annotation) is _ClassVar:
            continue
        value = own.get(name, getattr(cls, name, MISSING))
        info = value if isinstance(value, Field) else Field(default=value)
        info.name, info.type = name, annotation
        if info.kw_only is MISSING:
            info.kw_only = kw_only
        if isinstance(info.default, (list, dict, set)):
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
        if info.init and not info.kw_only:
            if info.default is not MISSING or info.default_factory is not MISSING:
                default_seen = True
            elif default_seen:
                raise TypeError("non-default field follows default field")
    cls.__dataclass_fields__ = records
    if init and "__init__" not in own:
        cls.__init__ = _initializer(field_list)
    if repr and "__repr__" not in own:
        cls.__repr__ = _record_repr
    if eq and "__eq__" not in own:
        cls.__eq__ = _equals
    if order:
        for name in ("__lt__", "__le__", "__gt__", "__ge__"):
            if name in own:
                raise TypeError("cannot overwrite comparison method")
        cls.__lt__, cls.__le__, cls.__gt__, cls.__ge__ = _lt, _le, _gt, _ge
    if match_args and "__match_args__" not in own:
        cls.__match_args__ = tuple(info.name for info in field_list if info.init and not info.kw_only)
    return cls


def dataclass(cls=None, /, *, init=True, repr=True, eq=True, order=False, unsafe_hash=False, frozen=False, match_args=True, kw_only=False, slots=False, weakref_slot=False):
    if frozen or unsafe_hash or slots or weakref_slot:
        raise NotImplementedError("frozen, hash and slot options require additional runtime support")
    if order and not eq:
        raise ValueError("eq must be true when order is true")

    def wrap(target):
        return _decorate(target, init, repr, eq, order, kw_only, match_args)

    return wrap if cls is None else wrap(cls)


def fields(class_or_instance):
    cls = class_or_instance if _is_type(class_or_instance) else type(class_or_instance)
    if not hasattr(cls, "__dataclass_fields__"):
        raise TypeError("fields requires a dataclass")
    return tuple(cls.__dataclass_fields__.values())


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
    for info in fields(obj):
        if not info.init:
            if info.name in changes:
                raise ValueError("cannot replace init=False field")
        elif info.name not in changes:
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
