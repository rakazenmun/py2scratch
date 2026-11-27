from binascii import crc32
from struct import pack as _pack, unpack as _unpack

DEFLATED = 8
MAX_WBITS = 15
DEF_MEM_LEVEL = 8
Z_NO_COMPRESSION = 0
Z_BEST_SPEED = 1
Z_BEST_COMPRESSION = 9
Z_DEFAULT_COMPRESSION = -1
Z_DEFAULT_STRATEGY = 0
Z_FILTERED = 1
Z_HUFFMAN_ONLY = 2
Z_RLE = 3
Z_FIXED = 4

_LENGTH_BASE = (3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258)
_LENGTH_EXTRA = (0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0)
_DISTANCE_BASE = (1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577)
_DISTANCE_EXTRA = (0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13)
_CODE_ORDER = (16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15)


class error(Exception):
    pass


def adler32(data, value=1, /):
    a, b = value & 65535, (value >> 16) & 65535
    for byte in data:
        a = (a + byte) % 65521
        b = (b + a) % 65521
    return (b << 16) | a


class _BitReader:
    def __init__(self, data, position):
        self.data = data
        self.position = position
        self.buffer = 0
        self.available = 0

    def read(self, count):
        while self.available < count:
            if self.position >= len(self.data):
                raise _Incomplete("incomplete compressed stream")
            self.buffer |= self.data[self.position] << self.available
            self.position += 1
            self.available += 8
        value = self.buffer & ((1 << count) - 1)
        self.buffer >>= count
        self.available -= count
        return value

    def align(self):
        self.buffer = 0
        self.available = 0

    def raw(self, size):
        if self.position + size > len(self.data):
            raise _Incomplete("incomplete stored block")
        start = self.position
        self.position += size
        return self.data[start:self.position]


class _BitWriter:
    def __init__(self):
        self.output = []
        self.buffer = 0
        self.available = 0

    def write(self, value, count):
        self.buffer |= value << self.available
        self.available += count
        while self.available >= 8:
            self.output.append(self.buffer & 255)
            self.buffer >>= 8
            self.available -= 8

    def huffman(self, code, count):
        reverse = 0
        for _ in range(count):
            reverse = (reverse << 1) | (code & 1)
            code >>= 1
        self.write(reverse, count)

    def finish(self):
        if self.available:
            self.output.append(self.buffer & 255)
        return bytes(self.output)


class _Huffman:
    def __init__(self, lengths):
        counts = [0] * 16
        for length in lengths:
            if not 0 <= length <= 15:
                raise error("invalid code length")
            if length:
                counts[length] += 1
        self.maximum = max(lengths, default=0)
        codes = [0] * 16
        code = 0
        for width in range(1, 16):
            code = (code + counts[width - 1]) << 1
            codes[width] = code
            if code + counts[width] > 1 << width:
                raise error("oversubscribed Huffman tree")
        groups = [[] for _ in range(16)]
        for symbol, length in enumerate(lengths):
            if length:
                groups[length].append(symbol)
        self.counts = counts
        self.codes = codes
        self.starts = []
        self.symbols = []
        for group in groups:
            self.starts.append(len(self.symbols))
            self.symbols.extend(group)

    def decode(self, reader):
        code = 0
        for width in range(1, self.maximum + 1):
            code = (code << 1) | reader.read(1)
            offset = code - self.codes[width]
            if 0 <= offset < self.counts[width]:
                return self.symbols[self.starts[width] + offset]
        raise error("invalid Huffman code")


def _fixed_trees():
    literal_lengths = [8] * 144 + [9] * 112 + [7] * 24 + [8] * 8
    return _Huffman(literal_lengths), _Huffman([5] * 32)


def _dynamic_trees(reader):
    literals = reader.read(5) + 257
    distances = reader.read(5) + 1
    codes = reader.read(4) + 4
    code_lengths = [0] * 19
    for index in range(codes):
        code_lengths[_CODE_ORDER[index]] = reader.read(3)
    code_tree = _Huffman(code_lengths)
    lengths = []
    target = literals + distances
    while len(lengths) < target:
        symbol = code_tree.decode(reader)
        if symbol < 16:
            lengths.append(symbol)
        else:
            if symbol == 16:
                if not lengths:
                    raise error("missing previous code length")
                repeat, value = reader.read(2) + 3, lengths[-1]
            elif symbol == 17:
                repeat, value = reader.read(3) + 3, 0
            else:
                repeat, value = reader.read(7) + 11, 0
            lengths.extend([value] * repeat)
        if len(lengths) > target:
            raise error("invalid code length repeat")
    if not lengths[256]:
        raise error("missing end-of-block code")
    return _Huffman(lengths[:literals]), _Huffman(lengths[literals:])


