_missing = object()


class deque:
    def __init__(self, iterable=(), maxlen=None):
        if maxlen is not None:
            if not isinstance(maxlen, int):
                raise TypeError("maxlen must be an integer")
            if maxlen < 0:
                raise ValueError("maxlen must be nonnegative")
        self._maxlen = maxlen
        self._values = []
        self._version = 0
        self.extend(iterable)

    @property
    def maxlen(self):
        return self._maxlen

    def __len__(self):
        return len(self._values)

    def __getitem__(self, index):
        if not isinstance(index, int):
            raise TypeError("deque indices must be integers")
        return self._values[index]

    def __setitem__(self, index, value):
        if not isinstance(index, int):
            raise TypeError("deque indices must be integers")
        self._values[index] = value

    def __delitem__(self, index):
        if not isinstance(index, int):
            raise TypeError("deque indices must be integers")
        del self._values[index]
        self._version += 1

    def __contains__(self, value):
        return value in self._values

    def __iter__(self):
        return self._iterate(self._version)

    def _iterate(self, version):
        for value in self._values:
            if version != self._version:
                raise RuntimeError("deque mutated during iteration")
            yield value
        if version != self._version:
            raise RuntimeError("deque mutated during iteration")

    def __eq__(self, other):
        return isinstance(other, deque) and self._values == other._values

    def append(self, value, /):
        self._values.append(value)
        if self.maxlen is not None and len(self._values) > self.maxlen:
            self._values._popleft()
        self._version += 1

    def appendleft(self, value, /):
        self._values._appendleft(value)
        if self.maxlen is not None and len(self._values) > self.maxlen:
            self._values.pop()
        self._version += 1

    def pop(self):
        value = self._values.pop()
        self._version += 1
        return value

    def popleft(self):
        value = self._values._popleft()
        self._version += 1
        return value

    def extend(self, iterable, /):
        if iterable is self:
            iterable = self._values.copy()
        for value in iterable:
            self.append(value)

    def extendleft(self, iterable, /):
        if iterable is self:
            iterable = self._values.copy()
        for value in iterable:
            self.appendleft(value)

    def clear(self):
        if self._values:
            self._values.clear()
            self._version += 1

    def copy(self):
        return deque(self._values, self.maxlen)

    def count(self, value, /):
        return self._values.count(value)

    def index(self, value, start=0, stop=None, /):
        return self._values.index(value, start, stop)

    def insert(self, index, value, /):
        if self.maxlen is not None and len(self) == self.maxlen:
            raise IndexError("deque already at its maximum size")
        self._values.insert(index, value)
        self._version += 1

    def remove(self, value, /):
        del self[self.index(value)]

    def reverse(self):
        self._values.reverse()

    def rotate(self, n=1, /):
        if not isinstance(n, int):
            raise TypeError("rotation must be an integer")
        size = len(self._values)
        if size > 1:
            n %= size
            if n > size // 2:
                n -= size
            while n > 0:
                self._values._appendleft(self._values.pop())
                n -= 1
            while n < 0:
                self._values.append(self._values._popleft())
                n += 1
            self._version += 1


class _Mapping:
    def __getitem__(self, key):
        return self._data[key]

    def __setitem__(self, key, value):
        self._data[key] = value

    def __delitem__(self, key):
        del self._data[key]

    def __iter__(self):
        return iter(self._data)

    def __contains__(self, key):
        return key in self._data

    def __len__(self):
        return len(self._data)

    def __eq__(self, other):
        if isinstance(other, _Mapping):
            other = other._data
        return self._data == other

    def keys(self):
        return self._data.keys()

    def values(self):
        return self._data.values()

    def items(self):
        return self._data.items()

    def get(self, key, default=None, /):
        return self._data.get(key, default)

    def clear(self):
        self._data.clear()

    def pop(self, key, default=_missing, /):
        if default is _missing:
            return self._data.pop(key)
        return self._data.pop(key, default)

    def setdefault(self, key, default=None, /):
        return self._data.setdefault(key, default)

    def update(self, other=(), /, **kwargs):
        self._data.update(other, **kwargs)

    def popitem(self):
        if not len(self):
            raise KeyError("dictionary is empty")
        key = list(self)[-1]
        return key, self.pop(key)

    @classmethod
    def fromkeys(cls, iterable, value=None):
        result = cls()
        for key in iterable:
            result[key] = value
        return result


