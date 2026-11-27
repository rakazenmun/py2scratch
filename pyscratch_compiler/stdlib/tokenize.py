from token import *
from collections import namedtuple as _namedtuple
import re as _re

TokenInfo = _namedtuple("TokenInfo", "type string start end line", module="tokenize")


def _exact_type(self):
    return EXACT_TOKEN_TYPES.get(self.string, OP) if self.type == OP else self.type


def _token_repr(self):
    return ("TokenInfo(type=" + str(self.type) + " (" + tok_name.get(self.type, str(self.type)) +
            "), string=" + repr(self.string) + ", start=" + repr(self.start) + ", end=" + repr(self.end) +
            ", line=" + repr(self.line) + ")")


TokenInfo.exact_type = property(_exact_type)
TokenInfo.__repr__ = _token_repr
TokenInfo.__str__ = _token_repr


class TokenError(Exception):
    pass


class StopTokenizing(Exception):
    pass


_cookie = _re.compile(r"^[ \t\f]*#.*?coding[:=][ \t]*([-\w.]+)")
_blank_comment = _re.compile(r"^[ \t\f]*(?:#|[\r\n]|$)")
_number = _re.compile(r"(?:0[xX](?:_?[0-9a-fA-F])+|0[bB](?:_?[01])+|0[oO](?:_?[0-7])+|(?:(?:[0-9](?:_?[0-9])*)?\.[0-9](?:_?[0-9])*|[0-9](?:_?[0-9])*\.)(?:[eE][+-]?[0-9](?:_?[0-9])*)?[jJ]?|[0-9](?:_?[0-9])*(?:[eE][+-]?[0-9](?:_?[0-9])*)?[jJ]?)")
_operators = sorted(EXACT_TOKEN_TYPES, key=len, reverse=True)
_prefixes = ("r", "u", "b", "br", "rb", "f", "fr", "rf")


def _encoding_name(value):
    name = value.lower().replace("_", "-")
    if name.startswith("utf-8") or name in ("utf8", "utf"):
        return "utf-8"
    if name in ("latin-1", "iso-8859-1", "latin1", "iso8859-1"):
        return "iso-8859-1"
    return value


def detect_encoding(readline):
    first = readline()
    bom = first[:3] == b"\xef\xbb\xbf"
    if bom:
        first = first[3:]
    default = "utf-8-sig" if bom else "utf-8"
    if not first:
        return default, []
    try:
        line = first.decode("utf-8")
    except UnicodeDecodeError:
        raise SyntaxError("invalid or missing encoding declaration")
    match = _cookie.match(line)
    if match:
        encoding = _encoding_name(match.group(1))
        if bom and encoding != "utf-8":
            raise SyntaxError("encoding problem: utf-8")
        return (default if bom else encoding), [first]
    if not _blank_comment.match(line):
        return default, [first]
    second = readline()
    if not second:
        return default, [first]
    try:
        match = _cookie.match(second.decode("utf-8"))
    except UnicodeDecodeError:
        raise SyntaxError("invalid or missing encoding declaration")
    if match:
        encoding = _encoding_name(match.group(1))
        if bom and encoding != "utf-8":
            raise SyntaxError("encoding problem: utf-8")
        return (default if bom else encoding), [first, second]
    return default, [first, second]


def _lines(readline):
    result = []
    while True:
        try:
            line = readline()
        except StopIteration:
            break
        if not line:
            break
        result.append(line)
    return result


def _quote_at(line, start):
    if line[start] in ("'", '"'):
        return start
    for width in (2, 1):
        stop = start + width
        if stop < len(line) and line[stop] in ("'", '"') and line[start:stop].lower() in _prefixes:
            return stop
    return -1


def _string_token(lines, row, start, quote):
    line = lines[row]
    prefix = line[start:quote].lower()
    if "f" in prefix:
        raise NotImplementedError("f-string internals are not supported by the bundled tokenizer")
    mark = line[quote]
    width = 3 if line[quote:quote + 3] == mark * 3 else 1
    closing = mark * width
    position = quote + width
    text = line[start:position]
    first_row = row
    while row < len(lines):
        line = lines[row]
        while position < len(line):
            if line.startswith(closing, position):
                text += closing
                position += width
                return text, row, position, "".join(lines[first_row:row + 1])
            char = line[position]
            text += char
            position += 1
            if char == "\\":
                if position < len(line):
                    text += line[position]
                    position += 1
                    if text.endswith("\\\r") and position < len(line) and line[position] == "\n":
                        text += "\n"
                        position += 1
            elif char in "\r\n" and width == 1:
                raise TokenError("unterminated string literal", (first_row + 1, start))
        if width == 1 and not text.endswith(("\\\n", "\\\r\n")):
            raise TokenError("unterminated string literal", (first_row + 1, start))
        row += 1
        position = 0
    raise TokenError("EOF in multi-line string", (first_row + 1, start))