def _inflate(data, position=0, window=32768):
    reader = _BitReader(data, position)
    output = []
    final = False
    fixed = None
    while not final:
        final = bool(reader.read(1))
        block = reader.read(2)
        if block == 0:
            reader.align()
            length, inverse = _unpack("<HH", reader.raw(4))
            if length ^ 65535 != inverse:
                raise error("invalid stored block length")
            output.extend(reader.raw(length))
            continue
        if block == 1:
            if fixed is None:
                fixed = _fixed_trees()
            literals, distances = fixed
        elif block == 2:
            literals, distances = _dynamic_trees(reader)
        else:
            raise error("invalid block type")
        while True:
            symbol = literals.decode(reader)
            if symbol < 256:
                output.append(symbol)
            elif symbol == 256:
                break
            else:
                index = symbol - 257
                if not 0 <= index < len(_LENGTH_BASE):
                    raise error("invalid length code")
                count = _LENGTH_BASE[index] + reader.read(_LENGTH_EXTRA[index])
                distance_code = distances.decode(reader)
                if distance_code >= len(_DISTANCE_BASE):
                    raise error("invalid distance code")
                distance = _DISTANCE_BASE[distance_code] + reader.read(_DISTANCE_EXTRA[distance_code])
                if distance > len(output) or distance > window:
                    raise error("invalid backward distance")
                for _ in range(count):
                    output.append(output[len(output) - distance])
    return bytes(output), reader.position


def _concat(chunks):
    result = b""
    for chunk in chunks:
        result += chunk
    return result


