def _keys(mapping, sort_keys):
    keys = list(mapping)
    if sort_keys:
        try:
            keys = sorted(keys)
        except TypeError:
            keys = sorted(keys, key=lambda item: (type(item).__name__, repr(item)))
    return keys


def _int_text(value):
    text = str(abs(value))
    pieces = []
    while len(text) > 3:
        pieces.append(text[-3:])
        text = text[:-3]
    pieces.append(text)
    return ("-" if value < 0 else "") + "_".join(pieces[::-1])


def _markers(value):
    if isinstance(value, dict) or isinstance(value, set):
        return "{", "}"
    if isinstance(value, tuple):
        return "(", ")"
    return "[", "]"


def _container(value):
    return isinstance(value, (dict, list, tuple, set))


class PrettyPrinter:
    def __init__(self, indent=1, width=80, depth=None, stream=None, *, compact=False,
                 sort_dicts=True, underscore_numbers=False):
        if indent < 0 or width <= 0 or (depth is not None and depth <= 0):
            raise ValueError("invalid pretty printer dimensions")
        self._indent = indent
        self._width = width
        self._depth = depth
        self._stream = stream
        self._compact = compact
        self._sort_dicts = sort_dicts
        self._underscore_numbers = underscore_numbers

    def _representation(self, value, level, path):
        if not _container(value) or not value:
            return _int_text(value) if self._underscore_numbers and type(value) is int else repr(value)
        start, stop = _markers(value)
        if id(value) in path:
            return "<Recursion on " + start + "..." + stop + ">"
        if self._depth is not None and level >= self._depth:
            return start + "..." + ("," if isinstance(value, tuple) and len(value) == 1 else "") + stop
        path.add(id(value))
        try:
            if isinstance(value, dict):
                parts = []
                for key in _keys(value, self._sort_dicts):
                    parts.append(self._representation(key, level + 1, path) + ": " + self._representation(value[key], level + 1, path))
            elif isinstance(value, set):
                parts = [self._representation(item, level + 1, path) for item in sorted(value)]
            else:
                parts = [self._representation(item, level + 1, path) for item in value]
            trailing = "," if isinstance(value, tuple) and len(value) == 1 else ""
            return start + ", ".join(parts) + trailing + stop
        finally:
            path.remove(id(value))

    def _format(self, value, column, allowance, level, path):
        flat = self._representation(value, level, path)
        if len(flat) + column + allowance <= self._width or not _container(value) or not value:
            return flat
        if id(value) in path or (self._depth is not None and level >= self._depth):
            return flat
        start, stop = _markers(value)
        indentation = column + self._indent
        initial = start + " " * max(self._indent - 1, 0)
        path.add(id(value))
        try:
            if isinstance(value, dict):
                keys = _keys(value, self._sort_dicts)
                parts = []
                for index, key in enumerate(keys):
                    prefix = self._representation(key, level + 1, path) + ": "
                    needs = allowance + 1 if index == len(keys) - 1 else 1
                    parts.append(prefix + self._format(value[key], indentation + len(prefix), needs, level + 1, path))
            else:
                children = sorted(value) if isinstance(value, set) else value
                parts = []
                for index, child in enumerate(children):
                    needs = allowance + 1 if index == len(children) - 1 else 1
                    displayed = self._format(child, indentation, needs, level + 1, path)
                    if self._compact and parts and "\n" not in displayed and len(parts[-1].rsplit("\n", 1)[-1]) + len(displayed) + indentation + needs + 2 <= self._width:
                        parts[-1] += ", " + displayed
                    else:
                        parts.append(displayed)
            trailing = "," if isinstance(value, tuple) and len(value) == 1 else ""
            return initial + (",\n" + " " * indentation).join(parts) + trailing + stop
        finally:
            path.remove(id(value))

    def pformat(self, object):
        return self._format(object, 0, 0, 0, set())

    def pprint(self, object):
        print(self.pformat(object), file=self._stream)

    def isrecursive(self, object):
        return _is_recursive(object, set())

    def isreadable(self, object):
        return not self.isrecursive(object) and not repr(object).startswith("<")


def _is_recursive(value, path):
    if not _container(value):
        return False
    identifier = id(value)
    if identifier in path:
        return True
    path.add(identifier)
    try:
        items = value.values() if isinstance(value, dict) else value
        return any(_is_recursive(item, path) for item in items)
    finally:
        path.remove(identifier)


def pformat(object, indent=1, width=80, depth=None, *, compact=False, sort_dicts=True,
            underscore_numbers=False):
    return PrettyPrinter(indent, width, depth, compact=compact, sort_dicts=sort_dicts,
                         underscore_numbers=underscore_numbers).pformat(object)


def pprint(object, stream=None, indent=1, width=80, depth=None, *, compact=False,
           sort_dicts=True, underscore_numbers=False):
    PrettyPrinter(indent, width, depth, stream, compact=compact, sort_dicts=sort_dicts,
                  underscore_numbers=underscore_numbers).pprint(object)


def pp(object, *args, sort_dicts=False, **kwargs):
    pprint(object, *args, sort_dicts=sort_dicts, **kwargs)


def saferepr(object):
    return PrettyPrinter()._representation(object, 0, set())


def isrecursive(object):
    return _is_recursive(object, set())


def isreadable(object):
    return PrettyPrinter().isreadable(object)
