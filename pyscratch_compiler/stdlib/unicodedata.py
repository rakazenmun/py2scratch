unidata_version = _version()
_missing = object()


def category(chr, /):
    return _property(1, chr)


def combining(chr, /):
    return _property(2, chr)


def mirrored(chr, /):
    return _property(3, chr)


def bidirectional(chr, /):
    return _property(4, chr)


def east_asian_width(chr, /):
    return _property(5, chr)


def _number(field, char, default):
    result = _property(field, char)
    if result is None:
        if default is _missing:
            raise ValueError("character has no requested numeric value")
        return default
    return result


def decimal(chr, default=_missing, /):
    return _number(6, chr, default)


def digit(chr, default=_missing, /):
    return _number(7, chr, default)


def numeric(chr, default=_missing, /):
    return _number(8, chr, default)


def decomposition(chr, /):
    return _property(9, chr)


def _decompose(char, compatibility, output):
    point = ord(char)
    if 0xac00 <= point <= 0xd7a3:
        syllable = point - 0xac00
        output.append(chr(0x1100 + syllable // 588))
        output.append(chr(0x1161 + (syllable % 588) // 28))
        if syllable % 28:
            output.append(chr(0x11a7 + syllable % 28))
        return
    parts = decomposition(char).split()
    if parts and parts[0].startswith("<"):
        parts = parts[1:] if compatibility else []
    if parts:
        for code in parts:
            _decompose(chr(int(code, 16)), compatibility, output)
    else:
        output.append(char)


def _compose_pair(left, right):
    a, b = ord(left), ord(right)
    if 0x1100 <= a <= 0x1112 and 0x1161 <= b <= 0x1175:
        return chr(0xac00 + (a - 0x1100) * 588 + (b - 0x1161) * 28)
    if 0xac00 <= a <= 0xd7a3 and (a - 0xac00) % 28 == 0 and 0x11a8 <= b <= 0x11c2:
        return chr(a + b - 0x11a7)
    result = _compose(a, b)
    return None if result is None else chr(result)


def normalize(form, unistr, /):
    if form not in ("NFC", "NFD", "NFKC", "NFKD"):
        raise ValueError("invalid normalization form")
    if not isinstance(unistr, str):
        raise TypeError("normalize requires a string")
    decomposed = []
    for char in unistr:
        _decompose(char, form.startswith("NFK"), decomposed)
    ordered, classes = [], []
    for char in decomposed:
        cls = combining(char)
        position = len(ordered)
        while cls and position and classes[position - 1] > cls:
            position -= 1
        ordered.insert(position, char)
        classes.insert(position, cls)
    if form.endswith("D"):
        return "".join(ordered)
    result = []
    starter = -1
    previous_class = 0
    for char, cls in zip(ordered, classes):
        combined = None
        if starter >= 0 and (previous_class == 0 or previous_class < cls):
            combined = _compose_pair(result[starter], char)
        if combined is not None:
            result[starter] = combined
        else:
            if cls == 0:
                starter = len(result)
            result.append(char)
            previous_class = cls
    return "".join(result)


def is_normalized(form, unistr, /):
    return normalize(form, unistr) == unistr
