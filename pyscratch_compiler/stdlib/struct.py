import math as _math


class error(Exception):
    pass


_FORMATS = {"x": 1, "c": 1, "b": 1, "B": 1, "?": 1, "h": 2, "H": 2, "e": 2,
            "i": 4, "I": 4, "l": 4, "L": 4, "q": 8, "Q": 8, "f": 4, "d": 8,
            "n": 8, "N": 8, "P": 8, "s": 1, "p": 1}
_SIGNED = "bhilqn"
_FLOATS = {"e": (5, 10), "f": (8, 23), "d": (11, 52)}
_ORDER = "<"


def _layout(format):
    if not isinstance(format, str):
        raise TypeError("format must be a string")
    order = "@"
    if format and format[0] in "@=<>!":
        order, format = format[0], format[1:]
    little = order in ("@", "=", "<")
    offset = 0
    values = 0
    fields = []
    index = 0
    while index < len(format):
        if format[index] in " \t\r\n\v\f":
            index += 1
            continue
        digits = ""
        while index < len(format) and format[index] in "0123456789":
            digits += format[index]
            index += 1
        count = int(digits) if digits else 1
        if index >= len(format):
            raise error("repeat count given without format specifier")
        code = format[index]
        index += 1
        if code not in _FORMATS or (code in "nNP" and order != "@"):
            raise error("bad char in struct format")
        size = _FORMATS[code]
        if order == "@" and code in "lL":
            size = 8
        align = size if order == "@" else 1
        offset += (-offset) % align
        if code == "s" or code == "p":
            fields.append((code, offset, count, 1))
            offset += count
            values += 1
        elif code == "x":
            offset += count
        elif count:
            fields.append((code, offset, size, count))
            offset += size * count
            values += count
    return little, offset, values, fields


def _round_exact(top, bottom):
    quotient, remainder = divmod(top, bottom)
    if 2 * remainder > bottom or (2 * remainder == bottom and quotient % 2):
        quotient += 1
    return quotient


def _float_bits(value, code, width):
    if not isinstance(value, (int, float, bool)):
        raise error("required argument is not a float")
    value = float(value)
    exponent_bits, fraction_bits = _FLOATS[code]
    sign = 1 << (8 * width - 1) if _math.copysign(1.0, value) < 0 else 0
    top_exponent = (1 << exponent_bits) - 1
    if _math.isnan(value):
        return sign + (top_exponent << fraction_bits) + (1 << (fraction_bits - 1))
    if _math.isinf(value):
        return sign + (top_exponent << fraction_bits)
    if not value:
        return sign
    numerator, denominator = abs(value).as_integer_ratio()
    bias = (1 << (exponent_bits - 1)) - 1
    exponent = numerator.bit_length() - denominator.bit_length()
    if exponent >= 0:
        if numerator < denominator << exponent:
            exponent -= 1
    elif numerator << -exponent < denominator:
        exponent -= 1
    stored_exp = max(exponent + bias, 1)
    power = fraction_bits + bias - stored_exp
    if power >= 0:
        mantissa = _round_exact(numerator << power, denominator)
    else:
        mantissa = _round_exact(numerator, denominator << -power)
    if mantissa >= 1 << (fraction_bits + 1):
        mantissa //= 2
        stored_exp += 1
    if stored_exp >= top_exponent:
        raise OverflowError("float too large for format")
    if mantissa < 1 << fraction_bits:
        return sign + mantissa
    return sign + (stored_exp << fraction_bits) + mantissa - (1 << fraction_bits)


def _bits_float(bits, code, width):
    exponent_bits, fraction_bits = _FLOATS[code]
    sign = -1.0 if bits >> (8 * width - 1) else 1.0
    fraction = bits % (1 << fraction_bits)
    top_exponent = (1 << exponent_bits) - 1
    exponent = (bits >> fraction_bits) & top_exponent
    if exponent == top_exponent:
        return _math.nan if fraction else sign * _math.inf
    if exponent == 0 and not fraction:
        return _math.copysign(0.0, sign)
    bias = (1 << (exponent_bits - 1)) - 1
    if exponent:
        fraction += 1 << fraction_bits
    scale = max(1, exponent) - bias - fraction_bits
    value = float(fraction)
    while scale < -100:
        value *= 7.888609052210118e-31
        scale += 100
    value *= 2.0 ** scale
    return sign * value


