from token import (
    tok_name, ISTERMINAL, ISNONTERMINAL, ISEOF, EXACT_TOKEN_TYPES, ENDMARKER, NAME, NUMBER,
    STRING, NEWLINE, INDENT, DEDENT, LPAR, RPAR, LSQB, RSQB, COLON, COMMA, SEMI, PLUS,
    MINUS, STAR, SLASH, VBAR, AMPER, LESS, GREATER, EQUAL, DOT, PERCENT, LBRACE, RBRACE,
    EQEQUAL, NOTEQUAL, LESSEQUAL, GREATEREQUAL, TILDE, CIRCUMFLEX, LEFTSHIFT, RIGHTSHIFT,
    DOUBLESTAR, PLUSEQUAL, MINEQUAL, STAREQUAL, SLASHEQUAL, PERCENTEQUAL, AMPEREQUAL,
    VBAREQUAL, CIRCUMFLEXEQUAL, LEFTSHIFTEQUAL, RIGHTSHIFTEQUAL, DOUBLESTAREQUAL,
    DOUBLESLASH, DOUBLESLASHEQUAL, AT, ATEQUAL, RARROW, ELLIPSIS, COLONEQUAL, EXCLAMATION,
    OP, AWAIT, ASYNC, TYPE_IGNORE, TYPE_COMMENT, SOFT_KEYWORD, FSTRING_START,
    FSTRING_MIDDLE, FSTRING_END, COMMENT, NL, ERRORTOKEN, ENCODING, N_TOKENS, NT_OFFSET,
)
from token import __all__ as _token_exports
from collections import namedtuple as _namedtuple
import re as _re

__all__ = _token_exports + [
    'tokenize', 'generate_tokens', 'detect_encoding', 'untokenize', 'TokenInfo',
]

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


def _lex_atom(line, position):
    char = line[position]
    if char.isidentifier():
        stop = position + 1
        while stop < len(line) and ("A" + line[stop]).isidentifier():
            stop += 1
        return NAME, stop
    if char in "0123456789" or char == "." and position + 1 < len(line) and line[position + 1] in "0123456789":
        match = _number.match(line, position)
        if match is not None:
            return NUMBER, match.end()
    for operator in _operators:
        if line.startswith(operator, position):
            return OP, position + len(operator)
    return ERRORTOKEN, position + 1


def _expression_token(lines, row, position):
    line = lines[row]
    quote = _quote_at(line, position)
    if quote >= 0:
        if "f" in line[position:quote].lower():
            return _fstring(lines, row, position, quote)
        value, end_row, end_column, physical = _string_token(lines, row, position, quote)
        token = TokenInfo(STRING, value, (row + 1, position), (end_row + 1, end_column), physical)
        return [token], end_row, end_column
    kind, end_column = _lex_atom(line, position)
    if kind == ERRORTOKEN:
        raise TokenError("invalid token", (row + 1, position))
    token = TokenInfo(kind, line[position:end_column], (row + 1, position), (row + 1, end_column), line)
    return [token], row, end_column


def _fstring(lines, row, start, quote):
    line = lines[row]
    mark = line[quote]
    closing = mark * (3 if line[quote:quote + 3] == mark * 3 else 1)
    raw = "r" in line[start:quote].lower()
    position = quote + len(closing)
    tokens = [TokenInfo(FSTRING_START, line[start:position], (row + 1, start), (row + 1, position), line)]
    row, position = _fstring_text(lines, row, position, closing, raw, False, tokens)
    return tokens, row, position


def _fstring_text(lines, row, position, closing, raw, format_spec, tokens):
    start_row, start_column = row, position
    value = ""
    while row < len(lines):
        line = lines[row]
        if position >= len(line):
            row += 1
            position = 0
            continue
        char = line[position]
        end = (row + 1, position)
        start = (start_row + 1, start_column)
        closes_string = not format_spec and line.startswith(closing, position)
        escaped_brace = not format_spec and char in "{}" and line[position:position + 2] == char * 2
        if escaped_brace:
            tokens.append(TokenInfo(FSTRING_MIDDLE, value + char, start, (row + 1, position + 1),
                                    "".join(lines[start_row:row + 1])))
            position += 2
            start_row, start_column = row, position
            value = ""
        elif closes_string or char in "{}":
            if value or format_spec:
                tokens.append(TokenInfo(FSTRING_MIDDLE, value, start, end, "".join(lines[start_row:row + 1])))
            if closes_string:
                position += len(closing)
                tokens.append(TokenInfo(FSTRING_END, closing, end, (row + 1, position), line))
                return row, position
            if char == "}" and not format_spec:
                raise TokenError("single closing brace in f-string", end)
            tokens.append(TokenInfo(OP, char, end, (row + 1, position + 1), line))
            if char == "}":
                return row, position + 1
            row, position = _fstring_field(lines, row, position + 1, closing, raw, tokens)
            start_row, start_column = row, position
            value = ""
        elif char == "\\" and position + 1 < len(line):
            stop = position + 1
            after = line[stop]
            if after == "N" and not raw and line[stop + 1:stop + 2] == "{":
                finish = line.find("}", stop + 2)
                if finish != -1:
                    position = finish + 1
                    value += line[stop - 1:position]
                    tokens.append(TokenInfo(FSTRING_MIDDLE, value, start, (row + 1, position),
                                            "".join(lines[start_row:row + 1])))
                    start_row, start_column = row, position
                    value = ""
                    continue
            elif after in ("\\", "\n", "\r", closing[0]):
                stop += 1
                if after == "\r" and line[stop:stop + 1] == "\n":
                    stop += 1
            value += line[position:stop]
            position = stop
        else:
            if char in "\r\n" and len(closing) == 1 and not format_spec:
                raise TokenError("unterminated f-string literal", start)
            value += char
            position += 1
    raise TokenError("EOF in f-string", (start_row + 1, start_column))


