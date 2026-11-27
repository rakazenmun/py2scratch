_missing = object()


def reduce(function, iterable, initial=_missing, /):
    iterator = iter(iterable)
    if initial is _missing:
        initial = next(iterator, _missing)
        if initial is _missing:
            raise TypeError("reduce of empty iterable with no initial value")
    for item in iterator:
        initial = function(initial, item)
    return initial


class _CacheInfo:
    def __init__(self, hits, misses, maxsize, currsize):
        self.hits = hits
        self.misses = misses
        self.maxsize = maxsize
        self.currsize = currsize

    def __iter__(self):
        return iter((self.hits, self.misses, self.maxsize, self.currsize))

    def __len__(self):
        return 4

    def __getitem__(self, index):
        return (self.hits, self.misses, self.maxsize, self.currsize)[index]


def _wrap_cache(function, maxsize, typed):
    entries = {}
    hits = 0
    misses = 0

    def wrapped(*args, **kwargs):
        nonlocal hits, misses
        if maxsize == 0:
            misses += 1
            return function(*args, **kwargs)
        keywords = tuple(kwargs.items())
        key = (args, keywords)
        if typed:
            key = key + (tuple(type(value) for value in args), tuple(type(value) for value in kwargs.values()))
        elif not kwargs and len(args) == 1 and (type(args[0]) is int or type(args[0]) is str):
            key = args[0]
        if key in entries:
            hits += 1
            if maxsize is None:
                return entries[key]
            value = entries.pop(key)
            entries[key] = value
            return value
        misses += 1
        value = function(*args, **kwargs)
        if key not in entries:
            if maxsize is not None and len(entries) >= maxsize:
                entries.pop(next(iter(entries)))
            entries[key] = value
        return value

    def cache_info():
        return _CacheInfo(hits, misses, maxsize, len(entries))

    def cache_clear():
        nonlocal hits, misses
        entries.clear()
        hits, misses = 0, 0

    def cache_parameters():
        return {"maxsize": maxsize, "typed": typed}

    wrapped.cache_info = cache_info
    wrapped.cache_clear = cache_clear
    wrapped.cache_parameters = cache_parameters
    wrapped.__wrapped__ = function
    return wrapped


def lru_cache(maxsize=128, typed=False):
    if maxsize is not None and not isinstance(maxsize, int):
        if not callable(maxsize):
            raise TypeError("maxsize must be an integer, None, or a callable")
        return _wrap_cache(maxsize, 128, typed)
    if maxsize is not None and maxsize < 0:
        maxsize = 0

    def decorate(function):
        if not callable(function):
            raise TypeError("expected a callable")
        return _wrap_cache(function, maxsize, typed)

    return decorate


def cache(user_function, /):
    return lru_cache(None)(user_function)


def cmp_to_key(mycmp, /):
    class Key:
        def __init__(self, obj):
            self.obj = obj

        def __lt__(self, other):
            return mycmp(self.obj, other.obj) < 0

        def __gt__(self, other):
            return mycmp(self.obj, other.obj) > 0

        def __eq__(self, other):
            return mycmp(self.obj, other.obj) == 0

        def __le__(self, other):
            return mycmp(self.obj, other.obj) <= 0

        def __ge__(self, other):
            return mycmp(self.obj, other.obj) >= 0

        def __ne__(self, other):
            return mycmp(self.obj, other.obj) != 0

    return Key


class partial:
    def __init__(self, func, /, *args, **keywords):
        if not callable(func):
            raise TypeError("expected a callable")
        self.func = func
        self.args = args
        self.keywords = keywords

    def __call__(self, /, *args, **keywords):
        options = self.keywords.copy()
        options.update(keywords)
        return self.func(*(self.args + args), **options)


WRAPPER_ASSIGNMENTS = ("__module__", "__name__", "__qualname__", "__doc__", "__annotations__", "__type_params__")
WRAPPER_UPDATES = ("__dict__",)


def update_wrapper(wrapper, wrapped, assigned=WRAPPER_ASSIGNMENTS, updated=WRAPPER_UPDATES):
    for name in assigned:
        try:
            value = getattr(wrapped, name)
        except AttributeError:
            continue
        setattr(wrapper, name, value)
    for name in updated:
        if name == "__dict__":
            for key, value in _instance_fields(wrapped).items():
                setattr(wrapper, key, value)
        else:
            getattr(wrapper, name).update(getattr(wrapped, name, {}))
    wrapper.__wrapped__ = wrapped
    return wrapper


