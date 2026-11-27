from binascii import Error as _Error, hexlify as _hexlify, unhexlify as _unhexlify

_B64 = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
_B32 = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
_B32_HEX = b"0123456789ABCDEFGHIJKLMNOPQRSTUV"


def _as_bytes(value):
    if isinstance(value, str):
        try:
            return value.encode("ascii")
        except UnicodeEncodeError:
            raise ValueError("string argument must contain only ASCII characters")
    if not isinstance(value, bytes):
        raise TypeError("expected bytes or an ASCII string")
    return value


def _encode(data, alphabet, width, padding):
    if not isinstance(data, bytes):
        raise TypeError("encoding expects bytes")
    output = []
    buffer, bits = 0, 0
    base = 2 ** width
    for byte in data:
        buffer = buffer * 256 + byte
        bits += 8
        while bits >= width:
            bits -= width
            scale = 2 ** bits
            output.append(alphabet[buffer // scale])
            buffer %= scale
    if bits:
        output.append(alphabet[buffer * 2 ** (width - bits)])
    for _ in range((-len(output)) % padding):
        output.append(61)
    return bytes(output)


def b64encode(s, altchars=None):
    alphabet = _B64
    if altchars is not None:
        assert len(altchars) == 2
        alphabet = _B64[:62] + altchars
    return _encode(s, alphabet, 6, 4)


def b64decode(s, altchars=None, validate=False):
    data = _as_bytes(s)
    values = {byte: index for index, byte in enumerate(_B64)}
    if altchars is not None:
        altchars = _as_bytes(altchars)
        assert len(altchars) == 2
        values[altchars[0]], values[altchars[1]] = 62, 63
    result = []
    buffer, bits, valid, pads = 0, 0, 0, 0
    for index, byte in enumerate(data):
        if byte == 61:
            remainder = valid % 4
            if remainder < 2:
                if validate and remainder == 0:
                    raise _Error("leading padding not allowed")
                if validate:
                    pads += 1
                continue
            pads += 1
            if remainder + pads >= 4:
                if validate and index + 1 < len(data):
                    raise _Error("excess data after padding")
                return bytes(result)
            continue
        code = values.get(byte)
        if code is None:
            if validate:
                raise _Error("only base64 data is allowed")
            continue
        if pads and validate:
            raise _Error("discontinuous padding")
        pads = 0
        valid += 1
        buffer = buffer * 64 + code
        bits += 6
        if bits >= 8:
            bits -= 8
            scale = 2 ** bits
            result.append(buffer // scale)
            buffer %= scale
    if valid % 4:
        raise _Error("incorrect padding")
    return bytes(result)


def standard_b64encode(s):
    return b64encode(s)


def standard_b64decode(s):
    return b64decode(s)


def urlsafe_b64encode(s):
    return b64encode(s, b"-_")


def urlsafe_b64decode(s):
    return b64decode(s, b"-_")


def b32encode(s):
    return _encode(s, _B32, 5, 8)


def b32hexencode(s):
    return _encode(s, _B32_HEX, 5, 8)


def _b32decode(data, alphabet, casefold, map01):
    data = _as_bytes(data)
    if len(data) % 8:
        raise _Error("incorrect padding")
    values = {byte: index for index, byte in enumerate(alphabet)}
    if casefold:
        for index, byte in enumerate(alphabet):
            if 65 <= byte <= 90:
                values[byte + 32] = index
    if map01 is not None:
        map01 = _as_bytes(map01)
        assert len(map01) == 1
        values[48] = values[79]
        if map01[0] not in values:
            raise _Error("invalid map01")
        values[49] = values[map01[0]]
    size = len(data)
    while size and data[size - 1] == 61:
        size -= 1
    if len(data) - size not in (0, 1, 3, 4, 6):
        raise _Error("incorrect padding")
    output = []
    buffer, bits = 0, 0
    for i in range(size):
        code = values.get(data[i])
        if code is None:
            raise _Error("non-base32 digit found")
        buffer = buffer * 32 + code
        bits += 5
        if bits >= 8:
            bits -= 8
            scale = 2 ** bits
            output.append(buffer // scale)
            buffer %= scale
    return bytes(output)


def b32decode(s, casefold=False, map01=None):
    return _b32decode(s, _B32, casefold, map01)


def b32hexdecode(s, casefold=False):
    return _b32decode(s, _B32_HEX, casefold, None)


def b16encode(s):
    text = _hexlify(s)
    return bytes(byte - 32 if 97 <= byte <= 102 else byte for byte in text)


def b16decode(s, casefold=False):
    data = _as_bytes(s)
    if not casefold and any(97 <= byte <= 102 for byte in data):
        raise _Error("non-base16 digit found")
    return _unhexlify(data)


def encodebytes(s):
    result = b""
    for i in range(0, len(s), 57):
        result += b64encode(s[i:i + 57]) + b"\n"
    return result


def decodebytes(s):
    if not isinstance(s, bytes):
        raise TypeError("decodebytes expects bytes")
    return b64decode(s)


def encode(input, output):
    while True:
        data = input.read(57)
        if not data:
            return
        while len(data) < 57:
            more = input.read(57 - len(data))
            if not more:
                break
            data += more
        output.write(b64encode(data) + b"\n")


def decode(input, output):
    for line in input:
        output.write(b64decode(line))


_A85 = bytes(range(33, 118))
_B85 = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-;<=>?@^_\x60{|}~"


def _base85encode(data, alphabet, pad, foldzeros=False, foldspaces=False):
    if not isinstance(data, bytes):
        raise TypeError("expected bytes")
    output = []
    for start in range(0, len(data), 4):
        chunk = data[start:start + 4]
        width = len(chunk)
        number = 0
        for byte in chunk + bytes(4 - width):
            number = (number << 8) | byte
        if (width == 4 or pad) and foldzeros and number == 0:
            output.append(122)
        elif (width == 4 or pad) and foldspaces and number == 0x20202020:
            output.append(121)
        else:
            digits = [0] * 5
            for index in range(4, -1, -1):
                number, digit = divmod(number, 85)
                digits[index] = alphabet[digit]
            output.extend(digits if pad else digits[:width + 1])
    return bytes(output)


def _base85decode_group(group, alphabet):
    number = 0
    for code in group:
        if code not in alphabet:
            raise ValueError("invalid base85 digit")
        digit = 0
        while alphabet[digit] != code:
            digit += 1
        number = number * 85 + digit
    if number > 0xffffffff:
        raise ValueError("base85 overflow")
    return bytes((number >> shift) & 255 for shift in (24, 16, 8, 0))


def a85encode(b, *, foldspaces=False, wrapcol=0, pad=False, adobe=False):
    result = _base85encode(b, _A85, pad, True, foldspaces)
    if adobe:
        result = b"<~" + result
        if wrapcol:
            wrapcol = max(2, wrapcol)
    if wrapcol:
        lines = [result[index:index + wrapcol] for index in range(0, len(result), wrapcol)]
        if adobe:
            if not lines or len(lines[-1]) + 2 > wrapcol:
                lines.append(b"")
            lines[-1] += b"~>"
        output = b""
        for index, line in enumerate(lines):
            if index:
                output += b"\n"
            output += line
        return output
    return result + (b"~>" if adobe else b"")


def a85decode(b, *, foldspaces=False, adobe=False, ignorechars=b" \t\n\r\v"):
    data = _as_bytes(b)
    if adobe:
        if data[-2:] != b"~>":
            raise ValueError("Ascii85 encoded byte sequences must end with b'~>'")
        data = data[:-2]
        if data[:2] == b"<~":
            data = data[2:]
    output = b""
    group = []
    for byte in data:
        if byte in ignorechars:
            continue
        if byte == 122 or byte == 121 and foldspaces:
            if group:
                raise ValueError("shorthand inside an Ascii85 group")
            output += b"\x00\x00\x00\x00" if byte == 122 else b"    "
        elif 33 <= byte <= 117:
            group.append(byte)
            if len(group) == 5:
                output += _base85decode_group(group, _A85)
                group = []
        else:
            raise ValueError("invalid Ascii85 character")
    if group:
        width = len(group)
        output += _base85decode_group(group + [117] * (5 - width), _A85)[:width - 1]
    return output


def b85encode(b, pad=False):
    return _base85encode(b, _B85, pad)


def b85decode(b):
    data = _as_bytes(b)
    output = b""
    for index in range(0, len(data), 5):
        group = list(data[index:index + 5])
        width = len(group)
        output += _base85decode_group(group + [126] * (5 - width), _B85)[:width - 1]
    return output
