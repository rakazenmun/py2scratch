class Error(ValueError):
    pass


class Incomplete(Exception):
    pass


def hexlify(data, sep=None, bytes_per_sep=1):
    return data.hex(sep, bytes_per_sep).encode("ascii")


def unhexlify(hexstr, /):
    if isinstance(hexstr, bytes):
        try:
            hexstr = hexstr.decode("ascii")
        except UnicodeDecodeError:
            raise Error("non-hexadecimal digit found")
    if len(hexstr) % 2:
        raise Error("odd-length string")
    if not all(char in "0123456789abcdefABCDEF" for char in hexstr):
        raise Error("non-hexadecimal digit found")
    return bytes.fromhex(hexstr)


b2a_hex = hexlify
a2b_hex = unhexlify


def crc32(data, value=0, /):
    crc = (value & 0xffffffff) ^ 0xffffffff
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0xedb88320 if crc & 1 else 0)
    return crc ^ 0xffffffff


def crc_hqx(data, value, /):
    crc = value & 65535
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ (4129 if crc & 32768 else 0)) & 65535
    return crc


def b2a_base64(data, /, *, newline=True):
    import base64 as _base64
    return _base64.b64encode(data) + (b"\n" if newline else b"")


def a2b_base64(data, /, *, strict_mode=False):
    import base64 as _base64
    return _base64.b64decode(data, validate=strict_mode)


def b2a_uu(data, /, *, backtick=False):
    if not isinstance(data, bytes):
        raise TypeError("expected bytes")
    if len(data) > 45:
        raise Error("at most 45 bytes per line")

    def character(value):
        return 96 if value == 0 and backtick else value + 32

    output = [character(len(data))]
    for index in range(0, len(data), 3):
        group = list(data[index:index + 3])
        group.extend([0] * (3 - len(group)))
        number = (group[0] << 16) | (group[1] << 8) | group[2]
        output.extend(character((number >> shift) & 63) for shift in (18, 12, 6, 0))
    return bytes(output + [10])


def a2b_uu(string, /):
    if isinstance(string, str):
        string = string.encode("ascii")
    if not isinstance(string, bytes):
        raise TypeError("expected bytes or ASCII text")
    if not string:
        return b""
    length = (string[0] - 32) & 63
    width = ((length + 2) // 3) * 4
    encoded = list(string[1:1 + width])
    output = []
    buffer, bits = 0, 0
    for byte in encoded:
        if byte in (10, 13):
            byte = 32
        if not 32 <= byte <= 96:
            raise Error("illegal character")
        buffer = buffer * 64 + ((byte - 32) & 63)
        bits += 6
        if bits >= 8:
            bits -= 8
            output.append(buffer >> bits)
            buffer &= (1 << bits) - 1
    if any(byte not in (32, 96, 10, 13) for byte in string[1 + width:]):
        raise Error("trailing garbage")
    output.extend([0] * max(0, length - len(output)))
    return bytes(output[:length])


def a2b_qp(data, header=False):
    if isinstance(data, str):
        data = data.encode("ascii")
    from quopri import decodestring
    return decodestring(data, header)


def b2a_qp(data, quotetabs=False, istext=True, header=False):
    from quopri import encodestring
    if not istext:
        # Binary quoted-printable encodes line endings as ordinary bytes.
        encoded = []
        alphabet = b"0123456789ABCDEF"
        for byte in data:
            if byte in (10, 13) or byte == 61 or byte < 32 and byte != 9 or byte > 126 or quotetabs and byte in (9, 32):
                encoded.append(bytes([61, alphabet[byte >> 4], alphabet[byte & 15]]))
            elif header and byte == 32:
                encoded.append(b"_")
            elif header and byte == 95:
                encoded.append(b"=5F")
            else:
                encoded.append(bytes([byte]))
        result = b""
        size = 0
        for token in encoded:
            if size + len(token) > 75:
                result += b"=\n"
                size = 0
            result += token
            size += len(token)
        return result
    return encodestring(data, quotetabs, header)
