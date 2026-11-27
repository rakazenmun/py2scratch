def ascii(value, /):
    result = []
    for char in repr(value):
        code = ord(char)
        if code < 128:
            result.append(char)
        elif code < 256:
            result.append("\\x" + _base_digits(code, 16).rjust(2, "0"))
        elif code < 65536:
            result.append("\\u" + _base_digits(code, 16).rjust(4, "0"))
        else:
            result.append("\\U" + _base_digits(code, 16).rjust(8, "0"))
    return "".join(result)


def _format_options(spec):
    fill, align, sign = " ", "", "-"
    zero, alternate, negative_zero = False, False, False
    index = 0
    if len(spec) >= 2 and spec[1] in "<>=^":
        fill, align, index = spec[0], spec[1], 2
    elif spec and spec[0] in "<>=^":
        align, index = spec[0], 1
    if index < len(spec) and spec[index] in "+- ":
        sign = spec[index]
        index += 1
    if index < len(spec) and spec[index] == "z":
        negative_zero = True
        index += 1
    if index < len(spec) and spec[index] == "#":
        alternate = True
        index += 1
    if index < len(spec) and spec[index] == "0":
        zero = True
        if fill == " ":
            fill = "0"
        index += 1
    start = index
    while index < len(spec) and spec[index] in "0123456789":
        index += 1
    width = int(spec[start:index]) if index > start else 0
    grouping = ""
    if index < len(spec) and spec[index] in ",_":
        grouping = spec[index]
        index += 1
    precision = None
    if index < len(spec) and spec[index] == ".":
        index += 1
        start = index
        while index < len(spec) and spec[index] in "0123456789":
            index += 1
        if index == start:
            raise ValueError("missing format precision")
        precision = int(spec[start:index])
    kind = spec[index:]
    if len(kind) > 1:
        raise ValueError("invalid format specifier")
    return fill, align, sign, zero, alternate, negative_zero, width, grouping, precision, kind


def _group_number(text, separator, size):
    groups = []
    while len(text) > size:
        groups.append(text[-size:])
        text = text[:-size]
    groups.append(text)
    return separator.join(reversed(groups))


def _decimal_exponent(numerator, denominator):
    if not numerator:
        return 0
    exponent = len(str(numerator)) - len(str(denominator))
    if exponent >= 0:
        if numerator < denominator * 10 ** exponent:
            exponent -= 1
    elif numerator * 10 ** (-exponent) < denominator:
        exponent -= 1
    return exponent


def _scaled_round(numerator, denominator, scale):
    if scale >= 0:
        return _round_ratio(numerator * 10 ** scale, denominator)
    return _round_ratio(numerator, denominator * 10 ** (-scale))


def _fixed_format(numerator, denominator, precision, alternate):
    digits = str(_scaled_round(numerator, denominator, precision))
    if precision:
        digits = digits.rjust(precision + 1, "0")
        return digits[:-precision] + "." + digits[-precision:]
    return digits + ("." if alternate else "")


def _scientific_parts(numerator, denominator, digits):
    exponent = _decimal_exponent(numerator, denominator)
    scaled = _scaled_round(numerator, denominator, digits - 1 - exponent)
    text = str(scaled).rjust(digits, "0")
    if len(text) > digits:
        text = text[:-1]
        exponent += 1
    return text, exponent


def _exponent_suffix(exponent, upper):
    return ("E" if upper else "e") + ("+" if exponent >= 0 else "-") + str(abs(exponent)).rjust(2, "0")


def _float_format(value, precision, alternate, kind):
    if value != value:
        return "NAN" if kind in ("E", "F", "G") else "nan"
    if value == float("inf"):
        return "INF" if kind in ("E", "F", "G") else "inf"
    if kind == "":
        if precision is None:
            return str(value)
        kind = "g"
    if kind == "%":
        value *= 100.0
        if value == float("inf"):
            return "inf%"
    numerator, denominator = value.as_integer_ratio()
    if kind in ("f", "F", "%"):
        precision = 6 if precision is None else precision
        return _fixed_format(numerator, denominator, precision, alternate) + ("%" if kind == "%" else "")
    if kind in ("e", "E"):
        precision = 6 if precision is None else precision
        text, exponent = _scientific_parts(numerator, denominator, precision + 1)
        mantissa = text[0] + ("." + text[1:] if precision or alternate else "")
        return mantissa + _exponent_suffix(exponent, kind == "E")
    if kind in ("g", "G", "n"):
        precision = 6 if precision is None else max(1, precision)
        text, exponent = _scientific_parts(numerator, denominator, precision)
        if exponent < -4 or exponent >= precision:
            mantissa = text[0] + ("." + text[1:] if precision > 1 or alternate else "")
            if not alternate and "." in mantissa:
                mantissa = mantissa.rstrip("0").rstrip(".")
            return mantissa + _exponent_suffix(exponent, kind == "G")
        mantissa = _fixed_format(numerator, denominator, max(0, precision - 1 - exponent), alternate)
        if not alternate and "." in mantissa:
            mantissa = mantissa.rstrip("0").rstrip(".")
        return mantissa
    raise ValueError("invalid floating-point format code")


