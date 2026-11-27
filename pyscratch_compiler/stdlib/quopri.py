from binascii import hexlify as _hexlify, unhexlify as _unhexlify, Error as _Error


def _line_tokens(line, quotetabs, header):
    tokens = []
    for index, value in enumerate(line):
        end = index + 1 == len(line)
        if value == 32 and header and not quotetabs and not end:
            token = b"_"
        elif value in (9, 32) and not (quotetabs or end):
            token = bytes([value])
        elif value in (9, 32) or value == 61 or value < 32 or value > 126 or (header and value == 95) or (value == 46 and len(line) == 1):
            token = b"=" + bytes(byte - 32 if 97 <= byte <= 102 else byte for byte in _hexlify(bytes([value])))
        else:
            token = bytes([value])
        tokens.append(token)
    return tokens


def encodestring(s, quotetabs=False, header=False):
    if not isinstance(s, bytes):
        raise TypeError("expected bytes")
    first_break = -1
    for i, value in enumerate(s):
        if value == 10:
            first_break = i
            break
    ending = b"\r\n" if first_break > 0 and s[first_break - 1] == 13 else b"\n"
    lines = s.split(b"\n")
    pieces = []
    for index, line in enumerate(lines):
        terminated = index < len(lines) - 1
        if terminated and line and line[-1] == 13:
            line = line[:-1]
        tokens = _line_tokens(line, quotetabs, header)
        size = 0
        for j, token in enumerate(tokens):
            limit = 76 if j == len(tokens) - 1 else 75
            if size + len(token) > limit:
                pieces.append(b"=" + ending)
                size = 0
            pieces.append(token)
            size += len(token)
        if terminated:
            pieces.append(ending)
    result = b""
    for piece in pieces:
        result += piece
    return result


def decodestring(s, header=False):
    if isinstance(s, str):
        s = s.encode("ascii")
    if not isinstance(s, bytes):
        raise TypeError("expected bytes or an ASCII string")
    out = []
    position = 0
    while position < len(s):
        value = s[position]
        position += 1
        if value == 95 and header:
            out.append(32)
        elif value != 61:
            out.append(value)
        elif position == len(s):
            break
        elif s[position] == 10:
            position += 1
        elif s[position:position + 2] == b"\r\n":
            position += 2
        elif s[position] == 61:
            out.append(61)
            position += 1
        elif position + 1 < len(s):
            try:
                out.append(_unhexlify(s[position:position + 2])[0])
                position += 2
            except _Error:
                out.append(61)
        else:
            out.append(61)
    return bytes(out)


def encode(input, output, quotetabs, header=False):
    output.write(encodestring(input.read(), quotetabs, header))


def decode(input, output, header=False):
    output.write(decodestring(input.read(), header))