def _generate(lines):
    indents = [0]
    brackets = []
    row = 0
    continued = False
    while row < len(lines):
        line = lines[row]
        position, column = 0, 0
        if not brackets and not continued:
            while position < len(line) and line[position] in " \t\f":
                char = line[position]
                column = column + 1 if char == " " else (column // 8 + 1) * 8 if char == "\t" else 0
                position += 1
            blank = position >= len(line) or line[position] in "#\r\n"
            if blank:
                ending = len(line.rstrip("\r\n"))
                if position < ending and line[position] == "#":
                    yield TokenInfo(COMMENT, line[position:ending], (row + 1, position), (row + 1, ending), line)
                if ending < len(line) or position < ending:
                    yield TokenInfo(NL, line[ending:], (row + 1, ending), (row + 1, len(line)), line)
                row += 1
                continue
            if column > indents[-1]:
                indents.append(column)
                yield TokenInfo(INDENT, line[:position], (row + 1, 0), (row + 1, position), line)
            elif column < indents[-1]:
                if column not in indents:
                    raise IndentationError("unindent does not match any outer indentation level")
                while column < indents[-1]:
                    indents.pop()
                    yield TokenInfo(DEDENT, "", (row + 1, position), (row + 1, position), line)
        continued = False
        emitted_newline = False
        while position < len(line):
            char = line[position]
            if char in " \t\f":
                position += 1
                continue
            start, first_row = position, row
            physical = line
            if char in "\r\n":
                position = len(line) if line[position:] in ("\n", "\r\n", "\r") else position + 1
                kind = NL if brackets else NEWLINE
                emitted_newline = True
            elif char == "#":
                position = len(line.rstrip("\r\n"))
                kind = COMMENT
            elif char == "\\" and line[position:] in ("\\\n", "\\\r\n"):
                continued = True
                break
            else:
                quote = _quote_at(line, position)
                if quote >= 0:
                    value, row, position, physical = _string_token(lines, row, position, quote)
                    yield TokenInfo(STRING, value, (first_row + 1, start), (row + 1, position), physical)
                    line = lines[row]
                    continue
                if char.isidentifier():
                    position += 1
                    while position < len(line) and ("A" + line[position]).isidentifier():
                        position += 1
                    kind = NAME
                elif char in "0123456789" or char == "." and position + 1 < len(line) and line[position + 1] in "0123456789":
                    match = _number.match(line, position)
                    if match is None:
                        raise TokenError("invalid numeric token", (row + 1, position))
                    position = match.end()
                    kind = NUMBER
                else:
                    operator = next((op for op in _operators if line.startswith(op, position)), None)
                    if operator is None:
                        raise TokenError("invalid token", (row + 1, position))
                    position += len(operator)
                    kind = OP
                    if operator in ("(", "[", "{"):
                        brackets.append(operator)
                    elif operator in (")", "]", "}"):
                        if not brackets or {"(": ")", "[": "]", "{": "}"}[brackets[-1]] != operator:
                            raise TokenError("unmatched bracket", (row + 1, start))
                        brackets.pop()
            yield TokenInfo(kind, line[start:position], (first_row + 1, start), (row + 1, position), physical)
        if not emitted_newline and not continued and not brackets:
            yield TokenInfo(NEWLINE, "", (row + 1, len(line)), (row + 1, len(line) + 1), "")
        row += 1
    if brackets or continued:
        raise TokenError("EOF in multi-line statement", (row + 1, 0))
    while len(indents) > 1:
        indents.pop()
        yield TokenInfo(DEDENT, "", (row + 1, 0), (row + 1, 0), "")
    yield TokenInfo(ENDMARKER, "", (row + 1, 0), (row + 1, 0), "")


def generate_tokens(readline):
    yield from _generate(_lines(readline))


def tokenize(readline):
    encoding, consumed = detect_encoding(readline)
    yield TokenInfo(ENCODING, "utf-8" if encoding == "utf-8-sig" else encoding, (0, 0), (0, 0), "")
    lines = consumed + _lines(readline)
    decode = "utf-8" if encoding == "utf-8-sig" else encoding
    yield from _generate([line.decode(decode) for line in lines])


def untokenize(iterable):
    tokens = list(iterable)
    encoding = None
    output = ""
    row, column = 1, 0
    indent = []
    pair_mode = any(len(token) == 2 for token in tokens)
    for token in tokens:
        kind, value = token[0], token[1]
        if kind == ENCODING:
            encoding = value
            continue
        if kind == ENDMARKER:
            break
        if pair_mode:
            if kind == INDENT:
                indent.append(value)
            elif kind == DEDENT:
                indent.pop()
            elif kind in (NEWLINE, NL):
                output = output.rstrip(" ") + value
                column = 0
            else:
                if column == 0 and indent:
                    output += indent[-1]
                output += value + " "
                column += len(value) + 1
            continue
        if kind == DEDENT:
            continue
        target_row, target_column = token[2]
        if target_row > row:
            output += "\\\n" * (target_row - row)
            row, column = target_row, 0
        if target_column > column:
            output += " " * (target_column - column)
        output += value
        row, column = token[3]
        if kind in (NEWLINE, NL) and value.endswith("\n"):
            row, column = row + 1, 0
    return output if encoding is None else output.encode(encoding)
