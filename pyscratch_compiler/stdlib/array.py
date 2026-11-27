import struct as _struct

typecodes = "bBuhHiIlLqQfd"
_formats = {"u": "I", "l": "q", "L": "Q"}


class array:
    def __init__(self, typecode, initializer=(), /):
        if not isinstance(typecode, str) or len(typecode) != 1:
            raise TypeError("typecode must be one character")
        if typecode not in typecodes:
            raise ValueError("bad typecode")
        self._typecode = typecode
        self._struct = _struct.Struct("<" + _formats.get(typecode, typecode))
        self._values = []
        if isinstance(initializer, bytes):
            self.frombytes(initializer)
        elif isinstance(initializer, str):
            self.fromunicode(initializer)
        else:
            self.extend(initializer)

    @property
    def typecode(self):
        return self._typecode

    @property
    def itemsize(self):
        return self._struct.size

    def __len__(self):
        return len(self._values)

    def __iter__(self):
        return iter(self._values)

    def __contains__(self, value):
        return value in self._values

    def __getitem__(self, index):
        value = self._values[index]
        if isinstance(index, int):
            return value
        return array(self.typecode, value)

    def __setitem__(self, index, value):
        if not isinstance(index, int):
            raise TypeError("only integer index assignment is supported")
        self._values[index] = self._convert(value)

    def __delitem__(self, index):
        del self._values[index]

    def __repr__(self):
        head = "array(" + repr(self.typecode)
        if not self:
            return head + ")"
        return head + ", " + repr(self.tounicode() if self.typecode == "u" else self._values) + ")"

    def __eq__(self, other):
        return isinstance(other, array) and self._values == other._values

    def __lt__(self, other):
        return self._values < other._values if isinstance(other, array) else NotImplemented

    def __le__(self, other):
        return self._values <= other._values if isinstance(other, array) else NotImplemented

    def __gt__(self, other):
        return self._values > other._values if isinstance(other, array) else NotImplemented

    def __ge__(self, other):
        return self._values >= other._values if isinstance(other, array) else NotImplemented

    def __add__(self, other):
        self._compatible(other)
        return array(self.typecode, self._values + other._values)

    def __mul__(self, n):
        return array(self.typecode, self._values * n)

    __rmul__ = __mul__

    def _compatible(self, other):
        if not isinstance(other, array) or other.typecode != self.typecode:
            raise TypeError("array typecodes must match")

    def _convert(self, value):
        if self.typecode == "u":
            if not isinstance(value, str) or len(value) != 1:
                raise TypeError("unicode arrays accept single characters")
            return value
        if self.typecode not in "fd":
            if not isinstance(value, int):
                raise TypeError("array requires an integer")
            limit = 1 << (self.itemsize * 8)
            if self.typecode in "bhilq":
                if not -limit // 2 <= value < limit // 2:
                    raise OverflowError("array integer is out of range")
            elif not 0 <= value < limit:
                raise OverflowError("array integer is out of range")
            return int(value)
        packed = self._struct.pack(value)
        return self._struct.unpack(packed)[0]

    def append(self, value, /):
        self._values.append(self._convert(value))

    def extend(self, iterable, /):
        if isinstance(iterable, array):
            self._compatible(iterable)
            self._values.extend(iterable._values)
        else:
            for value in iterable:
                self.append(value)

    def insert(self, index, value, /):
        self._values.insert(index, self._convert(value))

    def pop(self, index=-1, /):
        return self._values.pop(index)

    def remove(self, value, /):
        self._values.pop(self._values.index(value))

    def count(self, value, /):
        return self._values.count(value)

    def index(self, value, start=0, stop=None, /):
        return self._values.index(value, start, stop)

    def reverse(self):
        self._values.reverse()

    def tolist(self):
        return self._values.copy()

    def fromlist(self, values, /):
        if not isinstance(values, list):
            raise TypeError("argument must be a list")
        converted = [self._convert(value) for value in values]
        self._values.extend(converted)

    def tobytes(self):
        result = b""
        unicode_data = self.typecode == "u"
        for value in self._values:
            result += self._struct.pack(ord(value) if unicode_data else value)
        return result

    def frombytes(self, data, /):
        if not isinstance(data, bytes):
            raise TypeError("argument must be bytes")
        if len(data) % self.itemsize:
            raise ValueError("byte length is not a multiple of item size")
        unicode_data = self.typecode == "u"
        for row in self._struct.iter_unpack(data):
            self._values.append(chr(row[0]) if unicode_data else row[0])

    def byteswap(self):
        if self.itemsize == 1:
            return
        unicode_data = self.typecode == "u"
        for index, value in enumerate(self._values):
            word = self._struct.pack(ord(value) if unicode_data else value)[::-1]
            converted = self._struct.unpack(word)[0]
            self._values[index] = chr(converted) if unicode_data else converted

    def tounicode(self):
        if self.typecode != "u":
            raise ValueError("not a unicode array")
        return "".join(self._values)

    def fromunicode(self, text, /):
        if self.typecode != "u":
            raise ValueError("not a unicode array")
        if not isinstance(text, str):
            raise TypeError("argument must be a string")
        self._values.extend(text)

    def tofile(self, f, /):
        f.write(self.tobytes())

    def fromfile(self, f, n, /):
        data = f.read(n * self.itemsize)
        self.frombytes(data)
        if len(data) < n * self.itemsize:
            raise EOFError("not enough bytes in stream")


ArrayType = array