def wraps(wrapped, assigned=WRAPPER_ASSIGNMENTS, updated=WRAPPER_UPDATES):
    return partial(update_wrapper, wrapped=wrapped, assigned=assigned, updated=updated)


def total_ordering(cls):
    own = _instance_fields(cls)
    roots = [name for name in ("__lt__", "__le__", "__gt__", "__ge__") if name in own or hasattr(cls, name)]
    if not roots:
        raise ValueError("must define an ordering operation")
    root = roots[0]

    def generate(target):
        def compare(self, other):
            result = getattr(self, root)(other)
            if result is NotImplemented:
                return NotImplemented
            equal = self == other
            if root == "__lt__":
                if target == "__le__":
                    return result or equal
                if target == "__gt__":
                    return not result and not equal
                return not result
            if root == "__le__":
                if target == "__lt__":
                    return result and not equal
                if target == "__gt__":
                    return not result
                return not result or equal
            if root == "__gt__":
                if target == "__ge__":
                    return result or equal
                if target == "__lt__":
                    return not result and not equal
                return not result
            if target == "__gt__":
                return result and not equal
            if target == "__lt__":
                return not result
            return not result or equal
        return compare

    for target in ("__lt__", "__le__", "__gt__", "__ge__"):
        if target not in roots:
            setattr(cls, target, generate(target))
    return cls


class cached_property:
    def __init__(self, function):
        self.func = function
        self.attrname = None
        self.__doc__ = getattr(function, "__doc__", None)

    def __set_name__(self, owner, name):
        if self.attrname is not None and self.attrname != name:
            raise TypeError("cannot assign cached_property to two different names")
        self.attrname = name

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        if self.attrname is None:
            raise TypeError("cached_property has no assigned name")
        values = _instance_fields(instance)
        if self.attrname in values:
            return values[self.attrname]
        value = self.func(instance)
        setattr(instance, self.attrname, value)
        return value


class partialmethod:
    def __init__(self, func, /, *args, **keywords):
        if isinstance(func, partialmethod):
            merged = func.keywords.copy()
            merged.update(keywords)
            self.func = func.func
            self.args = func.args + args
            self.keywords = merged
        else:
            if not callable(func):
                raise TypeError("partialmethod expects a callable")
            self.func, self.args, self.keywords = func, args, keywords

    def __get__(self, instance, owner=None):
        if instance is None:
            def unbound(subject, *args, **kwargs):
                return partial(self.func, subject, *self.args, **self.keywords)(*args, **kwargs)
            return unbound
        return partial(self.func, instance, *self.args, **self.keywords)


def singledispatch(function):
    from types import MappingProxyType
    from typing import get_args
    registry = {object: function}

    def dispatch(cls):
        if cls in registry:
            return registry[cls]
        for base in getattr(cls, "__mro__", ()):
            if base in registry and base is not object:
                return registry[base]
        for base in registry:
            if base is not object and issubclass(cls, base):
                return registry[base]
        return registry[object]

    def register(cls, func=None):
        if func is None and not _is_type(cls) and not get_args(cls):
            candidate = cls
            annotations = getattr(candidate, "__annotations__", {})
            if not annotations:
                raise TypeError("registered function needs a type annotation")
            cls = next(iter(annotations.values()))
            func = candidate
        if func is None:
            return lambda target: register(cls, target)
        if not _is_type(cls):
            members = get_args(cls)
            if not members or not all(_is_type(member) for member in members):
                raise TypeError("registered dispatch key must be a type")
            for member in members:
                registry[member] = func
        else:
            registry[cls] = func
        return func

    def wrapper(*args, **kwargs):
        if not args:
            raise TypeError("dispatch requires a positional argument")
        return dispatch(type(args[0]))(*args, **kwargs)

    def clear_cache():
        pass

    wrapper.register = register
    wrapper.dispatch = dispatch
    wrapper.registry = MappingProxyType(registry)
    wrapper._clear_cache = clear_cache
    return update_wrapper(wrapper, function)


class singledispatchmethod:
    def __init__(self, function):
        self.func = function
        self.dispatcher = singledispatch(function)

    def register(self, cls, method=None):
        return self.dispatcher.register(cls, method)

    def __get__(self, instance, owner=None):
        def method(*args, **kwargs):
            if instance is None:
                if len(args) < 2:
                    raise TypeError("dispatch requires an instance and an argument")
                return self.dispatcher.dispatch(type(args[1]))(*args, **kwargs)
            if not args:
                raise TypeError("dispatch requires an argument")
            return self.dispatcher.dispatch(type(args[0]))(instance, *args, **kwargs)
        method.register = self.register
        return update_wrapper(method, self.func)