def _format_alignment(content, prefix, fill, alignment, width):
    text = prefix + content
    extra = max(0, width - len(text))
    if alignment == "=":
        return prefix + fill * extra + content
    if alignment == "<":
        return text + fill * extra
    if alignment == "^":
        left = extra // 2
        return fill * left + text + fill * (extra - left)
    return fill * extra + text


def format(value, format_spec="", /):
    if not isinstance(format_spec, str):
        raise TypeError("format specifier must be a string")
    method = getattr(value, "__format__", None)
    if method is not None:
        result = method(format_spec)
        if not isinstance(result, str):
            raise TypeError("__format__ must return a string")
        return result
    if not format_spec:
        return str(value)
    fill, alignment, sign, zero, alternate, negative_zero, width, grouping, precision, kind = _format_options(format_spec)
    if isinstance(value, str):
        if kind not in ("", "s") or sign != "-" or alternate or grouping or negative_zero or alignment == "=":
            raise ValueError("invalid string format specifier")
        return _format_alignment(value if precision is None else value[:precision], "", fill, alignment or "<", width)
    if not isinstance(value, (int, float)):
        raise TypeError("nonempty format specifier for unsupported object type")
    integer = isinstance(value, int) and kind in ("", "b", "c", "d", "n", "o", "x", "X")
    if not alignment:
        alignment = "=" if zero else ">"
    if integer and precision is not None:
        raise ValueError("precision not allowed in integer format")
    if integer and negative_zero:
        raise ValueError("negative zero option not allowed for integers")
    if kind == "c":
        if not integer or sign != "-" or alternate or grouping:
            raise ValueError("invalid character format")
        return _format_alignment(chr(value), "", fill, alignment, width)
    prefix = ""
    negative = value < 0 or isinstance(value, float) and str(value).startswith("-")
    if negative:
        prefix = "-"
    elif sign in ("+", " "):
        prefix = sign
    if integer:
        base = {"": 10, "d": 10, "n": 10, "b": 2, "o": 8, "x": 16, "X": 16}.get(kind)
        content = _base_digits(abs(value), base, kind == "X")
        if alternate:
            prefix += {"b": "0b", "o": "0o", "x": "0x", "X": "0X"}.get(kind, "")
        if grouping:
            if grouping == "," and base != 10:
                raise ValueError("comma grouping requires decimal numbers")
            size = 3 if base == 10 else 4
            if alignment == "=" and fill == "0":
                while len(prefix) + len(_group_number(content, grouping, size)) < width:
                    content = "0" + content
            content = _group_number(content, grouping, size)
    else:
        content = _float_format(abs(float(value)), precision, alternate, kind)
        if negative_zero and negative:
            digits = content.split("e")[0].split("E")[0].replace(".", "").replace("%", "")
            if digits and all(char == "0" for char in digits):
                prefix = sign if sign in ("+", " ") else ""
        if grouping and content[:1] in "0123456789":
            first, separator, rest = content.partition(".")
            if "e" not in first and "E" not in first:
                percent = first.endswith("%")
                if percent:
                    first = first[:-1]
                if alignment == "=" and fill == "0":
                    while len(prefix) + len(_group_number(first, grouping, 3)) + len(separator + rest) + int(percent) < width:
                        first = "0" + first
                content = _group_number(first, grouping, 3) + ("%" if percent else "") + separator + rest
    return _format_alignment(content, prefix, fill, alignment, width)


def _format_python(value, specification, conversion):
    if conversion == 115:
        value = str(value)
    elif conversion == 114:
        value = repr(value)
    elif conversion == 97:
        value = ascii(value)
    return format(value, specification)


