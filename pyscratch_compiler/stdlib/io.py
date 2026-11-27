SEEK_SET = 0
SEEK_CUR = 1
SEEK_END = 2


class UnsupportedOperation(OSError, ValueError):
    pass


DEFAULT_BUFFER_SIZE = 8192


class IOBase:
    closed = False

    def _check_closed(self):
        if self.closed:
            raise ValueError("I/O operation on closed file")

    def close(self):
        if not self.closed:
            try:
                self.flush()
            finally:
                self.closed = True

    def flush(self):
        self._check_closed()

    def readable(self):
        return False

    def writable(self):
        return False

    def seekable(self):
        return False

    def isatty(self):
        self._check_closed()
        return False

    def fileno(self):
        raise UnsupportedOperation("fileno")

    def seek(self, offset, whence=0):
        raise UnsupportedOperation("seek")

    def tell(self):
        return self.seek(0, 1)

    def truncate(self, size=None):
        raise UnsupportedOperation("truncate")

    def readline(self, size=-1):
        self._check_closed()
        pieces = []
        length = 0
        while size < 0 or length < size:
            char = self.read(1)
            if not char:
                break
            pieces.append(char)
            length += len(char)
            if char in ("\n", b"\n"):
                break
        return self._combine(pieces)

    def _combine(self, pieces):
        result = self._empty
        for part in pieces:
            result += part
        return result

    def readlines(self, hint=-1):
        result = []
        total = 0
        for line in self:
            result.append(line)
            total += len(line)
            if hint > 0 and total > hint:
                break
        return result

    def writelines(self, lines):
        self._check_closed()
        for line in lines:
            self.write(line)

    def __iter__(self):
        self._check_closed()
        return self

    def __next__(self):
        line = self.readline()
        if not line:
            raise StopIteration
        return line

    def __enter__(self):
        self._check_closed()
        return self

    def __exit__(self, *details):
        self.close()


class RawIOBase(IOBase):
    _empty = b""

    def read(self, size=-1):
        if size is None or size < 0:
            return self.readall()
        target = [0] * size
        count = self.readinto(target)
        return None if count is None else bytes(target[:count])

    def readall(self):
        output = []
        while True:
            chunk = self.read(DEFAULT_BUFFER_SIZE)
            if not chunk:
                return self._combine(output) if output or chunk is not None else None
            output.append(chunk)

    def readinto(self, buffer):
        raise UnsupportedOperation("readinto")

    def write(self, data):
        raise UnsupportedOperation("write")


class BufferedIOBase(IOBase):
    _empty = b""

    def read(self, size=-1):
        raise UnsupportedOperation("read")

    def read1(self, size=-1):
        return self.read(size)

    def readinto(self, buffer):
        data = self.read(len(buffer))
        if data is None:
            return None
        for i, value in enumerate(data):
            buffer[i] = value
        return len(data)

    def readinto1(self, buffer):
        return self.readinto(buffer)

    def write(self, data):
        raise UnsupportedOperation("write")

    def detach(self):
        raise UnsupportedOperation("detach")


class TextIOBase(IOBase):
    _empty = ""
    encoding = None
    errors = None
    newlines = None

    def read(self, size=-1):
        raise UnsupportedOperation("read")

    def write(self, data):
        raise UnsupportedOperation("write")

    def detach(self):
        raise UnsupportedOperation("detach")


