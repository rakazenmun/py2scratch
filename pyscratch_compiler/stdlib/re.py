from _enum import IntFlag as _IntFlag
from types import MappingProxyType as _MappingProxyType


class RegexFlag(_IntFlag):
    NOFLAG = 0
    ASCII = A = 256
    IGNORECASE = I = 2
    LOCALE = L = 4
    UNICODE = U = 32
    MULTILINE = M = 8
    DOTALL = S = 16
    VERBOSE = X = 64
    TEMPLATE = T = 1
    DEBUG = 128

    def __repr__(self):
        if self.name is None:
            return "re.RegexFlag(" + str(self.value) + ")"
        return "|".join("re." + label for label in self.name.split("|"))

    __str__ = __repr__


NOFLAG = RegexFlag.NOFLAG
ASCII = A = RegexFlag.ASCII
IGNORECASE = I = RegexFlag.IGNORECASE
LOCALE = L = RegexFlag.LOCALE
UNICODE = U = RegexFlag.UNICODE
MULTILINE = M = RegexFlag.MULTILINE
DOTALL = S = RegexFlag.DOTALL
VERBOSE = X = RegexFlag.VERBOSE
TEMPLATE = T = RegexFlag.TEMPLATE
DEBUG = RegexFlag.DEBUG
_NOFLAG=0
_ASCII=_A=256
_IGNORECASE=_I=2
_MULTILINE=_M=8
_DOTALL=_S=16
_VERBOSE=_X=64
_UNICODE=_U=32

_ESCAPE_VALUES = {"a": "\x07", "t": "\t", "n": "\n", "r": "\r", "f": "\f", "v": "\v", "\\": "\\"}
_FLAGS = {"a": _A, "i": _I, "m": _M, "s": _S, "u": _U, "x": _X}
_SPECIAL = "()[]{}?*+|^$\\.&~-# \t\n\r\v\f"
_DIGITS = "0123456789"
_HEX = "0123456789abcdefABCDEF"
_CACHE = {}


class error(Exception):
    def __init__(self, msg, pattern=None, pos=None):
        self.msg = msg
        self.pattern = pattern
        self.pos = pos
        self.lineno = None if pos is None else pattern.count("\n", 0, pos) + 1
        self.colno = None if pos is None else pos - pattern.rfind("\n", 0, pos)

    def __str__(self):
        return self.msg if self.pos is None else self.msg + " at position " + str(self.pos)


def escape(pattern):
    if not isinstance(pattern, str):
        raise TypeError("escape expects a string")
    return "".join("\\" + char if char in _SPECIAL else char for char in pattern)