class defaultdict(_Mapping):
    def __init__(self, default_factory=None, /, *args, **kwargs):
        if default_factory is not None and not callable(default_factory):
            raise TypeError("default factory must be callable")
        self.default_factory = default_factory
        self._data = {}
        self._data.update(*args, **kwargs)

    def __getitem__(self, key):
        if key not in self._data:
            return self.__missing__(key)
        return self._data[key]

    def __missing__(self, key):
        if self.default_factory is None:
            raise KeyError(key)
        value = self.default_factory()
        self._data[key] = value
        return value

    def copy(self):
        return defaultdict(self.default_factory, self._data)


class Counter(_Mapping):
    @classmethod
    def fromkeys(cls, iterable, value=None):
        raise NotImplementedError("Counter.fromkeys() is undefined. Use Counter(iterable) instead.")

    def __init__(self, iterable=None, /, **kwargs):
        self._data = {}
        self.update(iterable, **kwargs)

    def __getitem__(self, value):
        return self._data.get(value, 0)

    def __missing__(self, key):
        return 0

    def __delitem__(self, key):
        self._data.pop(key, None)

    def copy(self):
        return Counter(self._data)

    def most_common(self, n=None):
        entries = sorted(self._data.items(), key=lambda item: item[1], reverse=True)
        if n is None:
            return entries
        return entries[:max(0, n)]

    def elements(self):
        for key, count in self.items():
            for _ in range(count):
                yield key

    def total(self):
        return sum(self._data.values())

    def _change_counts(self, iterable, kwargs, sign):
        if iterable is not None:
            keys = getattr(iterable, "keys", None)
            if keys is None:
                for value in iterable:
                    self[value] += sign
            else:
                for key in keys():
                    self[key] += sign * iterable[key]
        for key in kwargs:
            self[key] += sign * kwargs[key]

    def update(self, iterable=None, /, **kwargs):
        self._change_counts(iterable, kwargs, 1)

    def subtract(self, iterable=None, /, **kwargs):
        self._change_counts(iterable, kwargs, -1)

    def __eq__(self, other):
        if not isinstance(other, Counter):
            return super().__eq__(other)
        return all(self[key] == other[key] for key in self) and all(self[key] == other[key] for key in other)

    def __le__(self, other):
        if not isinstance(other, Counter):
            raise TypeError("Counter comparison requires a Counter")
        return all(self[key] <= other[key] for key in self) and all(self[key] <= other[key] for key in other)

    def __ge__(self, other):
        return other <= self

    def __lt__(self, other):
        return self <= other and self != other

    def __gt__(self, other):
        return self >= other and self != other

    def _combine(self, other, function):
        if not isinstance(other, Counter):
            raise TypeError("Counter operator requires a Counter")
        result = Counter()
        for key in self:
            count = function(self[key], other[key])
            if count > 0:
                result[key] = count
        for key in other:
            if key not in self:
                count = function(0, other[key])
                if count > 0:
                    result[key] = count
        return result

    def __add__(self, other):
        return self._combine(other, lambda a, b: a + b)

    def __sub__(self, other):
        return self._combine(other, lambda a, b: a - b)

    def __and__(self, other):
        return self._combine(other, min)

    def __or__(self, other):
        return self._combine(other, max)


