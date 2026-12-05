_MISSING = object()
_SPACE_CHARS = "\t\n\v\f\r\x1c\x1d\x1e\x1f \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"
_bytes_type = bytes


def _index_as_integer(value):
    if not isinstance(value, int):
        method = getattr(value, "__index__", None)
        if method is None:
            raise TypeError("expected an integer")
        value = method()
        if not isinstance(value, int):
            raise TypeError("__index__ must return an integer")
    return int(value)


def _int_conjugate(value, /):
    if not isinstance(value, int):
        raise TypeError("conjugate requires an integer")
    return int(value)


def _check_byteorder(byteorder):
    if not isinstance(byteorder, str):
        raise TypeError("byteorder must be a string")
    if byteorder not in ("big", "little"):
        raise ValueError("byteorder must be either 'little' or 'big'")


def _int_to_bytes(value, /, length=1, byteorder="big", *, signed=False):
    value = _int_conjugate(value)
    length = _index_as_integer(length)
    _check_byteorder(byteorder)
    if not -(1 << 63) <= length < 1 << 63:
        raise OverflowError("length does not fit in an index-sized integer")
    if length < 0:
        raise ValueError("length argument must be non-negative")
    if value < 0 and not signed:
        raise OverflowError("can't convert negative int to unsigned")
    bits = (~value if value < 0 else value).bit_length()
    if length == 0 and value in (0, -1):
        return b""
    if bits + (1 if signed else 0) > length * 8:
        raise OverflowError("int too big to convert")
    data = []
    for _ in range(length):
        data.append(value & 255)
        value >>= 8
    if byteorder == "big":
        data.reverse()
    return bytes(data)


def _int_from_bytes(bytes, byteorder="big", *, signed=False):
    _check_byteorder(byteorder)
    data = bytes
    make_bytes = getattr(data, "__bytes__", None)
    if make_bytes is not None:
        data = make_bytes()
        if not isinstance(data, _bytes_type):
            raise TypeError("__bytes__ must return bytes")
    elif not isinstance(data, _bytes_type):
        data = _bytes_type([_index_as_integer(item) for item in data])
    if byteorder == "little":
        data = data[::-1]
    result = 0
    for item in data:
        result = (result << 8) | item
    if signed and data and data[0] >= 128:
        result -= 1 << (8 * len(data))
    return result


def _bool_from_bytes(bytes, byteorder="big", *, signed=False):
    return bool(_int_from_bytes(bytes, byteorder, signed=signed))


def _merge_sorted_runs(left, right, reverse):
    output = []
    left_items, right_items = iter(left), iter(right)
    a, b = next(left_items, None), next(right_items, None)
    while a is not None and b is not None:
        if (a[0] < b[0]) if reverse else (b[0] < a[0]):
            output.append(b)
            b = next(right_items, None)
        else:
            output.append(a)
            a = next(left_items, None)
    if a is not None:
        output.append(a)
        output.extend(left_items)
    if b is not None:
        output.append(b)
        output.extend(right_items)
    return output


def sorted(iterable, /, *, key=None, reverse=False):
    runs = [[(value if key is None else key(value), value)] for value in iterable]
    while len(runs) > 1:
        merged = []
        iterator = iter(runs)
        for left in iterator:
            right = next(iterator, None)
            merged.append(left if right is None else _merge_sorted_runs(left, right, reverse))
        runs = merged
    return [row[1] for row in runs[0]] if runs else []


def _list_sort(values, /, *, key=None, reverse=False):
    output = sorted(values, key=key, reverse=reverse)
    values.clear()
    values.extend(output)


def _list_copy(values, /):
    return list(values)


