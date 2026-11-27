from itertools import islice as _islice
from collections import deque as _deque
from array import array as _array


def recursive_repr(fillvalue="..."):
    def decorate(function):
        running = set()

        def wrapper(self):
            identity = id(self)
            if identity in running:
                return fillvalue
            running.add(identity)
            try:
                return function(self)
            finally:
                running.remove(identity)

        wrapper.__name__ = function.__name__
        wrapper.__annotations__ = getattr(function, "__annotations__", {})
        return wrapper
    return decorate


def _sorted_values(values):
    try:
        return sorted(values)
    except TypeError:
        return list(values)


class Repr:
    def __init__(self, *, maxlevel=6, maxtuple=6, maxlist=6, maxarray=5, maxdict=4, maxset=6, maxfrozenset=6, maxdeque=6,
                 maxstring=30, maxlong=40, maxother=30, fillvalue="...", indent=None):
        self.maxlevel = maxlevel
        self.maxtuple = maxtuple
        self.maxlist = maxlist
        self.maxarray = maxarray
        self.maxdict = maxdict
        self.maxset = maxset
        self.maxfrozenset = maxfrozenset
        self.maxdeque = maxdeque
        self.maxstring = maxstring
        self.maxlong = maxlong
        self.maxother = maxother
        self.fillvalue = fillvalue
        self.indent = indent

    def repr(self, value):
        return self.repr1(value, self.maxlevel)

    def repr1(self, value, level):
        if isinstance(value, (tuple, list, dict, set, str, int, _array, _deque)):
            name = type(value).__name__
            method = getattr(self, "repr_" + name, None)
            if method is not None:
                return method(value, level)
        return self.repr_instance(value, level)

    def _join(self, pieces, level):
        if self.indent is None or not pieces:
            return ", ".join(pieces)
        indent = self.indent
        if isinstance(indent, int):
            if indent < 0:
                raise ValueError("indent cannot be negative")
            indent = " " * indent
        if not isinstance(indent, str):
            raise TypeError("indent must be a string, int or None")
        depth = self.maxlevel - level
        prefix = "\n" + indent * (depth + 1)
        return prefix + ("," + prefix).join(pieces) + ",\n" + indent * depth

    def _container(self, value, level, left, right, limit, trail=""):
        if level <= 0 and len(value):
            return left + self.fillvalue + right
        pieces = [self.repr1(item, level - 1) for item in _islice(value, limit)]
        if len(value) > limit:
            pieces.append(self.fillvalue)
        return left + self._join(pieces, level) + (trail if len(value) == 1 and self.indent is None else "") + right

    def repr_tuple(self, value, level):
        return self._container(value, level, "(", ")", self.maxtuple, ",")

    def repr_list(self, value, level):
        return self._container(value, level, "[", "]", self.maxlist)

    def repr_array(self, value, level):
        prefix = "array(" + _builtin_repr(value.typecode)
        return self._container(value, level, prefix + ", [", "])", self.maxarray) if value else prefix + ")"

    def repr_deque(self, value, level):
        return self._container(value, level, "deque([", "])", self.maxdeque)

    def repr_set(self, value, level):
        return self._container(_sorted_values(value), level, "{", "}", self.maxset) if value else "set()"

    def repr_dict(self, value, level):
        if level <= 0 and value:
            return "{" + self.fillvalue + "}"
        pieces = [self.repr1(key, level - 1) + ": " + self.repr1(value[key], level - 1)
                  for key in _islice(_sorted_values(value), self.maxdict)]
        if len(value) > self.maxdict:
            pieces.append(self.fillvalue)
        return "{" + self._join(pieces, level) + "}"

    def _shorten(self, value, limit):
        if len(value) <= limit:
            return value
        left = max(0, (limit - 3) // 2)
        right = max(0, limit - 3 - left)
        return value[:left] + self.fillvalue + value[len(value) - right:]

    def repr_str(self, value, level):
        text = _builtin_repr(value[:self.maxstring])
        if len(text) <= self.maxstring:
            return text
        left = max(0, (self.maxstring - 3) // 2)
        right = max(0, self.maxstring - 3 - left)
        text = _builtin_repr(value[:left] + value[len(value) - right:])
        return text[:left] + self.fillvalue + text[len(text) - right:]

    def repr_int(self, value, level):
        return self._shorten(_builtin_repr(value), self.maxlong)

    def repr_instance(self, value, level):
        return self._shorten(_builtin_repr(value), self.maxother)


# Keep the builtin repr available to the methods after exposing the module entrypoint.
_builtin_repr = repr
aRepr = Repr()


def repr(value):
    return aRepr.repr(value)
