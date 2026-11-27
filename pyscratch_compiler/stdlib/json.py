from math import inf as _inf, isnan as _isnan, nan as _nan


class JSONDecodeError(ValueError):
    pass


def _error(message, document, position):
    line = document.count("\n", 0, position) + 1
    column = position - document.rfind("\n", 0, position)
    error = JSONDecodeError(f"{message}: line {line} column {column} (char {position})")
    error.msg = message
    error.doc = document
    error.pos = position
    error.lineno = line
    error.colno = column
    raise error


_ESCAPES = {"\"": "\\\"", "\\": "\\\\", "\t": "\\t", "\n": "\\n", "\r": "\\r", "\f": "\\f"}
_HEX = "0123456789abcdef"
_NUMBER_DIGITS = "0123456789"


def _hex4(point):
    return _HEX[point // 4096] + _HEX[(point // 256) % 16] + _HEX[(point // 16) % 16] + _HEX[point % 16]


def _quote(value, ascii_only):
    text = ['"']
    for character in value:
        escaped = _ESCAPES.get(character)
        if escaped is not None:
            text.append(escaped)
            continue
        point = ord(character)
        if point == 8:
            text.append("\\b")
        elif point < 32 or (ascii_only and point > 126):
            if point >= 65536:
                offset = point - 65536
                text.append("\\u" + _hex4(0xd800 + offset // 1024))
                point = 0xdc00 + offset % 1024
            text.append("\\u" + _hex4(point))
        else:
            text.append(character)
    text.append('"')
    return "".join(text)


def _number_text(value, allow_nan):
    if _isnan(value) or value == _inf or value == -_inf:
        if not allow_nan:
            raise ValueError("out of range float values are not JSON compliant")
        if _isnan(value):
            return "NaN"
        return "Infinity" if value > 0 else "-Infinity"
    return str(value)


def _dict_key(value, ascii_only, allow_nan, skipkeys):
    if isinstance(value, str):
        text = value
    elif value is True:
        text = "true"
    elif value is False:
        text = "false"
    elif value is None:
        text = "null"
    elif isinstance(value, int):
        text = str(value)
    elif isinstance(value, float):
        text = _number_text(value, allow_nan)
    elif skipkeys:
        return None
    else:
        raise TypeError("JSON object keys must be strings, numbers, booleans, or None")
    return _quote(text, ascii_only)


class JSONEncoder:
    def __init__(self, *, skipkeys=False, ensure_ascii=True, check_circular=True, allow_nan=True,
                 sort_keys=False, indent=None, separators=None, default=None):
        self.skipkeys = skipkeys
        self.ensure_ascii = ensure_ascii
        self.check_circular = check_circular
        self.allow_nan = allow_nan
        self.sort_keys = sort_keys
        if isinstance(indent, int):
            indent = " " * max(0, indent)
        elif indent is not None and not isinstance(indent, str):
            raise TypeError("indent must be a string, integer, or None")
        self.indent = indent
        if separators is None:
            self.item_separator = ", " if indent is None else ","
            self.key_separator = ": "
        else:
            self.item_separator, self.key_separator = separators
        if default is not None:
            self.default = default

    def default(self, obj):
        raise TypeError("object is not JSON serializable")

    def _join(self, start, stop, pieces, depth):
        if not pieces:
            return start + stop
        if self.indent is None:
            return start + self.item_separator.join(pieces) + stop
        prefix = "\n" + self.indent * (depth + 1)
        return start + prefix + (self.item_separator + prefix).join(pieces) + "\n" + self.indent * depth + stop

    def _encode_value(self, value, path, depth):
        if isinstance(value, str):
            return _quote(value, self.ensure_ascii)
        if value is None:
            return "null"
        if value is True:
            return "true"
        if value is False:
            return "false"
        if isinstance(value, int):
            return str(value)
        if isinstance(value, float):
            return _number_text(value, self.allow_nan)
        if self.check_circular and any(value is parent for parent in path):
            raise ValueError("circular reference detected")
        path.append(value)
        try:
            if isinstance(value, (list, tuple)):
                parts = [self._encode_value(item, path, depth + 1) for item in value]
                return self._join("[", "]", parts, depth)
            if isinstance(value, dict):
                keys = sorted(value) if self.sort_keys else value
                parts = []
                for key in keys:
                    text = _dict_key(key, self.ensure_ascii, self.allow_nan, self.skipkeys)
                    if text is not None:
                        parts.append(text + self.key_separator + self._encode_value(value[key], path, depth + 1))
                return self._join("{", "}", parts, depth)
            return self._encode_value(self.default(value), path, depth)
        finally:
            path.pop()

    def encode(self, obj):
        return self._encode_value(obj, [], 0)

    def iterencode(self, obj, _one_shot=False):
        yield self.encode(obj)


def dumps(obj, *, skipkeys=False, ensure_ascii=True, check_circular=True, allow_nan=True,
          cls=None, indent=None, separators=None, default=None, sort_keys=False, **kwargs):
    encoder = JSONEncoder if cls is None else cls
    return encoder(skipkeys=skipkeys, ensure_ascii=ensure_ascii, check_circular=check_circular,
                   allow_nan=allow_nan, indent=indent, separators=separators, default=default,
                   sort_keys=sort_keys, **kwargs).encode(obj)


def dump(obj, fp, **kwargs):
    fp.write(dumps(obj, **kwargs))


def _parse_constant(text):
    if text == "Infinity":
        return _inf
    if text == "-Infinity":
        return -_inf
    return _nan


class _Scanner:
    def __init__(self, text, config):
        self.text = text
        self.size = len(text)
        self.config = config

    def _skip(self, index):
        while index < self.size and self.text[index] in " \t\r\n":
            index += 1
        return index

    def _char(self, index):
        return self.text[index] if index < self.size else ""

    def _hex4(self, index):
        digits = self.text[index:index + 4]
        try:
            if len(digits) == 4 and all(char in "0123456789abcdefABCDEF" for char in digits):
                return int(digits, 16)
        except ValueError:
            pass
        _error("Invalid \\uXXXX escape", self.text, index - 1)

    def _string(self, start):
        out = []
        index = start + 1
        escapes = {'"': '"', "\\": "\\", "/": "/", "f": "\f", "r": "\r", "n": "\n", "t": "\t"}
        while index < self.size:
            match = self.text[index]
            if match == '"':
                return "".join(out), index + 1
            if match == "\\":
                index += 1
                escape = self._char(index)
                if escape == "u":
                    code = self._hex4(index + 1)
                    index += 4
                    if 0xd800 <= code < 0xdc00 and self.text.startswith("\\u", index + 1):
                        follow = self._hex4(index + 3)
                        if 0xdc00 <= follow <= 0xdfff:
                            code = 65536 + (code - 0xd800) * 1024 + follow - 0xdc00
                            index += 6
                    out.append(chr(code))
                elif escape == "b":
                    out.append(chr(8))
                elif escape in escapes:
                    out.append(escapes[escape])
                elif not escape:
                    _error("Unterminated string starting at", self.text, start)
                else:
                    _error("Invalid \\escape", self.text, index - 1)
            else:
                if self.config.strict and ord(match) < 32:
                    _error("Invalid control character at", self.text, index)
                out.append(match)
            index += 1
        _error("Unterminated string starting at", self.text, start)

    def _digits(self, index):
        while index < self.size and self.text[index] in _NUMBER_DIGITS:
            index += 1
        return index

    def _number(self, start):
        index = start + 1 if self._char(start) == "-" else start
        first = self._char(index)
        if not first or first not in _NUMBER_DIGITS:
            _error("Expecting value", self.text, start)
        index = index + 1 if first == "0" else self._digits(index)
        floating = False
        if self._char(index) == ".":
            stop = self._digits(index + 1)
            if stop > index + 1:
                index, floating = stop, True
        if self._char(index) in ("e", "E"):
            step = index + 1
            if self._char(step) in ("+", "-"):
                step += 1
            stop = self._digits(step)
            if stop > step:
                index, floating = stop, True
        parse = self.config.parse_float if floating else self.config.parse_int
        return parse(self.text[start:index]), index

    def _array(self, index):
        items = []
        index = self._skip(index + 1)
        if self._char(index) == "]":
            return items, index + 1
        while True:
            item, index = self._value(index)
            items.append(item)
            index = self._skip(index)
            marker = self._char(index)
            if marker == "]":
                return items, index + 1
            if marker != ",":
                _error("Expecting ',' delimiter", self.text, index)
            index = self._skip(index + 1)

    def _object(self, index):
        pairs = []
        index = self._skip(index + 1)
        if self._char(index) != "}":
            while True:
                if self._char(index) != '"':
                    _error("Expecting property name enclosed in double quotes", self.text, index)
                key, index = self._string(index)
                index = self._skip(index)
                if self._char(index) != ":":
                    _error("Expecting ':' delimiter", self.text, index)
                value, index = self._value(self._skip(index + 1))
                pairs.append((key, value))
                index = self._skip(index)
                marker = self._char(index)
                if marker == "}":
                    break
                if marker != ",":
                    _error("Expecting ',' delimiter", self.text, index)
                index = self._skip(index + 1)
        if self.config.object_pairs_hook is not None:
            return self.config.object_pairs_hook(pairs), index + 1
        result = dict(pairs)
        if self.config.object_hook is not None:
            result = self.config.object_hook(result)
        return result, index + 1

    def _value(self, index):
        start = self._char(index)
        if start == '"':
            return self._string(index)
        if start == "{":
            return self._object(index)
        if start == "[":
            return self._array(index)
        if start == "n" and self.text.startswith("null", index):
            return None, index + 4
        if start == "t" and self.text.startswith("true", index):
            return True, index + 4
        if start == "f" and self.text.startswith("false", index):
            return False, index + 5
        for token in ("NaN", "Infinity", "-Infinity"):
            if self.text.startswith(token, index):
                return self.config.parse_constant(token), index + len(token)
        return self._number(index)


class JSONDecoder:
    def __init__(self, *, object_hook=None, parse_float=None, parse_int=None, parse_constant=None,
                 strict=True, object_pairs_hook=None):
        self.object_hook = object_hook
        self.object_pairs_hook = object_pairs_hook
        self.parse_float = float if parse_float is None else parse_float
        self.parse_int = int if parse_int is None else parse_int
        self.parse_constant = _parse_constant if parse_constant is None else parse_constant
        self.strict = strict

    def decode(self, text):
        scanner = _Scanner(text, self)
        result, index = scanner._value(scanner._skip(0))
        index = scanner._skip(index)
        if index != len(text):
            _error("Extra data", text, index)
        return result

    def raw_decode(self, text, idx=0):
        if idx < 0:
            raise ValueError("index must be nonnegative")
        return _Scanner(text, self)._value(idx)


def loads(s, *, cls=None, object_hook=None, parse_float=None, parse_int=None, parse_constant=None,
          object_pairs_hook=None, **kwargs):
    if isinstance(s, bytes):
        if s[:2] in (b"\xff\xfe", b"\xfe\xff"):
            s = s.decode("utf-16", "surrogatepass")
        elif len(s) >= 2 and s[0] == 0:
            s = s.decode("utf-16-be", "surrogatepass")
        elif len(s) >= 2 and s[1] == 0:
            s = s.decode("utf-16-le", "surrogatepass")
        else:
            s = s.decode("utf-8-sig", "surrogatepass")
    elif not isinstance(s, str):
        raise TypeError("JSON input must be str or bytes")
    elif s.startswith("\ufeff"):
        _error("Unexpected UTF-8 BOM (decode using utf-8-sig)", s, 0)
    decoder = JSONDecoder if cls is None else cls
    return decoder(object_hook=object_hook, parse_float=parse_float, parse_int=parse_int,
                   parse_constant=parse_constant, object_pairs_hook=object_pairs_hook, **kwargs).decode(s)


def load(fp, **kwargs):
    return loads(fp.read(), **kwargs)
