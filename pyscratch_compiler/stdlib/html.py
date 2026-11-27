_C1 = {128: 8364, 130: 8218, 131: 402, 132: 8222, 133: 8230, 134: 8224,
       135: 8225, 136: 710, 137: 8240, 138: 352, 139: 8249, 140: 338,
       142: 381, 145: 8216, 146: 8217, 147: 8220, 148: 8221, 149: 8226,
       150: 8211, 151: 8212, 152: 732, 153: 8482, 154: 353, 155: 8250,
       156: 339, 158: 382, 159: 376}
_NAME_CHARS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def escape(s, quote=True):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if quote:
        s = s.replace('"', "&quot;").replace("'", "&#x27;")
    return s


def _numeric_point(point):
    if point == 0 or point > 0x10ffff or 0xd800 <= point <= 0xdfff:
        return "�"
    if 128 <= point <= 159:
        return chr(_C1.get(point, point))
    if point == 13:
        return "\r"
    if (point < 32 and point not in (9, 10, 12)) or point == 127 or 0xfdd0 <= point <= 0xfdef or point % 65536 >= 65534:
        return ""
    return chr(point)


def _reference(text, start):
    length = len(text)
    position = start
    if position < length and text[position] == "#":
        position += 1
        base = 10
        digits = "0123456789"
        if position < length and text[position] in "xX":
            position += 1
            base = 16
            digits += "ABCDEFabcdef"
        first = position
        while position < length and text[position] in digits:
            position += 1
        if position == first:
            return None, start
        point = int(text[first:position], base)
        if position < length and text[position] == ";":
            position += 1
        return _numeric_point(point), position
    while position < length and position - start < 32 and text[position] in _NAME_CHARS:
        position += 1
    if position < length and text[position] == ";":
        position += 1
    while position > start:
        value = _entity(text[start:position])
        if value is not None:
            return value, position
        position -= 1
    return None, start


def unescape(s):
    result = []
    position = 0
    while position < len(s):
        marker = s.find("&", position)
        if marker < 0:
            result.append(s[position:])
            break
        result.append(s[position:marker])
        value, position = _reference(s, marker + 1)
        result.append("&" if value is None else value)
    return "".join(result)