class _MemoryStream(IOBase):
    def _open(self):
        if self.closed:
            raise ValueError("I/O operation on closed file")

    def close(self):
        self.closed = True
        self._buffer = self._empty

    def getvalue(self):
        self._open()
        return self._buffer

    def readable(self):
        self._open()
        return True

    def writable(self):
        self._open()
        return True

    def seekable(self):
        self._open()
        return True

    def flush(self):
        self._open()

    def isatty(self):
        self._open()
        return False

    def fileno(self):
        self._open()
        raise UnsupportedOperation("fileno")

    def tell(self):
        self._open()
        return self._position

    def seek(self, offset, whence=0, /):
        self._open()
        if not isinstance(offset, int) or not isinstance(whence, int):
            raise TypeError("seek arguments must be integers")
        if whence == SEEK_SET:
            position = offset
            if position < 0:
                raise ValueError("negative seek position")
        elif whence == SEEK_CUR or whence == SEEK_END:
            if offset and isinstance(self, StringIO):
                raise OSError("nonzero relative seek is unavailable for text streams")
            origin = self._position if whence == SEEK_CUR else len(self._buffer)
            position = max(0, origin + offset)
        else:
            raise ValueError("invalid seek origin")
        self._position = position
        return position

    def read(self, size=-1, /):
        self._open()
        if size is None:
            size = -1
        if not isinstance(size, int):
            raise TypeError("size must be an integer")
        start = self._position
        if start >= len(self._buffer):
            return self._empty
        end = len(self._buffer) if size < 0 else min(start + size, len(self._buffer))
        self._position = end
        return self._buffer[start:end]

    def _line_stop(self, size):
        start = self._position
        end = len(self._buffer) if size < 0 else min(start + size, len(self._buffer))
        marker = self._line_end
        match = 0
        for index in range(start, end):
            if self._buffer[index] == marker[match]:
                match += 1
                if match == len(marker):
                    return index + 1
            else:
                match = (1 if self._buffer[index] == marker[0] else 0)
        return end

    def readline(self, size=-1, /):
        self._open()
        if not isinstance(size, int):
            raise TypeError("size must be an integer")
        start = self._position
        if start >= len(self._buffer):
            return self._empty
        end = self._line_stop(size)
        self._position = end
        return self._buffer[start:end]

    def readlines(self, hint=-1, /):
        self._open()
        result = []
        length = 0
        for line in self:
            result.append(line)
            length += len(line)
            if hint > 0 and length > hint:
                break
        return result

    def __iter__(self):
        self._open()
        return self._lines()

    def _lines(self):
        while True:
            line = self.readline()
            if not line:
                return
            yield line

    def truncate(self, size=None, /):
        self._open()
        if size is None:
            size = self._position
        if not isinstance(size, int):
            raise TypeError("size must be an integer")
        if size < 0:
            raise ValueError("negative size")
        self._buffer = self._buffer[:size]
        return size

    def write(self, data, /):
        self._open()
        if type(data) is not type(self._empty):
            raise TypeError("incorrect data type for stream")
        length = len(data)
        if length:
            data = self._translate(data)
            start = self._position
            if start > len(self._buffer):
                self._buffer += self._padding(start - len(self._buffer))
            end = start + len(data)
            self._buffer = self._buffer[:start] + data + self._buffer[end:]
            self._position = end
        return length

    def _translate(self, data):
        return data

    def writelines(self, lines, /):
        for line in lines:
            self.write(line)

    def __enter__(self):
        self._open()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()


class StringIO(_MemoryStream, TextIOBase):
    _empty = ""

    def __init__(self, initial_value="", newline="\n"):
        if initial_value is None:
            initial_value = ""
        if not isinstance(initial_value, str):
            raise TypeError("initial_value must be a string")
        if newline not in (None, "", "\n", "\r", "\r\n"):
            raise ValueError("illegal newline value")
        self.closed = False
        self._newline = newline
        self._seen_newlines = []
        self._line_end = newline if newline else "\n"
        self._buffer = self._translate(initial_value)
        self._position = 0

    @property
    def newlines(self):
        if not self._seen_newlines:
            return None
        found = [marker for marker in ("\r", "\n", "\r\n") if marker in self._seen_newlines]
        return found[0] if len(found) == 1 else tuple(found)

    def _translate(self, text):
        if self._newline is None or self._newline == "":
            for marker in ("\r\n", "\r", "\n"):
                if marker in text and marker not in self._seen_newlines:
                    self._seen_newlines.append(marker)
                if marker == "\r\n":
                    check = text.replace(marker, "")
                    for single in ("\r", "\n"):
                        if single in check and single not in self._seen_newlines:
                            self._seen_newlines.append(single)
                    break
        if self._newline is None:
            return text.replace("\r\n", "\n").replace("\r", "\n")
        if self._newline in ("\r", "\r\n"):
            return text.replace("\n", self._newline)
        return text

    def _line_stop(self, size):
        if self._newline != "":
            return super()._line_stop(size)
        start = self._position
        end = len(self._buffer) if size < 0 else min(start + size, len(self._buffer))
        for index in range(start, end):
            char = self._buffer[index]
            if char == "\n":
                return index + 1
            if char == "\r":
                if index + 1 < end and self._buffer[index + 1] == "\n":
                    return index + 2
                return index + 1
        return end

    def _padding(self, length):
        return "\x00" * length