class _StringFormatter:
    def parse(self, format_string):
        literal = ""
        index = 0
        while index < len(format_string):
            character = format_string[index]
            index += 1
            if character not in "{}":
                literal += character
                continue
            if index < len(format_string) and format_string[index] == character:
                yield literal + character, None, None, None
                literal = ""
                index += 1
                continue
            if character == "}":
                raise ValueError("single closing brace in format string")
            start = index
            bracket = False
            while index < len(format_string):
                char = format_string[index]
                if char == "[":
                    bracket = True
                elif char == "]":
                    bracket = False
                if not bracket and char in "!:}":
                    break
                if char == "{" and not bracket:
                    raise ValueError("unexpected opening brace in field name")
                index += 1
            field = format_string[start:index]
            conversion = None
            if index < len(format_string) and format_string[index] == "!":
                index += 1
                if index >= len(format_string):
                    raise ValueError("missing conversion")
                conversion = format_string[index]
                index += 1
            specification = ""
            if index < len(format_string) and format_string[index] == ":":
                index += 1
                start = index
                depth = 0
                while index < len(format_string):
                    char = format_string[index]
                    if char == "{":
                        depth += 1
                    elif char == "}":
                        if depth == 0:
                            break
                        depth -= 1
                    index += 1
                specification = format_string[start:index]
            if index >= len(format_string) or format_string[index] != "}":
                raise ValueError("invalid or unterminated replacement field")
            index += 1
            yield literal, field, specification, conversion
            literal = ""
        if literal:
            yield literal, None, None, None

    def get_value(self, key, args, kwargs):
        return args[key] if isinstance(key, int) else kwargs[key]

    def get_field(self, field_name, args, kwargs):
        index = 0
        while index < len(field_name) and field_name[index] not in ".[":
            index += 1
        first = field_name[:index]
        first = int(first) if first.isdecimal() else first
        value = self.get_value(first, args, kwargs)
        while index < len(field_name):
            character = field_name[index]
            index += 1
            start = index
            if character == ".":
                while index < len(field_name) and field_name[index] not in ".[":
                    index += 1
                value = getattr(value, field_name[start:index])
            elif character == "[":
                end = field_name.find("]", index)
                if end < 0:
                    raise ValueError("unclosed index in field")
                key = field_name[start:end]
                value = value[int(key) if key.isdecimal() else key]
                index = end + 1
            else:
                raise ValueError("invalid field accessor")
        return value, first

    def convert_field(self, value, conversion):
        if conversion is None:
            return value
        if conversion == "s":
            return str(value)
        if conversion == "r":
            return repr(value)
        if conversion == "a":
            return ascii(value)
        raise ValueError("unknown conversion")

    def format_field(self, value, format_spec):
        return format(value, format_spec)

    def check_unused_args(self, used_args, args, kwargs):
        pass

    def _vformat(self, format_string, args, kwargs, used, state, depth):
        if depth < 0:
            raise ValueError("max string recursion exceeded")
        result = []
        for literal, field, spec, conversion in self.parse(format_string):
            result.append(literal)
            if field is None:
                continue
            first = field.split(".", 1)[0].split("[", 1)[0]
            if not first:
                if state[1]:
                    raise ValueError("cannot mix manual and automatic field numbering")
                state[2] = True
                field = str(state[0]) + field
                state[0] += 1
            elif first.isdecimal():
                if state[2]:
                    raise ValueError("cannot mix manual and automatic field numbering")
                state[1] = True
            value, key = self.get_field(field, args, kwargs)
            used.add(key)
            value = self.convert_field(value, conversion)
            spec = self._vformat(spec, args, kwargs, used, state, depth - 1)
            result.append(self.format_field(value, spec))
        return "".join(result)

    def vformat(self, format_string, args, kwargs):
        used = set()
        result = self._vformat(format_string, args, kwargs, used, [0, False, False], 2)
        self.check_unused_args(used, args, kwargs)
        return result

    def format(self, format_string, /, *args, **kwargs):
        return self.vformat(format_string, args, kwargs)


def _str_format(value, /, *args, **kwargs):
    return _StringFormatter().vformat(value, args, kwargs)


def _str_format_map(value, mapping, /):
    return _StringFormatter().vformat(value, (), mapping)