def _list_reverse(values, /):
    for left in range(len(values) // 2):
        right = len(values) - 1 - left
        values[left], values[right] = values[right], values[left]


def _list_count(values, item, /):
    return sum(value == item for value in values)


def _list_index(values, item, start=0, stop=None, /):
    start, stop = _search_bounds(len(values), start, stop)
    for index in range(start, stop):
        if values[index] == item:
            return index
    raise ValueError("value is not in list")


def _sequence_reverse(sequence):
    for index in range(len(sequence) - 1, -1, -1):
        yield sequence[index]


def reversed(sequence, /):
    method = getattr(sequence, "__reversed__", None)
    return method() if method is not None else _sequence_reverse(sequence)


def _extremum(args, key, default, greatest):
    if not args:
        raise TypeError("min/max requires at least one argument")
    if len(args) == 1:
        values = iter(args[0])
    else:
        if default is not _MISSING:
            raise TypeError("default requires an iterable argument")
        values = iter(args)
    best = next(values, _MISSING)
    if best is _MISSING:
        if default is _MISSING:
            raise ValueError("min/max received an empty sequence")
        return default
    best_key = best if key is None else key(best)
    for item in values:
        item_key = item if key is None else key(item)
        if (best_key < item_key) if greatest else (item_key < best_key):
            best, best_key = item, item_key
    return best


def min(*args, key=None, default=_MISSING):
    return _extremum(args, key, default, False)


def max(*args, key=None, default=_MISSING):
    return _extremum(args, key, default, True)


def divmod(a, b, /):
    return a // b, a % b


def pow(base, exp, mod=None):
    if mod is None:
        return base ** exp
    if not isinstance(base, int) or not isinstance(exp, int) or not isinstance(mod, int):
        method = getattr(base, "__pow__", None)
        if method is not None:
            result = method(exp, mod)
            if result is not NotImplemented:
                return result
        raise TypeError("modular pow requires integers")
    if mod == 0:
        raise ValueError("pow modulus cannot be zero")
    if exp < 0:
        modulus = abs(mod)
        a, b = base % modulus, modulus
        previous, current = 1, 0
        while b:
            quotient, remainder = divmod(a, b)
            a, b = b, remainder
            previous, current = current, previous - quotient * current
        if a != 1:
            raise ValueError("base is not invertible for the modulus")
        base, exp = previous, -exp
    answer = 1 % mod
    base %= mod
    while exp:
        if exp % 2:
            answer = answer * base % mod
        exp //= 2
        if exp:
            base = base * base % mod
    return answer


def _search_bounds(size, start, end):
    if not isinstance(start, int) or (end is not None and not isinstance(end, int)):
        raise TypeError("start and end must be integers")
    if start < 0:
        start = start + size if start >= -size else 0
    if end is None or end > size:
        end = size
    elif end < 0:
        end = end + size if end >= -size else 0
    return start, end


def _str_split(value, /, sep=None, maxsplit=-1):
    return _split(value, sep, maxsplit)


def _bytes_split(value, /, sep=None, maxsplit=-1):
    return _split(value, sep, maxsplit)


def _split(value, sep, maxsplit):
    if not isinstance(maxsplit, int):
        raise TypeError("maxsplit must be an integer")
    if sep is None:
        return _split_whitespace(value, maxsplit)
    if type(sep) is not type(value):
        raise TypeError("separator must match the input type")
    width = len(sep)
    if not width:
        raise ValueError("empty separator")
    result = []
    end = len(value)
    start = 0
    position = 0
    while position + width <= end and len(result) != maxsplit:
        if value[position:position + width] == sep:
            result.append(value[start:position])
            position += width
            start = position
        else:
            position += 1
    result.append(value[start:])
    return result


def _str_trim(value, chars, left, right):
    if chars is None:
        chars = _SPACE_CHARS
    if not isinstance(chars, str):
        raise TypeError("strip characters must be a string")
    start, stop = 0, len(value)
    if left:
        while start < stop and value[start] in chars:
            start += 1
    if right:
        while stop > start and value[stop - 1] in chars:
            stop -= 1
    return value[start:stop]


def _str_strip(value, chars=None, /):
    return _str_trim(value, chars, True, True)


def _str_lstrip(value, chars=None, /):
    return _str_trim(value, chars, True, False)


def _str_rstrip(value, chars=None, /):
    return _str_trim(value, chars, False, True)


def _str_join(separator, items, /):
    result = ""
    first = True
    for item in items:
        if not isinstance(item, str):
            raise TypeError("join expects strings")
        if not first:
            result += separator
        result += item
        first = False
    return result


def _str_find(value, needle, start=0, end=None, /):
    start, end = _search_bounds(len(value), start, end)
    width = len(needle)
    for position in range(start, end - width + 1):
        if value[position:position + width] == needle:
            return position
    return -1


def _str_index(value, needle, start=0, end=None, /):
    position = _str_find(value, needle, start, end)
    if position < 0:
        raise ValueError("substring not found")
    return position


def _str_startswith(value, prefix, start=0, end=None, /):
    if isinstance(prefix, tuple):
        return any(_str_startswith(value, item, start, end) for item in prefix)
    start, end = _search_bounds(len(value), start, end)
    width = len(prefix)
    return start + width <= end and value[start:start + width] == prefix


def _str_endswith(value, suffix, start=0, end=None, /):
    if isinstance(suffix, tuple):
        return any(_str_endswith(value, item, start, end) for item in suffix)
    start, end = _search_bounds(len(value), start, end)
    width = len(suffix)
    return start + width <= end and value[end - width:end] == suffix


def _dict_pop(mapping, key, default=_MISSING, /):
    if key in mapping:
        value = mapping[key]
        del mapping[key]
        return value
    if default is _MISSING:
        raise KeyError(key)
    return default


def _dict_setdefault(mapping, key, default=None, /):
    if key not in mapping:
        mapping[key] = default
    return mapping[key]


def _dict_update(mapping, other=(), /, **values):
    keys = getattr(other, "keys", None)
    if keys is None:
        for key, value in other:
            mapping[key] = value
    else:
        for key in keys():
            mapping[key] = other[key]
    for key in values:
        mapping[key] = values[key]


def _dict_copy(mapping, /):
    return {key: value for key, value in mapping.items()}


def _dict_from_iterable(source):
    result = {}
    _dict_update(result, source)
    return result


def _set_update(values, /, *iterables):
    for iterable in iterables:
        for value in iterable:
            values.add(value)


def _set_discard(values, value, /):
    if value in values:
        values.remove(value)


def _dict_init(source=(), /, **kwargs):
    result = {}
    _dict_update(result, source, **kwargs)
    return result


def _str_splitlines(value, /, keepends=False):
    result = []
    start = 0
    index = 0
    size = len(value)
    while index < size:
        character = value[index]
        if character in "\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029":
            stop = index + 1
            if character == "\r" and stop < size and value[stop] == "\n":
                stop += 1
            result.append(value[start:stop if keepends else index])
            start = stop
            index = stop
        else:
            index += 1
    if start < size:
        result.append(value[start:])
    return result


def _collect_bytes(source):
    return _pack_bytes(list(source))


def _set_copy(values, /):
    return set(values)


def _set_union(values, /, *iterables):
    result = values.copy()
    _set_update(result, *iterables)
    return result


def _set_intersection(values, /, *iterables):
    result = values.copy()
    for iterable in iterables:
        result = result & set(iterable)
    return result


def _set_difference(values, /, *iterables):
    result = values.copy()
    for iterable in iterables:
        result = result - set(iterable)
    return result


def _set_symmetric_difference(values, other, /):
    return values ^ set(other)


def _set_issubset(values, other, /):
    right = other if isinstance(other, set) else set(other)
    return all(value in right for value in values)


def _set_issuperset(values, other, /):
    return all(value in values for value in other)


def _set_isdisjoint(values, other, /):
    return all(value not in values for value in other)


def _str_replace(value, old, new, count=-1, /):
    if not isinstance(old, str) or not isinstance(new, str) or not isinstance(count, int):
        raise TypeError("replace expects two strings and an integer count")
    if not old:
        result = []
        for char in value:
            if count:
                result.append(new)
                count -= 1
            result.append(char)
        if count:
            result.append(new)
        return "".join(result)
    return new.join(value.split(old, count))


def _str_partition(value, sep, /):
    if not isinstance(sep, str):
        raise TypeError("separator must be a string")
    if not sep:
        raise ValueError("empty separator")
    pos = value.find(sep)
    if pos < 0:
        return value, "", ""
    return value[:pos], sep, value[pos + len(sep):]


def _str_rpartition(value, sep, /):
    if not isinstance(sep, str):
        raise TypeError("separator must be a string")
    if not sep:
        raise ValueError("empty separator")
    pos = value.rfind(sep)
    if pos < 0:
        return "", "", value
    return value[:pos], sep, value[pos + len(sep):]


def _str_rfind(value, needle, start=0, end=None, /):
    if not isinstance(needle, str):
        raise TypeError("substring must be a string")
    start, end = _search_bounds(len(value), start, end)
    size = len(needle)
    for index in range(end - size, start - 1, -1):
        if value[index:index + size] == needle:
            return index
    return -1


def _str_rindex(value, needle, start=0, end=None, /):
    found = value.rfind(needle, start, end)
    if found < 0:
        raise ValueError("substring not found")
    return found


def _str_count(value, needle, start=0, end=None, /):
    if not isinstance(needle, str):
        raise TypeError("substring must be a string")
    start, end = _search_bounds(len(value), start, end)
    size = len(needle)
    if not size:
        return max(end - start + 1, 0)
    count = 0
    while start + size <= end:
        found = value.find(needle, start, end)
        if found < 0:
            break
        count += 1
        start = found + size
    return count


def _str_removeprefix(value, prefix, /):
    if not isinstance(prefix, str):
        raise TypeError("prefix must be a string")
    return value[len(prefix):] if value.startswith(prefix) else value


def _str_removesuffix(value, suffix, /):
    if not isinstance(suffix, str):
        raise TypeError("suffix must be a string")
    return value[:len(value) - len(suffix)] if suffix and value.endswith(suffix) else value


def _repr_value(value, path):
    if value is NotImplemented:
        return "NotImplemented"
    if not isinstance(value, (list, tuple, dict, set)):
        return _render_scalar(value)
    if isinstance(value, tuple) and type(value) is not tuple:
        return _render_scalar(value)
    if isinstance(value, list):
        start, stop = "[", "]"
    elif isinstance(value, tuple):
        start, stop = "(", ")"
    else:
        start, stop = "{", "}"
    if any(value is previous for previous in path):
        return start + "..." + stop
    if isinstance(value, set) and not value:
        return "set()"
    path.append(value)
    try:
        if isinstance(value, dict):
            elements = [_repr_value(key, path) + ": " + _repr_value(item, path) for key, item in value.items()]
        else:
            elements = [_repr_value(item, path) for item in value]
        comma = "," if isinstance(value, tuple) and len(value) == 1 else ""
        return start + ", ".join(elements) + comma + stop
    finally:
        path.pop()


def repr(value, /):
    return _repr_value(value, [])


def _print_advanced(*values, sep=None, end=None, file=None, flush=False):
    sep = " " if sep is None else sep
    end = "\n" if end is None else end
    if not isinstance(sep, str) or not isinstance(end, str):
        raise TypeError("print separator and terminator must be strings or None")
    output = sep.join(repr(value) if isinstance(value, (dict, tuple, list, set)) else str(value) for value in values) + end
    if file is None:
        file = _native_stdout()
    if file is None:
        _raw_print(output, end="")
    else:
        file.write(output)
        if flush:
            file.flush()


def _round_ratio(numerator, denominator):
    integer, remainder = divmod(numerator, denominator)
    if remainder * 2 > denominator or (remainder * 2 == denominator and integer % 2):
        integer += 1
    return integer


def round(number, ndigits=None):
    if not isinstance(number, (int, float)):
        method = getattr(number, "__round__")
        return method() if ndigits is None else method(ndigits)
    if ndigits is not None and not isinstance(ndigits, int):
        raise TypeError("ndigits must be an integer")
    if isinstance(number, int):
        if ndigits is None or ndigits >= 0:
            return int(number)
        if -ndigits > number.bit_length():
            return 0
        scale = 10 ** (-ndigits)
        return _round_ratio(number, scale) * scale
    if ndigits is not None:
        if number != number or number == float("inf") or number == -float("inf") or ndigits > 323:
            return number
        if ndigits < -308:
            return -0.0 if number < 0 else 0.0
    numerator, denominator = number.as_integer_ratio()
    if ndigits is None:
        return _round_ratio(numerator, denominator)
    if ndigits >= 0:
        scale = 10 ** ndigits
        result = _round_ratio(numerator * scale, denominator) / scale
    else:
        scale = 10 ** (-ndigits)
        result = float(_round_ratio(numerator, denominator * scale) * scale)
    return -0.0 if result == 0 and number < 0 else result


def _str_expandtabs(value, /, tabsize=8):
    if not isinstance(tabsize, int):
        raise TypeError("tab size must be an integer")
    parts = []
    column = 0
    for character in value:
        if character == "\t":
            if tabsize > 0:
                width = tabsize - column % tabsize
                parts.append(" " * width)
                column += width
        else:
            parts.append(character)
            column = 0 if character in "\r\n" else column + 1
    return "".join(parts)


def _padding_needed(value, width, fill):
    if not isinstance(width, int) or not isinstance(fill, str) or len(fill) != 1:
        raise TypeError("padding requires an integer width and one fill character")
    return max(width - len(value), 0)


def _str_ljust(value, width, fillchar=" ", /):
    return value + fillchar * _padding_needed(value, width, fillchar)


def _str_rjust(value, width, fillchar=" ", /):
    return fillchar * _padding_needed(value, width, fillchar) + value


def _str_center(value, width, fillchar=" ", /):
    total = _padding_needed(value, width, fillchar)
    left = total // 2 + (total % 2 and width % 2)
    return fillchar * left + value + fillchar * (total - left)


def _str_zfill(value, width, /):
    pad = "0" * _padding_needed(value, width, "0")
    if value.startswith(("+", "-")):
        return value[0] + pad + value[1:]
    return pad + value


def _str_rsplit(value, /, sep=None, maxsplit=-1):
    if sep is None:
        return [part[::-1] for part in value[::-1].split(None, maxsplit)[::-1]]
    if not isinstance(sep, str):
        raise TypeError("separator must be a string")
    return [part[::-1] for part in value[::-1].split(sep[::-1], maxsplit)[::-1]]


def _str_translate(value, table, /):
    result = []
    for character in value:
        try:
            replacement = table[ord(character)]
        except LookupError:
            replacement = character
        if replacement is None:
            continue
        if isinstance(replacement, int):
            replacement = chr(replacement)
        if not isinstance(replacement, str):
            raise TypeError("translation entries must be integers, strings, or None")
        result.append(replacement)
    return "".join(result)


def _base_digits(number, base, uppercase=False):
    alphabet = "0123456789ABCDEF" if uppercase else "0123456789abcdef"
    number = abs(number)
    if not number:
        return "0"
    digits = []
    while number:
        number, remainder = divmod(number, base)
        digits.append(alphabet[remainder])
    return "".join(reversed(digits))


def _base_number(number, base, prefix, uppercase=False):
    if not isinstance(number, int):
        raise TypeError("integer argument required")
    return ("-" if number < 0 else "") + prefix + _base_digits(number, base, uppercase)


def hex(number, /):
    return _base_number(number, 16, "0x")


def oct(number, /):
    return _base_number(number, 8, "0o")


def bin(number, /):
    return _base_number(number, 2, "0b")


def _list_remove(values, item, /):
    values.pop(values.index(item))


def _slice_indices(value, length):
    if not isinstance(length, int):
        raise TypeError("slice length must be an integer")
    if length < 0:
        raise ValueError("length must be nonnegative")
    step = 1 if value.step is None else value.step
    if not isinstance(step, int):
        raise TypeError("slice step must be an integer")
    if step == 0:
        raise ValueError("slice step cannot be zero")

    def bound(part, default):
        if part is None:
            return default
        if not isinstance(part, int):
            raise TypeError("slice bound must be an integer")
        if part < 0:
            part += length
        if step > 0:
            return max(0, min(length, part))
        return max(-1, min(length - 1, part))

    return bound(value.start, 0 if step > 0 else length - 1), bound(value.stop, length if step > 0 else -1), step


def _list_slice_set(values, index, replacement):
    replacement = list(replacement)
    start, stop, step = index.indices(len(values))
    if step == 1:
        combined = values[:start] + replacement + values[max(start, stop):]
        values.clear()
        values.extend(combined)
    else:
        positions = range(start, stop, step)
        if len(positions) != len(replacement):
            raise ValueError("extended slice assignment size mismatch")
        for position, item in zip(positions, replacement):
            values[position] = item


def _list_slice_delete(values, index):
    positions = set(range(*index.indices(len(values))))
    remaining = [item for position, item in enumerate(values) if position not in positions]
    values.clear()
    values.extend(remaining)


def _dict_inplace_union(left, right):
    left.update(right)
    return left


def _assign_descriptor_names(cls):
    for name, value in _instance_fields(cls).items():
        hook = getattr(value, "__set_name__", None)
        if hook is not None:
            hook(cls, name)
    return cls


def _str_maketrans(x, y=None, z=None, /):
    if y is None:
        if not isinstance(x, dict) or z is not None:
            raise TypeError("single argument must be a dictionary")
        result = {}
        for key, value in x.items():
            if isinstance(key, str):
                if len(key) != 1:
                    raise ValueError("string keys must have length one")
                key = ord(key)
            if not isinstance(key, int):
                raise TypeError("keys must be integers or single characters")
            result[key] = value
        return result
    if not isinstance(x, str) or not isinstance(y, str) or z is not None and not isinstance(z, str):
        raise TypeError("translation arguments must be strings")
    if len(x) != len(y):
        raise ValueError("translation arguments must have the same length")
    result = {ord(a): ord(b) for a, b in zip(x, y)}
    if z is not None:
        for char in z:
            result[ord(char)] = None
    return result



def _resolve_getattr(getter, name, default, positional, existence):
    try:
        value = getter(name)
    except AttributeError:
        if existence:
            return False
        if positional == 3:
            return default
        raise
    return True if existence else value


class frozenset:
    def __init__(self, iterable=(), /):
        self._values = set(iterable)

    def __iter__(self):
        return iter(self._values)

    def __len__(self):
        return len(self._values)

    def __contains__(self, value):
        return value in self._values

    def __eq__(self, other):
        return isinstance(other, (set, frozenset)) and self._values == set(other)

    def __le__(self, other):
        return self._values <= set(other)

    def __lt__(self, other):
        return self._values < set(other)

    def __ge__(self, other):
        return self._values >= set(other)

    def __gt__(self, other):
        return self._values > set(other)

    def __repr__(self):
        return "frozenset(" + repr(self._values) + ")" if self._values else "frozenset()"

    def copy(self):
        return self

    def issubset(self, other, /):
        return self._values <= set(other)

    def issuperset(self, other, /):
        return self._values >= set(other)

    def isdisjoint(self, other, /):
        return self._values.isdisjoint(other)

    def union(self, *others):
        result = self._values.copy()
        for other in others:
            result.update(other)
        return frozenset(result)

    def intersection(self, *others):
        result = self._values.copy()
        for other in others:
            result = result & set(other)
        return frozenset(result)

    def difference(self, *others):
        result = self._values.copy()
        for other in others:
            result = result - set(other)
        return frozenset(result)

    def symmetric_difference(self, other, /):
        return frozenset(self._values ^ set(other))

    def __or__(self, other):
        return self.union(other)

    def __and__(self, other):
        return self.intersection(other)

    def __sub__(self, other):
        return self.difference(other)

    def __xor__(self, other):
        return self.symmetric_difference(other)

    def __hash__(self):
        return hash(tuple(sorted(hash(value) for value in self)))



class _EllipsisType:
    def __repr__(self):
        return "Ellipsis"

    __str__ = __repr__


Ellipsis = _EllipsisType()


def _object_setattr(self, name, value):
    _default_setattr(self, name, value)


def _object_delattr(self, name):
    _default_delattr(self, name)


object.__setattr__ = _object_setattr
object.__delattr__ = _object_delattr


def _exception_str(value):
    args = value.args
    if not args:
        return ""
    if len(args) == 1:
        return repr(args[0]) if isinstance(value, KeyError) else str(args[0])
    return str(args)


def _exception_repr(value):
    return type(value).__name__ + "(" + ", ".join(repr(item) for item in value.args) + ")"


def _exception_add_note(value, note, /):
    if not isinstance(value, BaseException):
        raise TypeError("add_note requires an exception")
    if not isinstance(note, str):
        raise TypeError("note must be a str")
    if not hasattr(value, "__notes__"):
        value.__notes__ = []
    if not isinstance(value.__notes__, list):
        raise TypeError("Cannot add note: __notes__ is not a list")
    value.__notes__.append(note)


def _exception_with_traceback(value, tb, /):
    if not isinstance(value, BaseException):
        raise TypeError("with_traceback requires an exception")
    value.__traceback__ = tb
    return value


def _traceback_constructor(tb_next, tb_frame, tb_lasti, tb_lineno):
    lasti = _index_as_integer(tb_lasti)
    lineno = _index_as_integer(tb_lineno)
    if not -(1 << 31) <= lasti < 1 << 31 or not -(1 << 31) <= lineno < 1 << 31:
        raise OverflowError("traceback offsets must fit in a signed 32-bit integer")
    return _new_traceback(tb_next, tb_frame, lasti, lineno)