class BytesIO(_MemoryStream, BufferedIOBase):
    _empty = b""
    _line_end = b"\n"

    def __init__(self, initial_bytes=b""):
        if initial_bytes is None:
            initial_bytes = b""
        if not isinstance(initial_bytes, bytes):
            raise TypeError("initial_bytes must be bytes")
        self.closed = False
        self._buffer = initial_bytes
        self._position = 0

    def _padding(self, length):
        return bytes(length)

    def read1(self, size=-1, /):
        return self.read(size)


def text_encoding(encoding, stacklevel=2, /):
    return "locale" if encoding is None else encoding


def open(file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
    from _vfs import open as _open
    return _open(file, mode, buffering, encoding, errors, newline, closefd, opener)


def open_code(path):
    return open(path, "rb")


class FileIO(RawIOBase):
    def __init__(self, file, mode="r", closefd=True, opener=None):
        self._file = open(file, mode.replace("t", "").replace("b", "") + "b", 0, closefd=closefd, opener=opener)
        self.name = self._file.name
        self.mode = self._file.mode
        self.closefd = closefd

    @property
    def closed(self):
        return self._file.closed

    def close(self):
        self._file.close()

    def readable(self):
        return self._file.readable()

    def writable(self):
        return self._file.writable()

    def seekable(self):
        return self._file.seekable()

    def fileno(self):
        return self._file.fileno()

    def isatty(self):
        return self._file.isatty()

    def read(self, size=-1):
        return self._file.read(size)

    def readall(self):
        return self.read()

    def readinto(self, buffer):
        data = self.read(len(buffer))
        for index, value in enumerate(data):
            buffer[index] = value
        return len(data)

    def write(self, data):
        return self._file.write(data)

    def seek(self, offset, whence=0):
        return self._file.seek(offset, whence)

    def tell(self):
        return self._file.tell()

    def truncate(self, size=None):
        return self._file.truncate(size)

    def flush(self):
        return self._file.flush()


class _BufferedStream(BufferedIOBase):
    def __init__(self, raw, buffer_size=DEFAULT_BUFFER_SIZE):
        if buffer_size <= 0:
            raise ValueError("buffer size must be positive")
        self.raw = raw
        self._buffer_size = buffer_size

    @property
    def closed(self):
        return self.raw.closed

    @property
    def name(self):
        return self.raw.name

    @property
    def mode(self):
        return self.raw.mode

    def close(self):
        self.raw.close()

    def detach(self):
        raw = self.raw
        self.flush()
        self.raw = None
        return raw

    def fileno(self):
        return self.raw.fileno()

    def isatty(self):
        return self.raw.isatty()

    def seekable(self):
        return self.raw.seekable()

    def seek(self, offset, whence=0):
        return self.raw.seek(offset, whence)

    def tell(self):
        return self.raw.tell()

    def flush(self):
        self.raw.flush()


class BufferedReader(_BufferedStream):
    def __init__(self, raw, buffer_size=DEFAULT_BUFFER_SIZE):
        if not raw.readable():
            raise OSError("File or stream is not readable")
        super().__init__(raw, buffer_size)

    def readable(self):
        return self.raw.readable()

    def read(self, size=-1):
        return self.raw.read(size)

    def read1(self, size=-1):
        return self.read(self._buffer_size if size < 0 else size)

    def peek(self, size=0):
        position = self.raw.tell()
        data = self.raw.read(max(self._buffer_size, size))
        self.raw.seek(position)
        return data


class BufferedWriter(_BufferedStream):
    def __init__(self, raw, buffer_size=DEFAULT_BUFFER_SIZE):
        if not raw.writable():
            raise OSError("File or stream is not writable")
        super().__init__(raw, buffer_size)

    def writable(self):
        return self.raw.writable()

    def write(self, data):
        return self.raw.write(data)

    def truncate(self, size=None):
        return self.raw.truncate(size)


class BufferedRandom(BufferedReader, BufferedWriter):
    def __init__(self, raw, buffer_size=DEFAULT_BUFFER_SIZE):
        if not raw.readable() or not raw.writable() or not raw.seekable():
            raise OSError("File or stream is not readable writable and seekable")
        _BufferedStream.__init__(self, raw, buffer_size)


class BufferedRWPair(BufferedIOBase):
    def __init__(self, reader, writer, buffer_size=DEFAULT_BUFFER_SIZE):
        self._reader = BufferedReader(reader, buffer_size)
        self._writer = BufferedWriter(writer, buffer_size)

    @property
    def closed(self):
        return self._writer.closed

    def read(self, size=-1):
        return self._reader.read(size)

    def read1(self, size=-1):
        return self._reader.read1(size)

    def peek(self, size=0):
        return self._reader.peek(size)

    def readinto(self, buffer):
        return self._reader.readinto(buffer)

    def readinto1(self, buffer):
        return self._reader.readinto1(buffer)

    def write(self, data):
        return self._writer.write(data)

    def flush(self):
        self._writer.flush()

    def close(self):
        try:
            self._writer.close()
        finally:
            self._reader.close()

    def readable(self):
        return self._reader.readable()

    def writable(self):
        return self._writer.writable()

    def isatty(self):
        return self._reader.isatty() or self._writer.isatty()


class IncrementalNewlineDecoder:
    def __init__(self, decoder, translate, errors="strict"):
        self.decoder = decoder
        self.translate = translate
        self.errors = errors
        self.reset()

    def reset(self):
        self._pending = ""
        self._seen = set()
        if self.decoder is not None:
            self.decoder.reset()

    @property
    def newlines(self):
        seen = [marker for marker in ("\r", "\n", "\r\n") if marker in self._seen]
        return None if not seen else seen[0] if len(seen) == 1 else tuple(seen)

    def decode(self, input, final=False):
        value = self._pending + (self.decoder.decode(input, final) if self.decoder is not None else input)
        self._pending = ""
        if not final and value.endswith("\r"):
            self._pending = "\r"
            value = value[:-1]
        if "\r\n" in value:
            self._seen.add("\r\n")
        remaining = value.replace("\r\n", "")
        for marker in ("\r", "\n"):
            if marker in remaining:
                self._seen.add(marker)
        return value.replace("\r\n", "\n").replace("\r", "\n") if self.translate else value

    def getstate(self):
        buffer, state = self.decoder.getstate() if self.decoder is not None else (b"", 0)
        return buffer, state * 2 + bool(self._pending)

    def setstate(self, state):
        buffer, flag = state
        self._pending = "\r" if flag & 1 else ""
        if self.decoder is not None:
            self.decoder.setstate((buffer, flag >> 1))


class TextIOWrapper(TextIOBase):
    def __init__(self, buffer, encoding=None, errors=None, newline=None, line_buffering=False, write_through=False):
        if newline not in (None, "", "\r", "\n", "\r\n"):
            raise ValueError("illegal newline")
        self.buffer = buffer
        self.encoding = "utf-8" if encoding in (None, "locale") else encoding
        self.errors = errors or "strict"
        self.line_buffering = line_buffering
        self.write_through = write_through
        self._newline = newline
        self._reset()

    def _reset(self):
        from codecs import getincrementaldecoder, getincrementalencoder
        decoder = getincrementaldecoder(self.encoding)(self.errors)
        self._decoder = IncrementalNewlineDecoder(decoder, self._newline is None) if self._newline in (None, "") else decoder
        self._encoder = getincrementalencoder(self.encoding)(self.errors)
        self._decoded = ""
        self._eof = False
        self._read_started = False

    @property
    def newlines(self):
        return getattr(self._decoder, "newlines", None)

    @property
    def closed(self):
        return self.buffer.closed

    @property
    def name(self):
        return self.buffer.name

    def readable(self):
        return self.buffer.readable()

    def writable(self):
        return self.buffer.writable()

    def seekable(self):
        return self.buffer.seekable()

    def isatty(self):
        return self.buffer.isatty()

    def fileno(self):
        return self.buffer.fileno()

    def flush(self):
        self.buffer.flush()

    def close(self):
        self.buffer.close()

    def detach(self):
        self.flush()
        buffer = self.buffer
        self.buffer = None
        return buffer

    def reconfigure(self, *, encoding=None, errors=None, newline=None, line_buffering=None, write_through=None):
        if self._read_started and any(item is not None for item in (encoding, errors, newline)):
            raise UnsupportedOperation("cannot change encoding after reading")
        self.flush()
        if encoding is not None:
            self.encoding = encoding
        if errors is not None:
            self.errors = errors
        if newline is not None:
            self._newline = newline
        if line_buffering is not None:
            self.line_buffering = line_buffering
        if write_through is not None:
            self.write_through = write_through
        if not self._read_started:
            self._reset()

    def _fill(self):
        if not self._eof:
            chunk = self.buffer.read(1)
            self._eof = not chunk
            self._decoded += self._decoder.decode(chunk, self._eof)

    def read(self, size=-1):
        self._check_closed()
        self._read_started = True
        if size is None:
            size = -1
        if size < 0:
            result = self._decoded + self._decoder.decode(self.buffer.read(), True)
            self._decoded = ""
            self._eof = True
            return result
        while len(self._decoded) < size and not self._eof:
            self._fill()
        output, self._decoded = self._decoded[:size], self._decoded[size:]
        return output

    def readline(self, size=-1):
        self._check_closed()
        self._read_started = True
        terminators = ("\r\n", "\n", "\r") if self._newline == "" else (self._newline or "\n",)
        while True:
            end = len(self._decoded) if size < 0 else min(size, len(self._decoded))
            for index in range(end):
                for marker in terminators:
                    if self._decoded.startswith(marker, index):
                        count = min(end, index + len(marker))
                        result, self._decoded = self._decoded[:count], self._decoded[count:]
                        return result
            if self._eof or size >= 0 and end >= size:
                result, self._decoded = self._decoded[:end], self._decoded[end:]
                return result
            self._fill()

    def tell(self):
        if self._decoded:
            raise UnsupportedOperation("text position requires a decoder cookie")
        return self.buffer.tell()

    def seek(self, offset, whence=0):
        if whence and offset:
            raise UnsupportedOperation("nonzero relative seek")
        position = self.buffer.seek(offset, whence)
        self._reset()
        return position

    def truncate(self, size=None):
        return self.buffer.truncate(size)

    def write(self, text):
        if not isinstance(text, str):
            raise TypeError("write requires str")
        count = len(text)
        if self._newline in ("\r", "\r\n"):
            text = text.replace("\n", self._newline)
        self.buffer.write(self._encoder.encode(text))
        if self.write_through or self.line_buffering and ("\n" in text or "\r" in text):
            self.flush()
        return count


BlockingIOError = BlockingIOError