def _fstring_field(lines, row, position, closing, raw, tokens):
    brackets = []
    while row < len(lines):
        line = lines[row]
        if position >= len(line):
            row += 1
            position = 0
            continue
        char = line[position]
        if char in " \t\f":
            position += 1
            continue
        start = (row + 1, position)
        if char in ":}" and not brackets:
            tokens.append(TokenInfo(OP, char, start, (row + 1, position + 1), line))
            if char == ":":
                return _fstring_text(lines, row, position + 1, closing, raw, True, tokens)
            return row, position + 1
        if char == "#" or char in "\r\n":
            stop = len(line.rstrip("\r\n")) if char == "#" else len(line)
            tokens.append(TokenInfo(COMMENT if char == "#" else NL, line[position:stop],
                                    start, (row + 1, stop), line))
            position = stop
            continue
        if char == "\\" and line[position:] in ("\\\n", "\\\r\n"):
            row += 1
            position = 0
            continue
        items, row, position = _expression_token(lines, row, position)
        if len(items) == 1 and items[0].type == OP:
            operator = items[0].string
            if operator in ("(", "[", "{"):
                brackets.append(operator)
            elif operator in (")", "]", "}"):
                if not brackets or {"(": ")", "[": "]", "{": "}"}[brackets[-1]] != operator:
                    raise TokenError("unmatched bracket in f-string", start)
                brackets.pop()
        tokens.extend(items)
    raise TokenError("EOF in f-string expression", (row + 1, 0))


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
                items, row, position = _expression_token(lines, row, position)
                if len(items) == 1 and items[0].type == OP:
                    operator = items[0].string
                    if operator in ("(", "[", "{"):
                        brackets.append(operator)
                    elif operator in (")", "]", "}"):
                        if not brackets or {"(": ")", "[": "]", "{": "}"}[brackets[-1]] != operator:
                            raise TokenError("unmatched bracket", (row + 1, start))
                        brackets.pop()
                yield from items
                line = lines[row]
                continue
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


def _escape_fstring_braces(value):
    output = []
    named = False
    for index, char in enumerate(value):
        if char == "{":
            end = index - 1
            start = end
            while start > 0 and value[start - 1] == "\\":
                start -= 1
            named = end >= 0 and value[end] == "N" and (end - start) % 2 != 0
            if not named:
                output.append(char)
        elif char == "}":
            if not named:
                output.append(char)
            named = False
        output.append(char)
    return "".join(output)


def untokenize(iterable):
    tokens = list(iterable)
    encoding = None
    output = ""
    row, column = 1, 0
    indent = []
    pair_mode = any(len(token) == 2 for token in tokens)
    in_fstring = 0
    previous_type = None
    previous_value = ""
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
                continue
            if kind == DEDENT:
                indent.pop()
                continue
            if kind == FSTRING_START:
                in_fstring += 1
            elif kind == FSTRING_END:
                in_fstring -= 1
            elif kind == FSTRING_MIDDLE:
                value = _escape_fstring_braces(value)
            if kind in (NEWLINE, NL):
                output += value
                column = 0
            else:
                if column == 0 and indent:
                    output += indent[-1]
                if kind in (STRING, FSTRING_START) and previous_type in (STRING, FSTRING_END):
                    output += " "
                if in_fstring and kind == OP and value in "{}" and previous_value == value:
                    output += " "
                if kind in (NAME, NUMBER):
                    value += " "
                output += value
                column += len(value)
            previous_type, previous_value = kind, value
            continue
        if kind == DEDENT:
            continue
        target_row, target_column = token[2]
        if target_row > row:
            output += "\\\n" * (target_row - row)
            row, column = target_row, 0
        if target_column > column:
            output += " " * (target_column - column)
        end_row, end_column = token[3]
        if kind == FSTRING_MIDDLE and ("{" in value or "}" in value):
            value = _escape_fstring_braces(value)
            last_line = value.split("\n")[-1]
            end_column += last_line.count("{{") + last_line.count("}}")
        output += value
        row, column = end_row, end_column
        if kind in (NEWLINE, NL) and value.endswith("\n"):
            row, column = row + 1, 0
    return output if encoding is None else output.encode(encoding)