def namedtuple(typename, field_names, *, rename=False, defaults=None, module=None):
    from keyword import iskeyword
    if isinstance(field_names, str):
        field_names = field_names.replace(",", " ").split()
    else:
        field_names = list(field_names)
    if not isinstance(typename, str) or not typename.isidentifier() or iskeyword(typename):
        raise ValueError("invalid named tuple type name")
    names = []
    for index, name in enumerate(field_names):
        valid = isinstance(name, str) and name.isidentifier() and not iskeyword(name) and not name.startswith("_") and name not in names
        if not valid:
            if not rename:
                raise ValueError("invalid or duplicate named tuple field")
            name = "_" + str(index)
        names.append(name)
    names = tuple(names)
    defaults = () if defaults is None else tuple(defaults)
    if len(defaults) > len(names):
        raise TypeError("too many defaults")

    def represent(self):
        return typename + "(" + ", ".join(name + "=" + repr(item) for name, item in zip(names, self)) + ")"

    def asdict(self):
        return dict(zip(names, self))

    def replace(self, **kwargs):
        for name in kwargs:
            if name not in names:
                raise ValueError("unexpected field name: " + name)
        return type(self)(*(kwargs.get(name, item) for name, item in zip(names, self)))

    def make(cls, iterable):
        values = tuple(iterable)
        if len(values) != len(names):
            raise TypeError("incorrect number of values")
        return cls(*values)

    namespace = {
        "_fields": names, "__match_args__": names, "_field_defaults": dict(zip(names[len(names) - len(defaults):], defaults)),
        "__repr__": represent, "__str__": represent, "_asdict": asdict, "_replace": replace,
        "_make": classmethod(make), "__module__": module if module is not None else "__main__",
    }
    return _mark_namedtuple(type(typename, (), namespace))


class OrderedDict(_Mapping):
    def __init__(self, *args, **kwargs):
        self._data = {}
        if len(args) > 1:
            raise TypeError("at most one positional argument")
        if args:
            self.update(args[0])
        self.update(kwargs)

    def move_to_end(self, key, last=True):
        value = self._data.pop(key)
        if last:
            self._data[key] = value
        else:
            entries = {key: value}
            entries.update(self._data)
            self._data = entries

    def popitem(self, last=True):
        if not self._data:
            raise KeyError("dictionary is empty")
        keys = list(self._data)
        key = keys[-1] if last else keys[0]
        return key, self._data.pop(key)

    def __eq__(self, other):
        if isinstance(other, OrderedDict):
            return list(self.items()) == list(other.items())
        return self._data == other

    def __repr__(self):
        return "OrderedDict(" + (repr(self._data) if self._data else "") + ")"

    def copy(self):
        return OrderedDict(self.items())

    def __reversed__(self):
        return reversed(list(self._data))


def _counter_positive(self):
    return Counter({key: value for key, value in self.items() if value > 0})


def _counter_negative(self):
    return Counter({key: -value for key, value in self.items() if value < 0})


def _counter_inplace(self, other, operator):
    combined = operator(self, other)
    self.clear()
    self.update(combined)
    return self


def _counter_iadd(self, other):
    return _counter_inplace(self, other, lambda a, b: a + b)


def _counter_isub(self, other):
    return _counter_inplace(self, other, lambda a, b: a - b)


def _counter_ior(self, other):
    return _counter_inplace(self, other, lambda a, b: a | b)


def _counter_iand(self, other):
    return _counter_inplace(self, other, lambda a, b: a & b)


def _counter_repr(self):
    return "Counter(" + (repr(dict(self.most_common())) if self else "") + ")"


def _counter_fromkeys(cls, iterable, value=None):
    raise NotImplementedError("Counter.fromkeys is undefined")


Counter.__pos__ = _counter_positive
Counter.__neg__ = _counter_negative
Counter.__iadd__ = _counter_iadd
Counter.__isub__ = _counter_isub
Counter.__ior__ = _counter_ior
Counter.__iand__ = _counter_iand
Counter.__repr__ = _counter_repr
Counter.fromkeys = classmethod(_counter_fromkeys)


