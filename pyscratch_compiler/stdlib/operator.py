_builtin_abs = abs


def add(a, b, /):
    return a + b


def sub(a, b, /):
    return a - b


def mul(a, b, /):
    return a * b


def truediv(a, b, /):
    return a / b


def floordiv(a, b, /):
    return a // b


def mod(a, b, /):
    return a % b


def pow(a, b, /):
    return a ** b


def and_(a, b, /):
    return a & b


def or_(a, b, /):
    return a | b


def xor(a, b, /):
    return a ^ b


def lshift(a, b, /):
    return a << b


def rshift(a, b, /):
    return a >> b


def neg(a, /):
    return -a


def pos(a, /):
    return +a


def invert(a, /):
    return ~a


inv = invert


def abs(a, /):
    return _builtin_abs(a)


def eq(a, b, /):
    return a == b


def ne(a, b, /):
    return a != b


def lt(a, b, /):
    return a < b


def le(a, b, /):
    return a <= b


def gt(a, b, /):
    return a > b


def ge(a, b, /):
    return a >= b


def is_(a, b, /):
    return a is b


def is_not(a, b, /):
    return a is not b


def truth(a, /):
    return bool(a)


def not_(a, /):
    return not a


def contains(a, b, /):
    return b in a


def concat(a, b, /):
    return a + b


def getitem(a, b, /):
    return a[b]


def setitem(a, b, c, /):
    a[b] = c


def delitem(a, b, /):
    del a[b]


def index(a, /):
    if not isinstance(a, int):
        method = getattr(a, "__index__", None)
        if method is None:
            raise TypeError("expected an integer")
        a = method()
        if not isinstance(a, int):
            raise TypeError("__index__ must return an integer")
    return int(a)


def countOf(a, b, /):
    return sum(item == b for item in a)


def indexOf(a, b, /):
    for i, item in enumerate(a):
        if item == b:
            return i
    raise ValueError("item not found")


def itemgetter(item, /, *items):
    if not items:
        return lambda obj: obj[item]
    all_items = (item,) + items
    return lambda obj: tuple(obj[index] for index in all_items)


def _get_path(obj, path):
    for name in path:
        obj = getattr(obj, name)
    return obj


def attrgetter(attr, /, *attrs):
    paths = []
    for name in (attr,) + attrs:
        if not isinstance(name, str):
            raise TypeError("attribute name must be a string")
        paths.append(name.split("."))
    if not attrs:
        return lambda obj: _get_path(obj, paths[0])
    return lambda obj: tuple(_get_path(obj, path) for path in paths)


def methodcaller(name, /, *args, **kwargs):
    if not isinstance(name, str):
        raise TypeError("method name must be a string")
    return lambda obj: getattr(obj, name)(*args, **kwargs)

def call(obj, /, *args, **kwargs):
    return obj(*args, **kwargs)


def length_hint(obj, default=0, /):
    if not isinstance(default, int):
        raise TypeError("default must be an integer")
    try:
        return len(obj)
    except TypeError:
        method = getattr(obj, "__length_hint__", None)
        if method is None:
            return default
        result = method()
        if result is NotImplemented:
            return default
        if not isinstance(result, int):
            raise TypeError("__length_hint__ must return an integer")
        if result < 0:
            raise ValueError("__length_hint__ must be nonnegative")
        return result


def matmul(a, b, /):
    return a @ b


def iadd(a, b, /):
    a += b
    return a


def iand(a, b, /):
    a &= b
    return a


def iconcat(a, b, /):
    a += b
    return a


def ifloordiv(a, b, /):
    a //= b
    return a


def ilshift(a, b, /):
    a <<= b
    return a


def imatmul(a, b, /):
    a @= b
    return a


def imod(a, b, /):
    a %= b
    return a


def imul(a, b, /):
    a *= b
    return a


def ior(a, b, /):
    a |= b
    return a


def ipow(a, b, /):
    a **= b
    return a


def irshift(a, b, /):
    a >>= b
    return a


def isub(a, b, /):
    a -= b
    return a


def itruediv(a, b, /):
    a /= b
    return a


def ixor(a, b, /):
    a ^= b
    return a