class _Parser:
    def __init__(self, text, flags):
        self.text = text
        self.pos = 0
        self.flags = flags
        self.groups = 0
        self.names = {}

    def fail(self, message):
        raise error(message, self.text, self.pos)

    def peek(self):
        return self.text[self.pos:self.pos + 1]

    def take(self):
        char = self.peek()
        self.pos += len(char)
        return char

    def take_digits(self):
        start = self.pos
        while self.peek() and self.peek() in _DIGITS:
            self.pos += 1
        digits = self.text[start:self.pos]
        return int(digits) if digits else None

    def skip_verbose(self):
        if self.flags & _X:
            while self.peek():
                if self.peek() in " \t\n\r\f\v":
                    self.pos += 1
                elif self.peek() == "#":
                    end = self.text.find("\n", self.pos)
                    self.pos = len(self.text) if end < 0 else end + 1
                else:
                    return

    def parse(self):
        tree = self.choice()
        if self.peek():
            self.fail("unbalanced parenthesis")
        return tree

    def choice(self):
        alternatives = [self.sequence()]
        while self.peek() == "|":
            self.pos += 1
            alternatives.append(self.sequence())
        return alternatives[0] if len(alternatives) == 1 else ("alt", alternatives)

    def sequence(self):
        items = []
        self.skip_verbose()
        while self.peek() and self.peek() not in ")|":
            atom = self.atom()
            if atom is not None:
                items.append(self.quantifier(atom))
            self.skip_verbose()
        return ("seq", items)

    def quantifier(self, atom):
        self.skip_verbose()
        char = self.peek()
        if not char or char not in "*+?{":
            return atom
        start = self.pos
        self.pos += 1
        if char == "*":
            minimum, maximum = 0, None
        elif char == "+":
            minimum, maximum = 1, None
        elif char == "?":
            minimum, maximum = 0, 1
        else:
            minimum = self.take_digits()
            if self.peek() == ",":
                self.pos += 1
                maximum = self.take_digits()
                minimum = 0 if minimum is None else minimum
            else:
                maximum = minimum
            if self.peek() != "}" or minimum is None:
                self.pos = start
                return atom
            self.pos += 1
            if maximum is not None and minimum > maximum:
                self.fail("min repeat greater than max repeat")
        if atom[0] == "anchor":
            self.fail("nothing to repeat")
        greedy = True
        if self.peek() == "?":
            self.pos += 1
            greedy = False
        return ("repeat", atom, minimum, maximum, greedy)

    def atom(self):
        char = self.take()
        if char == "(":
            return self.group()
        if char == "[":
            return self.character_set()
        if char == "\\":
            return self.escaped(False)
        if char in "^$":
            return ("anchor", char, self.flags)
        if char == ".":
            return ("any", self.flags)
        if char in "*+?":
            self.fail("nothing to repeat")
        return ("char", char, self.flags)

    def name_to(self, delimiter):
        start = self.pos
        end = self.text.find(delimiter, start)
        if end < 0:
            self.fail("unterminated group name")
        result = self.text[start:end]
        self.pos = end + 1
        if not result.isidentifier():
            self.fail("invalid group name")
        return result

    def group(self):
        number = None
        name = None
        mode = "capture"
        old_flags = self.flags
        if self.peek() == "?":
            self.pos += 1
            marker = self.take()
            if marker == ":":
                mode = "plain"
            elif marker in ("=", "!"):
                mode = marker
            elif marker == "P" and self.peek() == "<":
                self.pos += 1
                name = self.name_to(">")
                if name in self.names:
                    self.fail("redefinition of group name")
            elif marker == "P" and self.peek() == "=":
                self.pos += 1
                name = self.name_to(")")
                if name not in self.names:
                    self.fail("unknown group name")
                return ("ref", self.names[name], self.flags)
            elif marker in _FLAGS or marker == "-":
                new_flags = self.flags
                disable = False
                while marker in _FLAGS or marker == "-":
                    if marker == "-":
                        disable = True
                    elif disable:
                        new_flags &= ~_FLAGS[marker]
                    else:
                        new_flags |= _FLAGS[marker]
                    marker = self.take()
                self.flags = new_flags
                if marker == ")":
                    return None
                if marker != ":":
                    self.fail("invalid flag group")
                mode = "plain"
            else:
                self.fail("unsupported regular expression group")
        if mode == "capture":
            self.groups += 1
            number = self.groups
            if name is not None:
                self.names[name] = number
        inner = self.choice()
        if self.take() != ")":
            self.fail("missing closing parenthesis")
        self.flags = old_flags
        if mode == "capture":
            return ("group", number, inner)
        if mode in ("=", "!"):
            return ("look", inner, mode == "=")
        return inner

    def escaped(self, character_class):
        char = self.take()
        if not char:
            self.fail("bad escape")
        if char in "dDsSwW":
            return ("category", char, self.flags)
        if not character_class and char in "AbBZ":
            return ("anchor", char, self.flags)
        if char in _ESCAPE_VALUES:
            char = _ESCAPE_VALUES[char]
        elif char in ("x", "u", "U"):
            width = 2 if char == "x" else (4 if char == "u" else 8)
            value = self.text[self.pos:self.pos + width]
            if len(value) != width or not all(candidate in _HEX for candidate in value):
                self.fail("incomplete escape")
            self.pos += width
            char = chr(int(value, 16))
        elif char == "0" or character_class and char in "01234567":
            value = char
            for _ in range(2):
                if self.peek() and self.peek() in "01234567":
                    value += self.take()
            char = chr(int(value, 8))
        elif char in "123456789" and not character_class:
            number = int(char + self.take()) if self.peek() and self.peek() in _DIGITS else int(char)
            if number > self.groups:
                self.fail("invalid group reference")
            return ("ref", number, self.flags)
        elif char.isascii() and char.isalpha():
            self.fail("bad escape")
        return ("char", char, self.flags)

    def character_set(self):
        inverted = self.peek() == "^"
        if inverted:
            self.pos += 1
        parts = []
        while self.peek() and (self.peek() != "]" or not parts):
            char = self.take()
            start = self.escaped(True) if char == "\\" else ("char", char, self.flags)
            if self.peek() == "-" and self.text[self.pos + 1:self.pos + 2] not in ("", "]"):
                self.pos += 1
                char = self.take()
                stop = self.escaped(True) if char == "\\" else ("char", char, self.flags)
                if start[0] != "char" or stop[0] != "char" or start[1] > stop[1]:
                    self.fail("bad character range")
                parts.append(("range", start[1], stop[1]))
            else:
                parts.append(start)
        if self.take() != "]":
            self.fail("unterminated character set")
        return ("class", parts, inverted, self.flags)