class ChainMap:
    def __init__(self, *maps):
        self.maps = list(maps) or [{}]

    def __missing__(self, key):
        raise KeyError(key)

    def __getitem__(self, key):
        for mapping in self.maps:
            if key in mapping:
                return mapping[key]
        return self.__missing__(key)

    def __setitem__(self, key, value):
        self.maps[0][key] = value

    def __delitem__(self, key):
        del self.maps[0][key]

    def __contains__(self, key):
        return any(key in mapping for mapping in self.maps)

    def __iter__(self):
        keys = {}
        for mapping in reversed(self.maps):
            for key in mapping:
                keys[key] = None
        return iter(keys)

    def __len__(self):
        return len(set(iter(self)))

    def __bool__(self):
        return any(self.maps)

    def __repr__(self):
        return type(self).__name__ + "(" + ", ".join(repr(mapping) for mapping in self.maps) + ")"

    def __eq__(self, other):
        return dict(self.items()) == (dict(other.items()) if hasattr(other, "items") else other)

    def keys(self):
        return list(self)

    def values(self):
        return [self[key] for key in self]

    def items(self):
        return [(key, self[key]) for key in self]

    def get(self, key, default=None):
        return self[key] if key in self else default

    def update(self, other=(), /, **kwargs):
        self.maps[0].update(other, **kwargs)

    def setdefault(self, key, default=None):
        if key not in self:
            self[key] = default
        return self[key]

    def pop(self, key, default=_missing):
        if default is _missing:
            return self.maps[0].pop(key)
        return self.maps[0].pop(key, default)

    def popitem(self):
        if not self.maps[0]:
            raise KeyError("no keys in first mapping")
        key = list(self.maps[0])[-1]
        return key, self.maps[0].pop(key)

    def clear(self):
        self.maps[0].clear()

    def copy(self):
        return type(self)(self.maps[0].copy(), *self.maps[1:])

    __copy__ = copy

    @classmethod
    def fromkeys(cls, iterable, value=None):
        return cls({key: value for key in iterable})

    def new_child(self, m=None, **kwargs):
        if m is None:
            m = {}
        m.update(kwargs)
        return type(self)(m, *self.maps)

    @property
    def parents(self):
        return type(self)(*self.maps[1:])

    def __or__(self, other):
        if not hasattr(other, "keys"):
            return NotImplemented
        result = self.copy()
        result.update(other)
        return result

    def __ior__(self, other):
        self.update(other)
        return self

    def __ror__(self, other):
        if not hasattr(other, "keys"):
            return NotImplemented
        mapping = dict(other)
        for source in reversed(self.maps):
            mapping.update(source)
        return type(self)(mapping)


class UserDict(_Mapping):
    def popitem(self):
        try:
            key = next(iter(self))
        except StopIteration:
            raise KeyError()
        value = self[key]
        del self[key]
        return key, value

    def __init__(self, initial=None, /, **kwargs):
        self.data = {}
        if initial is not None:
            self.data.update(initial)
        self.data.update(kwargs)

    @property
    def _data(self):
        return self.data

    def __getitem__(self, key):
        if key in self.data:
            return self.data[key]
        missing = getattr(self, "__missing__", None)
        if missing is not None:
            return missing(key)
        raise KeyError(key)

    def __repr__(self):
        return repr(self.data)

    def copy(self):
        from copy import copy
        result = _plain_instance(self)
        for name, value in _instance_fields(self).items():
            setattr(result, name, value)
        result.data = self.data.copy()
        return result

    __copy__ = copy

    def __or__(self, other):
        if isinstance(other, UserDict):
            other = other.data
        if isinstance(other, dict):
            return type(self)(self.data | other)
        return NotImplemented

    def __ror__(self, other):
        if isinstance(other, UserDict):
            other = other.data
        if isinstance(other, dict):
            return type(self)(other | self.data)
        return NotImplemented

    def __ior__(self, other):
        self.data.update(other.data if isinstance(other, UserDict) else other)
        return self