def _str_percent(template, arguments):
    positional = arguments if isinstance(arguments, tuple) else (arguments,)
    index = cursor = 0
    result = []
    mapping_used = False
    while cursor < len(template):
        char = template[cursor]
        cursor += 1
        if char != "%":
            result.append(char)
            continue
        if cursor < len(template) and template[cursor] == "%":
            result.append("%")
            cursor += 1
            continue
        mapped = False
        if cursor < len(template) and template[cursor] == "(":
            end = template.find(")", cursor + 1)
            if end < 0:
                raise ValueError("incomplete mapping key")
            value = arguments[template[cursor + 1:end]]
            cursor = end + 1
            mapped = mapping_used = True
        flags = ""
        while cursor < len(template) and template[cursor] in "#0- +":
            flags += template[cursor]
            cursor += 1
        width = ""
        if cursor < len(template) and template[cursor] == "*":
            size = int(positional[index])
            index += 1
            if size < 0:
                flags += "-"
            width = str(abs(size))
            cursor += 1
        else:
            while cursor < len(template) and template[cursor] in "0123456789":
                width += template[cursor]
                cursor += 1
        precision = ""
        if cursor < len(template) and template[cursor] == ".":
            cursor += 1
            precision = "."
            if cursor < len(template) and template[cursor] == "*":
                precision += str(max(0, int(positional[index])))
                index += 1
                cursor += 1
            else:
                while cursor < len(template) and template[cursor] in "0123456789":
                    precision += template[cursor]
                    cursor += 1
            if precision == ".":
                precision += "0"
        if cursor < len(template) and template[cursor] in "hlL":
            cursor += 1
        if cursor >= len(template):
            raise ValueError("incomplete format")
        kind = template[cursor]
        cursor += 1
        if not mapped:
            if index >= len(positional):
                raise TypeError("not enough arguments for format string")
            value = positional[index]
            index += 1
        if kind in "sra":
            text = str(value) if kind == "s" else repr(value) if kind == "r" else ascii(value)
            if precision:
                text = text[:int(precision[1:])]
            result.append(text.ljust(int(width)) if width and "-" in flags else text.rjust(int(width)) if width else text)
        elif kind == "c":
            text = chr(value) if isinstance(value, int) else value
            if not isinstance(text, str) or len(text) != 1:
                raise TypeError("%c requires a character or integer")
            result.append(text.ljust(int(width)) if "-" in flags and width else text.rjust(int(width)) if width else text)
        else:
            alignment = "<" if "-" in flags else ""
            prefix = alignment + ("+" if "+" in flags else " " if " " in flags else "") + ("#" if "#" in flags else "")
            if "0" in flags and "-" not in flags:
                prefix += "0"
            if kind in "diuoxX":
                value = int(value)
                actual = "d" if kind in "diu" else kind
                if precision:
                    digits = _base_digits(abs(value), {"d":10, "o":8, "x":16, "X":16}[actual], actual == "X")
                    prefix_length = int(precision[1:]) + int(value < 0 or "+" in flags or " " in flags)
                    if "#" in flags and actual != "d":
                        prefix_length += 2
                    width = str(max(int(width or "0"), prefix_length, len(digits)))
                    prefix += "0" if not prefix.endswith("0") else ""
                result.append(format(value, prefix + width + actual))
            elif kind in "efgEFG":
                result.append(format(float(value), prefix + width + precision + kind))
            else:
                raise ValueError("unsupported percent format")
    if not mapping_used and index != len(positional):
        mapping_argument = isinstance(arguments, (dict, list)) or (not isinstance(arguments, (tuple, str, bytes)) and hasattr(arguments, "__getitem__"))
        if index != 0 or not mapping_argument:
            raise TypeError("not all arguments converted during string formatting")
    return "".join(result)


def hash(value, /):
    if isinstance(value, (list, dict, set)):
        raise TypeError("unhashable type")
    modulus = (1 << 61) - 1
    if isinstance(value, (int, float)):
        if isinstance(value, float):
            if value != value:
                return id(value)
            if abs(value) == float("inf"):
                return 314159 if value > 0 else -314159
            numerator, denominator = value.as_integer_ratio()
        else:
            numerator, denominator = int(value), 1
        result = abs(numerator) * pow(denominator, -1, modulus) % modulus
        result = -result if numerator < 0 else result
    elif isinstance(value, (str, bytes)):
        result = 2166136261
        for item in value:
            result = (result ^ (ord(item) if isinstance(item, str) else item)) * 16777619 % modulus
    elif isinstance(value, tuple):
        result = 0x345678
        for item in value:
            result = ((result ^ hash(item)) * 1000003) % modulus
        result ^= len(value)
    else:
        method = getattr(value, "__hash__", None)
        if method is None and hasattr(value, "__hash__"):
            raise TypeError("unhashable type")
        if method is not None:
            result = method()
            if not isinstance(result, int):
                raise TypeError("__hash__ must return an integer")
        else:
            result = id(value)
    return -2 if result == -1 else result