def _stored(data):
    chunks = []
    count = max(1, (len(data) + 65534) // 65535)
    for index in range(count):
        chunk = data[index * 65535:(index + 1) * 65535]
        length = len(chunk)
        chunks.append(bytes([1 if index == count - 1 else 0]) + _pack("<HH", length, length ^ 65535) + chunk)
    return _concat(chunks)


def _fixed_literal(writer, symbol):
    if symbol <= 143:
        writer.huffman(48 + symbol, 8)
    elif symbol <= 255:
        writer.huffman(400 + symbol - 144, 9)
    elif symbol <= 279:
        writer.huffman(symbol - 256, 7)
    else:
        writer.huffman(192 + symbol - 280, 8)


def _code_index(number, bases):
    index = len(bases) - 1
    while index and bases[index] > number:
        index -= 1
    return index


def _fixed_compress(data, window):
    writer = _BitWriter()
    writer.write(3, 3)
    recent = {}
    position = 0
    while position < len(data):
        match_length, distance = 0, 0
        if position + 3 <= len(data):
            key = data[position:position + 3]
            previous = recent.get(key, -1)
            if previous >= 0 and position - previous <= window:
                distance = position - previous
                limit = min(258, len(data) - position)
                while match_length < limit and data[position + match_length] == data[previous + match_length]:
                    match_length += 1
        if match_length >= 3:
            index = _code_index(match_length, _LENGTH_BASE)
            _fixed_literal(writer, index + 257)
            writer.write(match_length - _LENGTH_BASE[index], _LENGTH_EXTRA[index])
            index = _code_index(distance, _DISTANCE_BASE)
            writer.huffman(index, 5)
            writer.write(distance - _DISTANCE_BASE[index], _DISTANCE_EXTRA[index])
            advance = match_length
        else:
            _fixed_literal(writer, data[position])
            advance = 1
        for index in range(position, min(position + advance, len(data) - 2)):
            recent[data[index:index + 3]] = index
        position += advance
    _fixed_literal(writer, 256)
    return writer.finish()


def _deflate(data, level, bits=15):
    if not isinstance(data, bytes):
        data = bytes(data)
    if not -1 <= level <= 9:
        raise error("invalid compression level")
    stored = _stored(data)
    if level == 0:
        return stored
    fixed = _fixed_compress(data, 1 << bits)
    return fixed if len(fixed) <= len(stored) else stored


def compress(data, /, level=-1, wbits=15):
    data = bytes(data)
    if -15 <= wbits <= -8:
        return _deflate(data, level, -wbits)
    if 24 <= wbits <= 31:
        return _gzip_compress(data, level, 0, wbits - 16)
    if not 8 <= wbits <= 15:
        raise ValueError("invalid compression window")
    cmf = ((wbits - 8) << 4) | 8
    flags = 0 if level == 0 else 128
    flags += (-(cmf * 256 + flags)) % 31
    return bytes([cmf, flags]) + _deflate(data, level, wbits) + _pack(">I", adler32(data))


def decompress(data, /, wbits=15, bufsize=16384):
    data = bytes(data)
    if -15 <= wbits <= -8:
        return _inflate(data, window=1 << -wbits)[0]
    if 24 <= wbits <= 31 or 40 <= wbits <= 47 and data[:2] == b"\x1f\x8b":
        return _gzip_decompress(data, multiple=False)
    if wbits not in (0, 8, 9, 10, 11, 12, 13, 14, 15, 40, 41, 42, 43, 44, 45, 46, 47):
        raise error("invalid decompression window")
    if len(data) < 2:
        raise error("incomplete zlib header")
    cmf, flags = data[0], data[1]
    bits = (cmf >> 4) + 8
    if cmf & 15 != 8 or bits > 15 or (cmf * 256 + flags) % 31:
        raise error("incorrect zlib header")
    if flags & 32:
        raise error("preset dictionaries are unsupported")
    if wbits and bits > (wbits & 15):
        raise error("invalid window size")
    result, stop = _inflate(data, 2, 1 << bits)
    if stop + 4 > len(data) or _unpack(">I", data[stop:stop + 4])[0] != adler32(result):
        raise error("incorrect data checksum")
    return result


def _gzip_compress(data, level, mtime, bits=15):
    xfl = 2 if level == 9 else 4 if level == 1 else 0
    header = b"\x1f\x8b\x08\x00" + _pack("<I", mtime) + bytes([xfl, 255])
    return header + _deflate(data, level, bits) + _pack("<II", crc32(data), len(data) & 0xffffffff)


def _gzip_decompress(data, multiple=True):
    parts = []
    position = 0
    while position < len(data):
        start = position
        if len(data) - position < 10 or data[position:position + 3] != b"\x1f\x8b\x08":
            raise error("invalid gzip header")
        flags = data[position + 3]
        if flags & 224:
            raise error("reserved gzip header flags")
        position += 10
        if flags & 4:
            if position + 2 > len(data):
                raise error("incomplete gzip extra field")
            length = _unpack("<H", data[position:position + 2])[0]
            position += 2 + length
        for flag in (8, 16):
            if flags & flag:
                while position < len(data) and data[position]:
                    position += 1
                if position >= len(data):
                    raise error("incomplete gzip header string")
                position += 1
        if flags & 2:
            if position + 2 > len(data) or _unpack("<H", data[position:position + 2])[0] != crc32(data[start:position]) & 65535:
                raise error("incorrect gzip header checksum")
            position += 2
        result, stop = _inflate(data, position)
        if stop + 8 > len(data):
            raise error("incomplete gzip trailer")
        checksum, size = _unpack("<II", data[stop:stop + 8])
        if checksum != crc32(result) or size != len(result) & 0xffffffff:
            raise error("incorrect gzip checksum or size")
        parts.append(result)
        if not multiple:
            break
        position = stop + 8
        while position < len(data) and data[position] == 0:
            position += 1
    return _concat(parts)


Z_NO_FLUSH = 0
Z_PARTIAL_FLUSH = 1
Z_SYNC_FLUSH = 2
Z_FULL_FLUSH = 3
Z_FINISH = 4
Z_BLOCK = 5
Z_TREES = 6
ZLIB_VERSION = ZLIB_RUNTIME_VERSION = "PyScratch DEFLATE"


class _Incomplete(error):
    pass


def _stream_header(wbits, level, dictionary):
    if wbits < 0:
        return b""
    if wbits > 15:
        return b"\x1f\x8b\x08\x00\x00\x00\x00\x00" + bytes([2 if level == 9 else 4 if level == 1 else 0, 255])
    cmf = ((max(9, wbits) - 8) << 4) | 8
    flags = 0 if level == 0 else 64 if level <= 3 and level >= 0 else 192 if level >= 7 else 128
    if dictionary:
        flags |= 32
    flags += (-(cmf * 256 + flags)) % 31
    return bytes([cmf, flags]) + (_pack(">I", adler32(dictionary)) if dictionary else b"")


class Compress:
    def __init__(self, level, method, wbits, memLevel, strategy, zdict):
        if not -1 <= level <= 9 or method != DEFLATED or not 1 <= memLevel <= 9 or not 0 <= strategy <= 4:
            raise ValueError("Invalid initialization option")
        if not (8 <= wbits <= 15 or -15 <= wbits <= -9 or 25 <= wbits <= 31):
            raise ValueError("Invalid initialization option")
        if zdict and wbits > 15:
            raise ValueError("gzip wrapper does not support dictionaries")
        self._level, self._bits = level, wbits
        self._header = _stream_header(wbits, level, zdict)
        self._data = b""
        self._finished = False
        self._checksum = 0 if wbits > 15 else 1
        self._size = 0

    def compress(self, data, /):
        if self._finished:
            raise error("inconsistent stream state")
        data = bytes(data)
        self._data += data
        self._size += len(data)
        self._checksum = crc32(data, self._checksum) if self._bits > 15 else adler32(data, self._checksum)
        header, self._header = self._header, b""
        return header

    def flush(self, mode=Z_FINISH, /):
        if self._finished:
            raise error("inconsistent stream state")
        if mode == Z_NO_FLUSH:
            return b""
        header, self._header = self._header, b""
        data, self._data = self._data, b""
        if mode == Z_FINISH:
            bits = self._bits - 16 if self._bits > 15 else abs(self._bits)
            result = header + _deflate(data, self._level, bits)
            if self._bits > 15:
                result += _pack("<II", self._checksum, self._size & 0xffffffff)
            elif self._bits > 0:
                result += _pack(">I", self._checksum)
            self._finished = True
            return result
        if mode not in (Z_PARTIAL_FLUSH, Z_SYNC_FLUSH, Z_FULL_FLUSH, Z_BLOCK):
            raise error("unsupported flush mode")
        result = header
        for index in range(0, len(data), 65535):
            part = data[index:index + 65535]
            result += b"\x00" + _pack("<HH", len(part), len(part) ^ 65535) + part
        if mode != Z_BLOCK:
            result += b"\x00\x00\x00\xff\xff"
        return result

    def copy(self, /):
        from copy import copy
        if self._finished:
            raise ValueError("Inconsistent stream state")
        return copy(self)


def compressobj(level=-1, method=DEFLATED, wbits=MAX_WBITS, memLevel=DEF_MEM_LEVEL, strategy=Z_DEFAULT_STRATEGY, zdict=b""):
    return Compress(level, method, wbits, memLevel, strategy, bytes(zdict))


class Decompress:
    def __init__(self, wbits, zdict):
        if not (wbits == 0 or 8 <= wbits <= 15 or -15 <= wbits <= -8 or 24 <= wbits <= 31 or 40 <= wbits <= 47):
            raise ValueError("Invalid initialization option")
        self._bits = wbits
        self._dictionary = zdict
        self._reader = _BitReader(b"", 0)
        self._window = 32768
        self._history = []
        self._checksum = 1
        self._size = 0
        self._wrapper = "raw" if wbits < 0 else None
        self._state = "block" if wbits < 0 else "header"
        if wbits < 0:
            self._history = list(zdict[-(1 << -wbits):])
            self._window = 1 << -wbits
        self._final = False
        self._remaining = 0
        self._distance = 0
        self._fixed = None
        self._literals, self._distances = None, None
        self.eof = False
        self.unused_data = b""
        self.unconsumed_tail = b""

    def _read_header(self):
        reader = self._reader
        data = reader.data
        start = reader.position
        header = reader.raw(2)
        gzip = 24 <= self._bits <= 31 or 40 <= self._bits <= 47 and header == b"\x1f\x8b"
        if gzip:
            self._wrapper = "gzip"
            rest = reader.raw(8)
            if header != b"\x1f\x8b" or rest[0] != 8 or rest[1] & 224:
                raise error("invalid gzip header")
            flags = rest[1]
            if flags & 4:
                reader.raw(_unpack("<H", reader.raw(2))[0])
            for flag in (8, 16):
                if flags & flag:
                    while reader.raw(1) != b"\x00":
                        pass
            if flags & 2:
                expected = crc32(data[start:reader.position]) & 65535
                if _unpack("<H", reader.raw(2))[0] != expected:
                    raise error("incorrect gzip header checksum")
            self._checksum = 0
        else:
            self._wrapper = "zlib"
            cmf, flags = tuple(header)
            bits = (cmf >> 4) + 8
            if cmf & 15 != 8 or bits > 15 or (cmf * 256 + flags) % 31:
                raise error("incorrect zlib header")
            if self._bits and bits > (self._bits & 15):
                raise error("invalid window size")
            self._window = 1 << bits
            if flags & 32:
                expected = _unpack(">I", reader.raw(4))[0]
                if not self._dictionary or adler32(self._dictionary) != expected:
                    raise error("preset dictionary required")
                self._history = list(self._dictionary[-self._window:])
        self._state = "block"

    def _finish_block(self):
        if self._final:
            self._reader.align()
            self._state = "trailer"
        else:
            self._state = "block"

    def _output(self, value, output):
        output.append(value)
        self._history.append(value)
        self._size += 1
        if self._wrapper == "gzip":
            self._checksum = crc32(bytes([value]), self._checksum)
        elif self._wrapper == "zlib":
            a = ((self._checksum & 65535) + value) % 65521
            self._checksum = (((self._checksum >> 16) + a) % 65521) * 65536 + a

    def decompress(self, data, /, max_length=0):
        if max_length < 0:
            raise ValueError("max_length must be non-negative")
        data = bytes(data)
        if self.eof:
            self.unused_data += data
            return b""
        reader = self._reader
        self.unconsumed_tail = b""
        reader.data += data
        output = []
        limited = False
        while not self.eof:
            if max_length and len(output) >= max_length and self._state != "trailer":
                limited = True
                break
            checkpoint = (reader.position, reader.buffer, reader.available)
            try:
                if self._state == "header":
                    self._read_header()
                elif self._state == "block":
                    final = bool(reader.read(1))
                    block = reader.read(2)
                    if block == 0:
                        reader.align()
                        length, inverse = _unpack("<HH", reader.raw(4))
                        if length ^ 65535 != inverse:
                            raise error("invalid stored block length")
                        self._remaining = length
                        self._state = "stored"
                    elif block == 1:
                        if self._fixed is None:
                            self._fixed = _fixed_trees()
                        self._literals, self._distances = self._fixed
                        self._state = "codes"
                    elif block == 2:
                        self._literals, self._distances = _dynamic_trees(reader)
                        self._state = "codes"
                    else:
                        raise error("invalid block type")
                    self._final = final
                elif self._state == "stored":
                    if not self._remaining:
                        self._finish_block()
                        continue
                    value = reader.raw(1)[0]
                    self._output(value, output)
                    self._remaining -= 1
                elif self._state == "match":
                    self._output(self._history[-self._distance], output)
                    self._remaining -= 1
                    if not self._remaining:
                        self._state = "codes"
                elif self._state == "codes":
                    symbol = self._literals.decode(reader)
                    if symbol < 256:
                        self._output(symbol, output)
                    elif symbol == 256:
                        self._finish_block()
                    else:
                        index = symbol - 257
                        if not 0 <= index < len(_LENGTH_BASE):
                            raise error("invalid length code")
                        length = _LENGTH_BASE[index] + reader.read(_LENGTH_EXTRA[index])
                        index = self._distances.decode(reader)
                        if index >= len(_DISTANCE_BASE):
                            raise error("invalid distance code")
                        distance = _DISTANCE_BASE[index] + reader.read(_DISTANCE_EXTRA[index])
                        if distance > len(self._history) or distance > self._window:
                            raise error("invalid backward distance")
                        self._remaining, self._distance = length, distance
                        self._state = "match"
                elif self._state == "trailer":
                    if self._wrapper == "zlib":
                        if _unpack(">I", reader.raw(4))[0] != self._checksum:
                            raise error("incorrect data checksum")
                    elif self._wrapper == "gzip":
                        checksum, size = _unpack("<II", reader.raw(8))
                        if checksum != self._checksum or size != self._size & 0xffffffff:
                            raise error("incorrect gzip checksum or size")
                    self.eof = True
            except _Incomplete:
                reader.position, reader.buffer, reader.available = checkpoint
                break
        if len(self._history) > self._window:
            self._history = self._history[-self._window:]
        if self.eof:
            self.unused_data += reader.data[reader.position:]
            reader.data = b""
        elif limited:
            self.unconsumed_tail = reader.data[reader.position:]
            reader.data = b""
        else:
            reader.data = reader.data[reader.position:]
        reader.position = 0
        return bytes(output)

    def flush(self, length=DEF_MEM_LEVEL * 2048, /):
        if length <= 0:
            raise ValueError("length must be greater than zero")
        return self.decompress(self.unconsumed_tail)

    def copy(self, /):
        from copy import deepcopy
        return deepcopy(self)


def decompressobj(wbits=MAX_WBITS, zdict=b""):
    return Decompress(wbits, bytes(zdict))