class UserList:
    def __init__(self, initial=None):
        self.data = [] if initial is None else list(initial)

    def __repr__(self):
        return repr(self.data)

    def __iter__(self):
        return iter(self.data)

    def __reversed__(self):
        return reversed(self.data)

    def __len__(self):
        return len(self.data)

    def __contains__(self, value):
        return value in self.data

    def __getitem__(self, index):
        value = self.data[index]
        return type(self)(value) if isinstance(index, slice) else value

    def __setitem__(self, index, value):
        self.data[index] = value

    def __delitem__(self, index):
        del self.data[index]

    def _cast(self, other):
        return other.data if isinstance(other, UserList) else other

    def __eq__(self, other):
        return self.data == self._cast(other)

    def __lt__(self, other):
        return self.data < self._cast(other)

    def __le__(self, other):
        return self.data <= self._cast(other)

    def __gt__(self, other):
        return self.data > self._cast(other)

    def __ge__(self, other):
        return self.data >= self._cast(other)

    def __add__(self, other):
        return type(self)(self.data + list(self._cast(other)))

    def __radd__(self, other):
        return type(self)(list(self._cast(other)) + self.data)

    def __iadd__(self, other):
        self.data.extend(self._cast(other))
        return self

    def __mul__(self, count):
        return type(self)(self.data * count)

    __rmul__ = __mul__

    def __imul__(self, count):
        self.data *= count
        return self

    def append(self, item):
        self.data.append(item)

    def insert(self, index, item):
        self.data.insert(index, item)

    def pop(self, index=-1):
        return self.data.pop(index)

    def remove(self, item):
        self.data.remove(item)

    def clear(self):
        self.data.clear()

    def copy(self):
        return type(self)(self.data)

    __copy__ = copy

    def count(self, item):
        return self.data.count(item)

    def index(self, item, *bounds):
        return self.data.index(item, *bounds)

    def reverse(self):
        self.data.reverse()

    def sort(self, /, *args, **kwargs):
        self.data.sort(*args, **kwargs)

    def extend(self, other):
        self.data.extend(self._cast(other))


