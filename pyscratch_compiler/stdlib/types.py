_repr_in_use = set()


class SimpleNamespace:
    def __init__(self, /, **kwargs):
        for name, value in kwargs.items():
            setattr(self, name, value)

    def __repr__(self):
        handle = id(self)
        if handle in _repr_in_use:
            return "namespace(...)"
        _repr_in_use.add(handle)
        try:
            return "namespace(" + ", ".join(key + "=" + repr(value) for key, value in _instance_fields(self).items()) + ")"
        finally:
            _repr_in_use.remove(handle)

    def __eq__(self, other):
        if isinstance(other, SimpleNamespace):
            return _instance_fields(self) == _instance_fields(other)
        return NotImplemented


class MappingProxyType:
    def __init__(self, mapping, /):
        if not hasattr(mapping, "keys"):
            raise TypeError("mappingproxy requires a mapping")
        self._mapping = mapping

    def __getitem__(self, key):
        return self._mapping[key]

    def __iter__(self):
        return iter(self._mapping)

    def __contains__(self, key):
        return key in self._mapping

    def __len__(self):
        return len(self._mapping)

    def __eq__(self, other):
        return self._mapping == (other._mapping if isinstance(other, MappingProxyType) else other)

    def __repr__(self):
        return "mappingproxy(" + repr(self._mapping) + ")"

    def __str__(self):
        return str(self._mapping)

    def copy(self):
        return self._mapping.copy()

    def keys(self):
        return self._mapping.keys()

    def values(self):
        return self._mapping.values()

    def items(self):
        return self._mapping.items()

    def get(self, key, default=None, /):
        return self._mapping.get(key, default)


def resolve_bases(bases):
    resolved = []
    modified = False
    for base in bases:
        if isinstance(base, type):
            resolved.append(base)
        else:
            method = getattr(base, "__mro_entries__", None)
            if method is None:
                resolved.append(base)
            else:
                entries = method(bases)
                if not isinstance(entries, tuple):
                    raise TypeError("__mro_entries__ must return a tuple")
                resolved.extend(entries)
                modified = True
    return tuple(resolved) if modified else bases


GenericAlias = _GenericAlias
UnionType = _TypeUnion
NoneType = type(None)


FunctionType = LambdaType = function
MethodType = method
GeneratorType = generator
ModuleType = module
CodeType = code
FrameType = frame
TracebackType = traceback
MethodDescriptorType = method_descriptor
BuiltinFunctionType = BuiltinMethodType = builtin_function_or_method


def prepare_class(name, bases=(), kwds=None):
    kwds = {} if kwds is None else dict(kwds)
    meta = kwds.pop("metaclass", type)
    if meta is not type:
        prepare = getattr(meta, "__prepare__", None)
        namespace = prepare(name, bases, **kwds) if prepare is not None else {}
    else:
        namespace = {}
    return meta, namespace, kwds


def new_class(name, bases=(), kwds=None, exec_body=None):
    resolved = resolve_bases(bases)
    meta, namespace, options = prepare_class(name, resolved, kwds)
    if exec_body is not None:
        exec_body(namespace)
    if resolved is not bases:
        namespace["__orig_bases__"] = bases
    if options:
        raise NotImplementedError("custom metaclass options are not supported")
    return meta(name, resolved, namespace)


def get_original_bases(cls):
    return getattr(cls, "__orig_bases__", cls.__bases__)


class DynamicClassAttribute:
    def __init__(self, fget=None, fset=None, fdel=None, doc=None):
        self.fget, self.fset, self.fdel = fget, fset, fdel
        self.__doc__ = doc if doc is not None else getattr(fget, "__doc__", None)

    def __get__(self, obj, owner=None):
        if obj is None or self.fget is None:
            raise AttributeError
        return self.fget(obj)

    def __set__(self, obj, value):
        if self.fset is None:
            raise AttributeError("can't set attribute")
        self.fset(obj, value)

    def __delete__(self, obj):
        if self.fdel is None:
            raise AttributeError("can't delete attribute")
        self.fdel(obj)

    def getter(self, func):
        return type(self)(func, self.fset, self.fdel, self.__doc__)

    def setter(self, func):
        return type(self)(self.fget, func, self.fdel, self.__doc__)

    def deleter(self, func):
        return type(self)(self.fget, self.fset, func, self.__doc__)

EllipsisType = type(Ellipsis)
NotImplementedType = type(NotImplemented)
