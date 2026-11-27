_HEX_DIGITS = "0123456789abcdef"
_ASCII_SPACE = " \t\n\r\v\f"


def _ascii_lower(text):
    result = ""
    for char in text:
        code = ord(char)
        result += chr(code + 32) if 65 <= code <= 90 else char
    return result


def _codec(encoding, errors):
    if not isinstance(encoding, str) or not isinstance(errors, str):
        raise TypeError("encoding and errors must be strings")
    name = _ascii_lower(encoding.replace("_", "-"))
    if name in ("utf-8", "utf8", "u8", "utf", "utf8-sig", "utf-8-sig"):
        return "utf-8-sig" if name.endswith("-sig") else "utf-8"
    if name in ("latin-1", "latin1", "iso-8859-1", "iso8859-1", "latin", "l1"):
        return "latin-1"
    if name in ("ascii", "us-ascii", "646"):
        return "ascii"
    if name in ("utf-16", "utf16", "utf-16-le", "utf-16-be", "utf16-le", "utf16-be"):
        if name.endswith("-le"):
            return "utf-16-le"
        if name.endswith("-be"):
            return "utf-16-be"
        return "utf-16"
    raise LookupError("unknown encoding: " + encoding)


def _encode_text(text, /, encoding="utf-8", errors="strict"):
    name = _codec(encoding, errors)
    if name == "utf-8" or name == "utf-8-sig":
        result = [239, 187, 191] if name == "utf-8-sig" else []
        for char in text:
            cp = ord(char)
            if 0xd800 <= cp <= 0xdfff:
                if errors != "surrogatepass":
                    if errors == "ignore":
                        continue
                    if errors == "replace":
                        cp = 63
                    else:
                        raise UnicodeEncodeError("surrogates not allowed in UTF-8")
            if cp < 128:
                result.append(cp)
            elif cp < 2048:
                result.extend((192 + cp // 64, 128 + cp % 64))
            elif cp < 65536:
                result.extend((224 + cp // 4096, 128 + (cp // 64) % 64, 128 + cp % 64))
            else:
                result.extend((240 + cp // 262144, 128 + (cp // 4096) % 64, 128 + (cp // 64) % 64, 128 + cp % 64))
        return bytes(result)
    if name == "ascii" or name == "latin-1":
        maximum = 127 if name == "ascii" else 255
        result = []
        for char in text:
            code = ord(char)
            if code > maximum:
                if errors == "ignore":
                    continue
                if errors == "replace":
                    code = 63
                else:
                    raise UnicodeEncodeError("character cannot be encoded with " + name)
            result.append(code)
        return bytes(result)
    little = name != "utf-16-be"
    result = [255, 254] if name == "utf-16" else []
    for char in text:
        cp = ord(char)
        if 0xd800 <= cp <= 0xdfff and errors != "surrogatepass":
            if errors == "ignore":
                continue
            if errors == "replace":
                cp = 63
            else:
                raise UnicodeEncodeError("surrogates not allowed in UTF-16")
        if cp >= 65536:
            rest = cp - 65536
            _append_utf16_word(result, 0xd800 + rest // 1024, little)
            cp = 0xdc00 + rest % 1024
        _append_utf16_word(result, cp, little)
    return bytes(result)


def _append_utf16_word(result, word, little):
    pair = (word % 256, word // 256)
    result.extend(pair if little else (pair[1], pair[0]))


def _bytes_text_ctor(source, encoding, errors="strict"):
    if not isinstance(source, str):
        raise TypeError("encoding requires a string argument")
    return _encode_text(source, encoding, errors)


def _decode_error(errors, message):
    if errors == "ignore":
        return ""
    if errors == "replace":
        return "�"
    raise UnicodeDecodeError(message)


def _decode_bytes(data, /, encoding="utf-8", errors="strict"):
    name = _codec(encoding, errors)
    if name in ("utf-8", "utf-8-sig"):
        start = 3 if name == "utf-8-sig" and data[:3] == b"\xef\xbb\xbf" else 0
        return _decode_utf8(data, start, errors)
    if name == "ascii" or name == "latin-1":
        text = []
        for value in data:
            if name == "ascii" and value > 127:
                text.append(_decode_error(errors, "byte outside ASCII"))
            else:
                text.append(chr(value))
        return "".join(text)
    start = 0
    little = name != "utf-16-be"
    if name == "utf-16":
        if data[:2] == b"\xfe\xff":
            little, start = False, 2
        elif data[:2] == b"\xff\xfe":
            start = 2
    return _decode_utf16(data, start, little, errors)


def _decode_utf8(data, index, errors):
    text = []
    size = len(data)
    while index < size:
        lead = data[index]
        index += 1
        if lead < 128:
            text.append(chr(lead))
            continue
        if 194 <= lead <= 223:
            remaining, code = 1, lead - 192
        elif 224 <= lead <= 239:
            remaining, code = 2, lead - 224
        elif 240 <= lead <= 244:
            remaining, code = 3, lead - 240
        else:
            text.append(_decode_error(errors, "invalid UTF-8 start byte"))
            continue
        low, high = 128, 191
        if lead == 224:
            low = 160
        elif lead == 237 and errors != "surrogatepass":
            high = 159
        elif lead == 240:
            low = 144
        elif lead == 244:
            high = 143
        while remaining and index < size and low <= data[index] <= high:
            code = code * 64 + data[index] - 128
            index += 1
            remaining -= 1
            low, high = 128, 191
        text.append(chr(code) if not remaining else _decode_error(errors, "invalid UTF-8 continuation"))
    return "".join(text)


def _utf16_word(data, i, little):
    return data[i + 1] * 256 + data[i] if little else data[i] * 256 + data[i + 1]


def _decode_utf16(data, index, little, errors):
    text = []
    size = len(data)
    while index + 1 < size:
        word = _utf16_word(data, index, little)
        index += 2
        if 0xd800 <= word < 0xdc00 and index + 1 < size:
            trail = _utf16_word(data, index, little)
            if 0xdc00 <= trail <= 0xdfff:
                index += 2
                text.append(chr(65536 + (word - 0xd800) * 1024 + trail - 0xdc00))
                continue
        if 0xd800 <= word <= 0xdfff and errors != "surrogatepass":
            text.append(_decode_error(errors, "unpaired UTF-16 surrogate"))
        else:
            text.append(chr(word))
    if index != size:
        text.append(_decode_error(errors, "truncated UTF-16 code unit"))
    return "".join(text)


def _hex_pair(code):
    return _HEX_DIGITS[code // 16] + _HEX_DIGITS[code % 16]


def _bytes_hex(value, /, sep=None, bytes_per_sep=1):
    if sep is not None:
        if isinstance(sep, bytes):
            sep = sep.decode("ascii")
        if not isinstance(sep, str) or len(sep) != 1 or ord(sep) > 127:
            raise ValueError("separator must be one ASCII character")
    pieces = []
    size = len(value)
    for index, byte in enumerate(value):
        if sep is not None and index and bytes_per_sep:
            distance = size - index if bytes_per_sep > 0 else index
            if distance % abs(bytes_per_sep) == 0:
                pieces.append(sep)
        pieces.append(_hex_pair(byte))
    return "".join(pieces)


def _hex_digit(char):
    if "0" <= char <= "9":
        return ord(char) - 48
    if "a" <= char <= "f":
        return ord(char) - 87
    if "A" <= char <= "F":
        return ord(char) - 55
    raise ValueError("expected a hexadecimal digit")


def _bytes_fromhex(text, /):
    if not isinstance(text, str):
        raise TypeError("fromhex requires a string")
    index, size = 0, len(text)
    result = []
    while index < size:
        if text[index] in _ASCII_SPACE:
            index += 1
            continue
        if index + 1 >= size:
            raise ValueError("incomplete hexadecimal byte")
        result.append(_hex_digit(text[index]) * 16 + _hex_digit(text[index + 1]))
        index += 2
    return bytes(result)