def _fold(char, flags):
    if flags & _A and not char.isascii():
        return char
    if char in ("İ", "ı"):
        return "i"
    if char == "ſ":
        return "s"
    return char.lower()


def _same(left, right, flags):
    if left == right:
        return True
    return bool(flags & _I) and _fold(left, flags) == _fold(right, flags)


def _word(char, flags):
    return bool(char) and (char == "_" or char.isalnum() and (not flags & _A or char.isascii()))


def _category(char, category, flags):
    positive = category in "dsw"
    kind = category.lower()
    if kind == "w":
        result = _word(char, flags)
    elif flags & _A and not char.isascii():
        result = False
    elif kind == "d":
        result = char.isdecimal()
    else:
        result = char.isspace()
    return result == positive


def _range_match(char, low, high, flags):
    if low <= char <= high:
        return True
    if not flags & _I or flags & _A and not char.isascii():
        return False
    folded = _fold(char, flags)
    return _fold(low, flags) <= folded <= _fold(high, flags)


def _in_class(char, parts, flags):
    for item in parts:
        if item[0] == "char" and _same(char, item[1], flags):
            return True
        if item[0] == "category" and _category(char, item[1], flags):
            return True
        if item[0] == "range" and _range_match(char, item[1], item[2], flags):
            return True
    return False


def _anchor(anchor, text, index, end, flags):
    if anchor == "A":
        return index == 0
    if anchor == "Z":
        return index == end
    if anchor == "^":
        return index == 0 or bool(flags & _M) and text[index - 1] == "\n"
    if anchor == "$":
        return index == end or index < end and text[index] == "\n" and (index == end - 1 or bool(flags & _M))
    before = _word(text[index - 1] if index else "", flags)
    after = _word(text[index] if index < end else "", flags)
    if anchor == "b":
        return before != after
    return end > 0 and before == after


def _sequence(items, part, text, position, end, captures):
    if part == len(items):
        yield position, captures
    else:
        for stop, state in _walk(items[part], text, position, end, captures):
            yield from _sequence(items, part + 1, text, stop, end, state)


def _repeated(node, text, position, end, captures, count):
    _, inner, minimum, maximum, greedy = node
    if count >= minimum and not greedy:
        yield position, captures
    if maximum is None or count < maximum:
        for stop, state in _walk(inner, text, position, end, captures):
            if stop != position or count + 1 < minimum:
                yield from _repeated(node, text, stop, end, state, count + 1)
            elif count + 1 >= minimum:
                yield stop, state
    if count >= minimum and greedy:
        yield position, captures


def _walk(node, text, position, end, captures):
    kind = node[0]
    if kind == "seq":
        yield from _sequence(node[1], 0, text, position, end, captures)
    elif kind == "alt":
        for choice in node[1]:
            yield from _walk(choice, text, position, end, captures)
    elif kind == "repeat":
        yield from _repeated(node, text, position, end, captures, 0)
    elif kind == "group":
        for stop, data in _walk(node[2], text, position, end, captures):
            changed = data.copy()
            changed[node[1]] = (position, stop)
            changed[-1] = node[1]
            yield stop, changed
    elif kind == "ref":
        first, last = captures[node[1]]
        size = last - first
        if first >= 0 and position + size <= end and all(_same(text[first + index], text[position + index], node[2]) for index in range(size)):
            yield position + size, captures
    elif kind == "look":
        found = next(_walk(node[1], text, position, end, captures), None)
        if found is not None and node[2]:
            yield position, found[1]
        elif found is None and not node[2]:
            yield position, captures
    elif kind == "anchor":
        if _anchor(node[1], text, position, end, node[2]):
            yield position, captures
    elif position < end:
        char = text[position]
        if kind == "char" and _same(char, node[1], node[2]):
            yield position + 1, captures
        elif kind == "any" and (char != "\n" or node[1] & _S):
            yield position + 1, captures
        elif kind == "category" and _category(char, node[1], node[2]):
            yield position + 1, captures
        elif kind == "class" and _in_class(char, node[1], node[3]) != node[2]:
            yield position + 1, captures