class UserString:

    def __init__(self, seq):
        if isinstance(seq, str):
            self.data = seq
        elif isinstance(seq, UserString):
            self.data = seq.data[:]
        else:
            self.data = str(seq)

    def __str__(self):
        return str(self.data)

    def __repr__(self):
        return repr(self.data)

    def __int__(self):
        return int(self.data)

    def __float__(self):
        return float(self.data)

    def __complex__(self):
        return complex(self.data)

    def __hash__(self):
        return hash(self.data)

    def __getnewargs__(self):
        return (self.data[:],)

    def __eq__(self, string):
        if isinstance(string, UserString):
            return self.data == string.data
        return self.data == string

    def __lt__(self, string):
        if isinstance(string, UserString):
            return self.data < string.data
        return self.data < string

    def __le__(self, string):
        if isinstance(string, UserString):
            return self.data <= string.data
        return self.data <= string

    def __gt__(self, string):
        if isinstance(string, UserString):
            return self.data > string.data
        return self.data > string

    def __ge__(self, string):
        if isinstance(string, UserString):
            return self.data >= string.data
        return self.data >= string

    def __contains__(self, char):
        if isinstance(char, UserString):
            char = char.data
        return char in self.data

    def __len__(self):
        return len(self.data)

    def __getitem__(self, index):
        return self.__class__(self.data[index])

    def __add__(self, other):
        if isinstance(other, UserString):
            return self.__class__(self.data + other.data)
        elif isinstance(other, str):
            return self.__class__(self.data + other)
        return self.__class__(self.data + str(other))

    def __radd__(self, other):
        if isinstance(other, str):
            return self.__class__(other + self.data)
        return self.__class__(str(other) + self.data)

    def __mul__(self, n):
        return self.__class__(self.data * n)
    __rmul__ = __mul__

    def __mod__(self, args):
        return self.__class__(self.data % args)

    def __rmod__(self, template):
        return self.__class__(str(template) % self)

    def capitalize(self):
        return self.__class__(self.data.capitalize())

    def casefold(self):
        return self.__class__(self.data.casefold())

    def center(self, width, *args):
        return self.__class__(self.data.center(width, *args))

    def count(self, sub, start=0, end=9223372036854775807):
        if isinstance(sub, UserString):
            sub = sub.data
        return self.data.count(sub, start, end)

    def removeprefix(self, prefix, /):
        if isinstance(prefix, UserString):
            prefix = prefix.data
        return self.__class__(self.data.removeprefix(prefix))

    def removesuffix(self, suffix, /):
        if isinstance(suffix, UserString):
            suffix = suffix.data
        return self.__class__(self.data.removesuffix(suffix))

    def encode(self, encoding='utf-8', errors='strict'):
        encoding = 'utf-8' if encoding is None else encoding
        errors = 'strict' if errors is None else errors
        return self.data.encode(encoding, errors)

    def endswith(self, suffix, start=0, end=9223372036854775807):
        return self.data.endswith(suffix, start, end)

    def expandtabs(self, tabsize=8):
        return self.__class__(self.data.expandtabs(tabsize))

    def find(self, sub, start=0, end=9223372036854775807):
        if isinstance(sub, UserString):
            sub = sub.data
        return self.data.find(sub, start, end)

    def format(self, /, *args, **kwds):
        return self.data.format(*args, **kwds)

    def format_map(self, mapping):
        return self.data.format_map(mapping)

    def index(self, sub, start=0, end=9223372036854775807):
        return self.data.index(sub, start, end)

    def isalpha(self):
        return self.data.isalpha()

    def isalnum(self):
        return self.data.isalnum()

    def isascii(self):
        return self.data.isascii()

    def isdecimal(self):
        return self.data.isdecimal()

    def isdigit(self):
        return self.data.isdigit()

    def isidentifier(self):
        return self.data.isidentifier()

    def islower(self):
        return self.data.islower()

    def isnumeric(self):
        return self.data.isnumeric()

    def isprintable(self):
        return self.data.isprintable()

    def isspace(self):
        return self.data.isspace()

    def istitle(self):
        return self.data.istitle()

    def isupper(self):
        return self.data.isupper()

    def join(self, seq):
        return self.data.join(seq)

    def ljust(self, width, *args):
        return self.__class__(self.data.ljust(width, *args))

    def lower(self):
        return self.__class__(self.data.lower())

    def lstrip(self, chars=None):
        return self.__class__(self.data.lstrip(chars))
    maketrans = str.maketrans

    def partition(self, sep):
        return self.data.partition(sep)

    def replace(self, old, new, maxsplit=-1):
        if isinstance(old, UserString):
            old = old.data
        if isinstance(new, UserString):
            new = new.data
        return self.__class__(self.data.replace(old, new, maxsplit))

    def rfind(self, sub, start=0, end=9223372036854775807):
        if isinstance(sub, UserString):
            sub = sub.data
        return self.data.rfind(sub, start, end)

    def rindex(self, sub, start=0, end=9223372036854775807):
        return self.data.rindex(sub, start, end)

    def rjust(self, width, *args):
        return self.__class__(self.data.rjust(width, *args))

    def rpartition(self, sep):
        return self.data.rpartition(sep)

    def rstrip(self, chars=None):
        return self.__class__(self.data.rstrip(chars))

    def split(self, sep=None, maxsplit=-1):
        return self.data.split(sep, maxsplit)

    def rsplit(self, sep=None, maxsplit=-1):
        return self.data.rsplit(sep, maxsplit)

    def splitlines(self, keepends=False):
        return self.data.splitlines(keepends)

    def startswith(self, prefix, start=0, end=9223372036854775807):
        return self.data.startswith(prefix, start, end)

    def strip(self, chars=None):
        return self.__class__(self.data.strip(chars))

    def swapcase(self):
        return self.__class__(self.data.swapcase())

    def title(self):
        return self.__class__(self.data.title())

    def translate(self, *args):
        return self.__class__(self.data.translate(*args))

    def upper(self):
        return self.__class__(self.data.upper())

    def zfill(self, width):
        return self.__class__(self.data.zfill(width))

    def __iter__(self):
        return (type(self)(char) for char in self.data)