def _integer_bytes(number, size, little, signed):
    if not isinstance(number, int):
        raise error("required argument is not an integer")
    limit = 1 << (size * 8)
    if (signed and not -limit // 2 <= number < limit // 2) or (not signed and not 0 <= number < limit):
        raise error("integer out of range")
    if number < 0:
        number += limit
    out = []
    for _ in range(size):
        out.append(number % 256)
        number //= 256
    return out if little else out[::-1]


def _read_integer(data, offset, width, little, signed):
    indices = range(offset + width - 1, offset - 1, -1) if little else range(offset, offset + width)
    number = 0
    for index in indices:
        number = number * 256 + data[index]
    limit = 1 << (width * 8)
    return number - limit if signed and number >= limit // 2 else number


class Struct:
    def __init__(self, format):
        self.format = format
        self._little, self.size, self._count, self._fields = _layout(format)

    def pack(self, *values):
        if len(values) != self._count:
            raise error("wrong number of values to pack")
        output = [0] * self.size
        index = 0
        for code, offset, width, count in self._fields:
            for repeat in range(count):
                value = values[index]
                index += 1
                start = offset + repeat * width
                if code in "csp":
                    if not isinstance(value, bytes):
                        raise error("required argument is not bytes")
                    if code == "c" and len(value) != 1:
                        raise error("char format requires a bytes object of length 1")
                    if code == "p":
                        if width > 0:
                            output[start] = min(len(value), width - 1, 255)
                            for j in range(min(width - 1, len(value))):
                                output[start + j + 1] = value[j]
                    else:
                        for j in range(min(width, len(value))):
                            output[start + j] = value[j]
                else:
                    if code == "?":
                        value = 1 if value else 0
                    elif code in _FLOATS:
                        value = _float_bits(value, code, width)
                    chunk = _integer_bytes(value, width, self._little, code in _SIGNED)
                    for j, byte in enumerate(chunk):
                        output[start + j] = byte
        return bytes(output)

    def unpack(self, buffer, /):
        if len(buffer) != self.size:
            raise error("buffer length does not match format")
        return self.unpack_from(buffer)

    def unpack_from(self, buffer, offset=0):
        if not isinstance(offset, int):
            raise TypeError("offset must be an integer")
        if offset < 0:
            offset += len(buffer)
        if offset < 0 or len(buffer) - offset < self.size:
            raise error("buffer is too small")
        values = []
        for code, start, width, count in self._fields:
            for repeat in range(count):
                pos = start + offset + repeat * width
                if code in "cs":
                    value = bytes(buffer[pos:pos + width])
                elif code == "p":
                    value = bytes(buffer[pos + 1:pos + 1 + min(buffer[pos], width - 1)]) if width else b""
                else:
                    value = _read_integer(buffer, pos, width, self._little, code in _SIGNED)
                    if code == "?":
                        value = bool(value)
                    elif code in _FLOATS:
                        value = _bits_float(value, code, width)
                values.append(value)
        return tuple(values)

    def pack_into(self, buffer, offset, /, *values):
        if offset < 0:
            offset += len(buffer)
        if offset < 0 or offset + self.size > len(buffer):
            raise error("buffer is too small")
        packed = self.pack(*values)
        for j, byte in enumerate(packed):
            buffer[offset + j] = byte

    def iter_unpack(self, buffer, /):
        if not self.size or len(buffer) % self.size:
            raise error("buffer size must be a multiple of the struct size")
        return self._iterate(buffer)

    def _iterate(self, buffer):
        for offset in range(0, len(buffer), self.size):
            yield self.unpack_from(buffer, offset)


def calcsize(format, /):
    return Struct(format).size


def pack(format, /, *values):
    return Struct(format).pack(*values)


def unpack(format, buffer, /):
    return Struct(format).unpack(buffer)


def unpack_from(format, /, buffer, offset=0):
    return Struct(format).unpack_from(buffer, offset)


def pack_into(format, buffer, offset, /, *values):
    Struct(format).pack_into(buffer, offset, *values)


def iter_unpack(format, buffer, /):
    return Struct(format).iter_unpack(buffer)