class Match:
    def __init__(self, pattern, string, pos, endpos, state):
        self.re, self.string = pattern, string
        self.pos, self.endpos = pos, endpos
        self.regs = tuple(state[:-1])
        self.lastindex = state[-1] if state[-1] else None
        self.lastgroup = next((key for key in pattern.groupindex if pattern.groupindex[key] == self.lastindex), None)

    def span(self, group=0, /):
        if isinstance(group, str):
            group = self.re.groupindex.get(group, -1)
        if not isinstance(group, int) or group < 0 or group >= len(self.regs):
            raise IndexError("no such group")
        return self.regs[group]

    def start(self, group=0, /):
        return self.span(group)[0]

    def end(self, group=0, /):
        return self.span(group)[1]

    def _group(self, selection, default=None):
        start, end = self.span(selection)
        return default if start < 0 else self.string[start:end]

    def group(self, *groups):
        if not groups:
            return self._group(0)
        if len(groups) == 1:
            return self._group(groups[0])
        return tuple(self._group(group) for group in groups)

    def __getitem__(self, selection):
        return self._group(selection)

    def groups(self, default=None):
        return tuple(self._group(i, default) for i in range(1, len(self.regs)))

    def groupdict(self, default=None):
        return {key: self._group(key, default) for key in self.re.groupindex}

    def expand(self, template):
        result = []
        index = 0
        while index < len(template):
            char = template[index]
            index += 1
            if char != "\\":
                result.append(char)
                continue
            advance = template[index:index + 1]
            index += 1
            if not advance:
                raise error("bad escape")
            if advance == "g" and template[index:index + 1] == "<":
                end = template.find(">", index + 1)
                if end < 0:
                    raise error("unterminated group reference")
                name = template[index + 1:end]
                group = int(name) if name.isdecimal() else name
                result.append(self._group(group, ""))
                index = end + 1
            elif advance in "123456789":
                if template[index:index + 1] and template[index] in _DIGITS:
                    advance += template[index]
                    index += 1
                result.append(self._group(int(advance), ""))
            elif advance in _ESCAPE_VALUES:
                result.append(_ESCAPE_VALUES[advance])
            elif advance.isascii() and advance.isalpha():
                raise error("bad escape")
            else:
                result.append("\\" + advance)
        return "".join(result)


class Pattern:
    def __init__(self, pattern, flags=0):
        if not isinstance(pattern, str):
            raise TypeError("patterns must be strings")
        if not isinstance(flags, int) or flags & ~(_A | _I | _M | _S | _U | _X):
            raise ValueError("unsupported regex flag")
        parser = _Parser(pattern, flags)
        self._tree = parser.parse()
        self.pattern, self.flags = pattern, parser.flags
        if not self.flags & _A:
            self.flags |= _U
        self.groups = parser.groups
        self.groupindex = _MappingProxyType(parser.names)

    def _bounds(self, string, pos, endpos):
        if not isinstance(string, str):
            raise TypeError("regex subjects must be strings")
        size = len(string)
        pos = max(0, min(_index_as_integer(pos), size))
        end = size if endpos is None else max(0, min(_index_as_integer(endpos), size))
        return pos, end

    def _at(self, string, index, pos, end, full, nonempty):
        state = [(-1, -1)] * (self.groups + 1) + [0]
        for stop, captures in _walk(self._tree, string, index, end, state):
            if (not full or stop == end) and (not nonempty or stop > index):
                final = captures.copy()
                final[0] = (index, stop)
                return Match(self, string, pos, end, final)
        return None

    def _seek(self, string, start, pos, end, nonempty):
        for i in range(start, end + 1):
            match = self._at(string, i, pos, end, False, nonempty and i == start)
            if match is not None:
                return match
        return None

    def match(self, string, pos=0, endpos=None):
        pos, end = self._bounds(string, pos, endpos)
        return self._at(string, pos, pos, end, False, False) if pos <= end else None

    def fullmatch(self, string, pos=0, endpos=None):
        pos, end = self._bounds(string, pos, endpos)
        return self._at(string, pos, pos, end, True, False) if pos <= end else None

    def search(self, string, pos=0, endpos=None):
        pos, end = self._bounds(string, pos, endpos)
        return self._seek(string, pos, pos, end, False)

    def scanner(self, string, pos=0, endpos=None):
        pos, end = self._bounds(string, pos, endpos)
        return _Scanner(self, string, pos, end)

    def finditer(self, string, pos=0, endpos=None):
        pos, end = self._bounds(string, pos, endpos)
        current = pos
        nonempty = False
        while current <= end:
            match = self._seek(string, current, pos, end, nonempty)
            if match is None:
                return
            yield match
            current = match.end()
            nonempty = current == match.start()

    def findall(self, string, pos=0, endpos=None):
        result = []
        for match in self.finditer(string, pos, endpos):
            if self.groups == 0:
                result.append(match.group())
            elif self.groups == 1:
                result.append(match._group(1, ""))
            else:
                result.append(match.groups(""))
        return result

    def split(self, string, maxsplit=0):
        result = []
        start, splits = 0, 0
        for match in self.finditer(string):
            if maxsplit and splits >= maxsplit:
                break
            result.append(string[start:match.start()])
            result.extend(match.groups())
            start = match.end()
            splits += 1
        result.append(string[start:])
        return result

    def subn(self, repl, string, count=0):
        parts = []
        start, replacements = 0, 0
        for match in self.finditer(string):
            if count and replacements >= count:
                break
            parts.append(string[start:match.start()])
            replacement = repl(match) if callable(repl) else match.expand(repl)
            if replacement is not None:
                parts.append(replacement)
            start = match.end()
            replacements += 1
        parts.append(string[start:])
        return "".join(parts), replacements

    def sub(self, repl, string, count=0):
        return self.subn(repl, string, count)[0]


class _Scanner:
    def __init__(self, pattern, string, pos, end):
        self._pattern = pattern
        self._string = string
        self._pos, self._end, self._current = pos, end, pos
        self._nonempty = False

    @property
    def pattern(self):
        return self._pattern

    def _step(self, search):
        if self._current > self._end:
            return None
        if search:
            match = self._pattern._seek(self._string, self._current, self._pos, self._end, self._nonempty)
        else:
            match = self._pattern._at(self._string, self._current, self._pos, self._end, False, self._nonempty)
        if match is None:
            self._current = self._end + 1
        else:
            self._current = match.end()
            self._nonempty = self._current == match.start()
        return match

    def match(self):
        return self._step(False)

    def search(self):
        return self._step(True)


def compile(pattern, flags=0):
    flags = int(flags)
    if isinstance(pattern, Pattern):
        if flags:
            raise ValueError("flags with a compiled pattern")
        return pattern
    key = pattern, flags
    if key not in _CACHE:
        if len(_CACHE) >= 512:
            _CACHE.pop(next(iter(_CACHE)))
        _CACHE[key] = Pattern(pattern, flags)
    return _CACHE[key]


def purge():
    _CACHE.clear()


def match(pattern, string, flags=0):
    return compile(pattern, flags).match(string)


def fullmatch(pattern, string, flags=0):
    return compile(pattern, flags).fullmatch(string)


def search(pattern, string, flags=0):
    return compile(pattern, flags).search(string)


def findall(pattern, string, flags=0):
    return compile(pattern, flags).findall(string)


def finditer(pattern, string, flags=0):
    return compile(pattern, flags).finditer(string)


def split(pattern, string, maxsplit=0, flags=0):
    return compile(pattern, flags).split(string, maxsplit)


def sub(pattern, repl, string, count=0, flags=0):
    return compile(pattern, flags).sub(repl, string, count)


def subn(pattern, repl, string, count=0, flags=0):
    return compile(pattern, flags).subn(repl, string, count)


def template(pattern, flags=0):
    return compile(pattern, int(flags) | 1)
