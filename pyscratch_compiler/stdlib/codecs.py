import base64 as _base64
import binascii as _binascii
import quopri as _quopri

BOM_UTF8 = b"\xef\xbb\xbf"
BOM_UTF16_LE = b"\xff\xfe"
BOM_UTF16_BE = b"\xfe\xff"
BOM_UTF16 = BOM_LE = BOM = BOM_UTF16_LE
BOM_BE = BOM_UTF16_BE
BOM_UTF32_LE = b"\xff\xfe\x00\x00"
BOM_UTF32_BE = b"\x00\x00\xfe\xff"
BOM_UTF32 = BOM_UTF32_LE
BOM32_LE = BOM_UTF16_LE
BOM32_BE = BOM_UTF16_BE
BOM64_LE = BOM_UTF32_LE
BOM64_BE = BOM_UTF32_BE

_ALIASES = {"utf8": "utf-8", "u8": "utf-8", "utf": "utf-8", "utf8-sig": "utf-8-sig",
            "latin1": "iso8859-1", "latin": "iso8859-1", "latin-1": "iso8859-1", "l1": "iso8859-1",
            "iso-8859-1": "iso8859-1", "us-ascii": "ascii", "646": "ascii",
            "utf16": "utf-16", "utf16-le": "utf-16-le", "utf16-be": "utf-16-be",
            "base64-codec": "base64", "base-64": "base64", "hex-codec": "hex", "quopri-codec": "quopri",
            "quoted-printable": "quopri", "rot-13": "rot13"}
_TEXT = ("utf-8", "utf-8-sig", "utf-16", "utf-16-le", "utf-16-be", "ascii", "iso8859-1")
_EXTRA = ("hex", "base64", "quopri", "rot13")
_searchers = []


def _name(encoding):
    if not isinstance(encoding, str):
        raise TypeError("encoding must be a string")
    name = encoding.lower().replace("_", "-").replace(" ", "-")
    return _ALIASES.get(name, name)


def _rot13(text):
    out = []
    for char in text:
        n = ord(char)
        if 65 <= n <= 90:
            char = chr(65 + (n - 65 + 13) % 26)
        elif 97 <= n <= 122:
            char = chr(97 + (n - 97 + 13) % 26)
        out.append(char)
    return "".join(out)


def _encode(data, name, errors):
    if name in _TEXT:
        return data.encode(name, errors)
    if errors != "strict":
        raise ValueError("binary codecs require strict errors")
    if name == "hex":
        return _binascii.hexlify(data)
    if name == "base64":
        return _base64.encodebytes(data)
    if name == "quopri":
        return _quopri.encodestring(data, quotetabs=True)
    return _rot13(data)


def _decode(data, name, errors):
    if name in _TEXT:
        return data.decode(name, errors)
    if errors != "strict":
        raise ValueError("binary codecs require strict errors")
    if name == "hex":
        return _binascii.unhexlify(data)
    if name == "base64":
        return _base64.decodebytes(data)
    if name == "quopri":
        return _quopri.decodestring(data)
    return _rot13(data)


class CodecInfo:
    def __init__(self, encode, decode, streamreader=None, streamwriter=None,
                 incrementalencoder=None, incrementaldecoder=None, name=None):
        self.name = name
        self.encode, self.decode = encode, decode
        self.streamreader, self.streamwriter = streamreader, streamwriter
        self.incrementalencoder, self.incrementaldecoder = incrementalencoder, incrementaldecoder

    def __iter__(self):
        return iter((self.encode, self.decode, self.streamreader, self.streamwriter))

    def __getitem__(self, index):
        return (self.encode, self.decode, self.streamreader, self.streamwriter)[index]


def _encoder(name):
    def encoder(input, errors="strict"):
        return _encode(input, name, errors), len(input)
    return encoder


def _decoder(name):
    def decoder(input, errors="strict"):
        return _decode(input, name, errors), len(input)
    return decoder


class Codec:
    def encode(self, input, errors="strict"):
        raise NotImplementedError

    def decode(self, input, errors="strict"):
        raise NotImplementedError


class IncrementalEncoder:
    def __init__(self, errors="strict"):
        self.errors = errors
        self.buffer = ""

    def encode(self, input, final=False):
        raise NotImplementedError

    def reset(self):
        pass

    def getstate(self):
        return 0

    def setstate(self, state):
        pass


class IncrementalDecoder:
    def __init__(self, errors="strict"):
        self.errors = errors

    def decode(self, input, final=False):
        raise NotImplementedError

    def reset(self):
        pass

    def getstate(self):
        return b"", 0

    def setstate(self, state):
        pass


class _IncrementalEncoder(IncrementalEncoder):
    def __init__(self, name, errors):
        self.name, self.errors = name, errors
        self._begun = False

    def encode(self, input, final=False):
        name = self.name
        if self._begun:
            if name == "utf-8-sig":
                name = "utf-8"
            elif name == "utf-16":
                name = "utf-16-le"
        result = _encode(input, name, self.errors)
        self._begun = True
        return result

    def reset(self):
        self._begun = False

    def getstate(self):
        return 0 if self._begun else 1

    def setstate(self, state):
        self._begun = state == 0


class _IncrementalDecoder(IncrementalDecoder):
    def __init__(self, name, errors):
        self.name, self.errors = name, errors
        self.reset()

    def reset(self):
        self._buffer = b""
        self._mode = self.name

    def getstate(self):
        return self._buffer, 2 if self._mode in ("utf-16", "utf-8-sig") else (1 if self._mode == "utf-16-be" else 0)

    def setstate(self, state):
        self._buffer, flag = state
        if self.name == "utf-16":
            self._mode = "utf-16" if flag == 2 else "utf-16-be" if flag else "utf-16-le"
        elif self.name == "utf-8-sig":
            self._mode = self.name if flag else "utf-8"
        else:
            self._mode = self.name

    def decode(self, input, final=False):
        buffer = self._buffer + input
        if self._mode == "utf-8-sig":
            if not final and len(buffer) < 3 and buffer == BOM_UTF8[:len(buffer)]:
                self._buffer = buffer
                return ""
            if buffer[:3] == BOM_UTF8:
                buffer = buffer[3:]
            self._mode = "utf-8"
        elif self._mode == "utf-16":
            if not final and len(buffer) < 2:
                self._buffer = buffer
                return ""
            if buffer[:2] == BOM_UTF16_BE:
                self._mode = "utf-16-be"
            elif buffer[:2] == BOM_UTF16_LE:
                self._mode = "utf-16-le"
            elif not buffer and final:
                return ""
            else:
                raise UnicodeError("UTF-16 stream does not start with BOM")
            buffer = buffer[2:]
        end = len(buffer)
        if not final:
            if self._mode == "utf-8":
                index = end - 1
                while index >= 0 and end - index <= 3 and 128 <= buffer[index] <= 191:
                    index -= 1
                if index >= 0:
                    lead = buffer[index]
                    required = 2 if 194 <= lead < 224 else (3 if 224 <= lead < 240 else (4 if 240 <= lead < 245 else 1))
                    if end - index < required:
                        end = index
            elif self._mode in ("utf-16-le", "utf-16-be"):
                end -= end % 2
                if end >= 2:
                    high = buffer[end - (1 if self._mode == "utf-16-le" else 2)]
                    if 216 <= high <= 219:
                        end -= 2
        value = _decode(buffer[:end], self._mode, self.errors)
        self._buffer = buffer[end:]
        return value


def _inc_encoder(name):
    return lambda errors="strict": _IncrementalEncoder(name, errors)


def _inc_decoder(name):
    return lambda errors="strict": _IncrementalDecoder(name, errors)


def lookup(encoding):
    name = _name(encoding)
    if name in _TEXT or name in _EXTRA:
        return CodecInfo(_encoder(name), _decoder(name),
                         streamreader=_reader_factory(name), streamwriter=_writer_factory(name),
                         incrementalencoder=_inc_encoder(name) if name in _TEXT else None,
                         incrementaldecoder=_inc_decoder(name) if name in _TEXT else None, name=name)
    for search in _searchers:
        result = search(name.replace("-", "_"))
        if result is not None:
            return result
    raise LookupError("unknown encoding: " + encoding)


def register(search_function, /):
    if not callable(search_function):
        raise TypeError("codec search function must be callable")
    _searchers.append(search_function)


def unregister(search_function, /):
    if search_function in _searchers:
        _searchers.pop(_searchers.index(search_function))


def encode(obj, encoding="utf-8", errors="strict"):
    return lookup(encoding).encode(obj, errors)[0]


def decode(obj, encoding="utf-8", errors="strict"):
    return lookup(encoding).decode(obj, errors)[0]


def getencoder(encoding):
    return lookup(encoding).encode


def getdecoder(encoding):
    return lookup(encoding).decode


def getincrementalencoder(encoding):
    getter = lookup(encoding).incrementalencoder
    if getter is None:
        raise LookupError(encoding)
    return getter


def getincrementaldecoder(encoding):
    getter = lookup(encoding).incrementaldecoder
    if getter is None:
        raise LookupError(encoding)
    return getter


def iterencode(iterator, encoding, errors="strict", **kwargs):
    encoder = getincrementalencoder(encoding)(errors, **kwargs)
    for item in iterator:
        chunk = encoder.encode(item)
        if chunk:
            yield chunk
    chunk = encoder.encode("", True)
    if chunk:
        yield chunk


def iterdecode(iterator, encoding, errors="strict", **kwargs):
    decoder = getincrementaldecoder(encoding)(errors, **kwargs)
    for item in iterator:
        chunk = decoder.decode(item)
        if chunk:
            yield chunk
    chunk = decoder.decode(b"", True)
    if chunk:
        yield chunk


class StreamReader(Codec):
    def __init__(self, stream, errors="strict"):
        self.stream, self.errors = stream, errors
        self._buffer = ""

    def read(self, size=-1, chars=-1, firstline=False):
        if chars < 0:
            chars = size
        if chars < 0:
            output = self._buffer + self.decode(self.stream.read(), self.errors)[0]
            self._buffer = ""
            return output
        while len(self._buffer) < chars:
            data = self.stream.read(size if size > 0 else 1)
            if not data:
                break
            self._buffer += self.decode(data, self.errors)[0]
        output, self._buffer = self._buffer[:chars], self._buffer[chars:]
        return output

    def readline(self, size=None, keepends=True):
        result = []
        while size is None or len(result) < size:
            char = self.read(1)
            if not char:
                break
            result.append(char)
            if char == "\n":
                break
        text = "".join(result)
        return text if keepends else text.rstrip("\r\n")

    def readlines(self, sizehint=None, keepends=True):
        return self.read().splitlines(keepends)

    def reset(self):
        self._buffer = ""

    def seek(self, offset, whence=0):
        result = self.stream.seek(offset, whence)
        self.reset()
        return result

    def __getattr__(self, name):
        return getattr(self.stream, name)

    def __iter__(self):
        return self

    def __next__(self):
        line = self.readline()
        if not line:
            raise StopIteration
        return line

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.stream.close()


class StreamWriter(Codec):
    def __init__(self, stream, errors="strict"):
        self.stream, self.errors = stream, errors

    def write(self, object):
        self.stream.write(self.encode(object, self.errors)[0])

    def writelines(self, lines):
        for line in lines:
            self.write(line)

    def reset(self):
        pass

    def seek(self, offset, whence=0):
        result = self.stream.seek(offset, whence)
        if offset == 0 and whence == 0:
            self.reset()
        return result

    def __getattr__(self, name):
        return getattr(self.stream, name)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.stream.close()


def _reader_factory(name):
    class Reader(StreamReader):
        def __init__(self, stream, errors="strict"):
            super().__init__(stream, errors)
            self._decoder = _IncrementalDecoder(name, errors) if name in _TEXT else None

        def decode(self, input, errors="strict"):
            return _decode(input, name, errors), len(input)

        def read(self, size=-1, chars=-1, firstline=False):
            if self._decoder is None:
                return self.decode(self.stream.read(size), self.errors)[0]
            if chars < 0:
                chars = size
            if chars < 0:
                result = self._buffer + self._decoder.decode(self.stream.read(), True)
                self._buffer = ""
                return result
            while len(self._buffer) < chars:
                data = self.stream.read(1)
                self._buffer += self._decoder.decode(data, not data)
                if not data:
                    break
            result, self._buffer = self._buffer[:chars], self._buffer[chars:]
            return result

        def reset(self):
            super().reset()
            if self._decoder is not None:
                self._decoder.reset()
    return Reader


def _writer_factory(name):
    class Writer(StreamWriter):
        def __init__(self, stream, errors="strict"):
            super().__init__(stream, errors)
            self._encoder = _IncrementalEncoder(name, errors) if name in _TEXT else None

        def encode(self, input, errors="strict"):
            return _encode(input, name, errors), len(input)

        def write(self, object):
            if self._encoder is None:
                return super().write(object)
            self.stream.write(self._encoder.encode(object))

        def reset(self):
            if self._encoder is not None:
                self._encoder.reset()
    return Writer


def getreader(encoding):
    return lookup(encoding).streamreader


def getwriter(encoding):
    return lookup(encoding).streamwriter


class StreamReaderWriter:
    def __init__(self, stream, Reader, Writer, errors="strict"):
        self.stream = stream
        self.reader = Reader(stream, errors)
        self.writer = Writer(stream, errors)
        self.errors = errors

    def read(self, size=-1):
        return self.reader.read(size)

    def readline(self, size=None, keepends=True):
        return self.reader.readline(size, keepends)

    def readlines(self, sizehint=None, keepends=True):
        return self.reader.readlines(sizehint, keepends)

    def write(self, data):
        return self.writer.write(data)

    def writelines(self, lines):
        return self.writer.writelines(lines)

    def reset(self):
        self.reader.reset()
        self.writer.reset()

    def seek(self, offset, whence=0):
        self.stream.seek(offset, whence)
        self.reset()

    def __getattr__(self, name):
        return getattr(self.stream, name)

    def __iter__(self):
        return iter(self.reader)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.stream.close()


class StreamRecoder(StreamReaderWriter):
    def __init__(self, stream, encode, decode, Reader, Writer, errors="strict"):
        super().__init__(stream, Reader, Writer, errors)
        self.encode, self.decode = encode, decode

    def read(self, size=-1):
        return self.encode(self.reader.read(size), self.errors)[0]

    def readline(self, size=None, keepends=True):
        return self.encode(self.reader.readline(size, keepends), self.errors)[0]

    def readlines(self, sizehint=None, keepends=True):
        return [self.encode(line, self.errors)[0] for line in self.reader.readlines(sizehint, keepends)]

    def write(self, data):
        self.writer.write(self.decode(data, self.errors)[0])

    def writelines(self, lines):
        for line in lines:
            self.write(line)


def EncodedFile(file, data_encoding, file_encoding=None, errors="strict"):
    file_encoding = file_encoding or data_encoding
    stream = StreamRecoder(file, getencoder(data_encoding), getdecoder(data_encoding),
                           getreader(file_encoding), getwriter(file_encoding), errors)
    stream.data_encoding = data_encoding
    stream.file_encoding = file_encoding
    return stream


def open(filename, mode="r", encoding=None, errors="strict", buffering=-1):
    from io import open as _open
    if encoding is None:
        return _open(filename, mode, buffering)
    stream = _open(filename, mode.replace("t", "").replace("b", "") + "b", buffering)
    try:
        result = StreamReaderWriter(stream, getreader(encoding), getwriter(encoding), errors)
        result.encoding = encoding
        return result
    except BaseException:
        stream.close()
        raise


def strict_errors(exception):
    raise exception


def ignore_errors(exception):
    return "", exception.end


def replace_errors(exception):
    if isinstance(exception, UnicodeEncodeError):
        return "?" * (exception.end - exception.start), exception.end
    return "\ufffd", exception.end


def xmlcharrefreplace_errors(exception):
    if not isinstance(exception, UnicodeEncodeError):
        raise TypeError("cannot handle this exception")
    return "".join("&#" + str(ord(c)) + ";" for c in exception.object[exception.start:exception.end]), exception.end


def backslashreplace_errors(exception):
    pieces = []
    for char in exception.object[exception.start:exception.end]:
        number = char if isinstance(char, int) else ord(char)
        pieces.append("\\x%02x" % number if number <= 255 else "\\u%04x" % number if number <= 65535 else "\\U%08x" % number)
    return "".join(pieces), exception.end


def namereplace_errors(exception):
    from unicodedata import name
    result = []
    for char in exception.object[exception.start:exception.end]:
        value = name(char, None)
        result.append("\\N{" + value + "}" if value else "\\u%04x" % ord(char))
    return "".join(result), exception.end


_errors = {"strict": strict_errors, "ignore": ignore_errors, "replace": replace_errors,
           "backslashreplace": backslashreplace_errors, "xmlcharrefreplace": xmlcharrefreplace_errors,
           "namereplace": namereplace_errors}


def register_error(name, error_handler):
    if not isinstance(name, str) or not callable(error_handler):
        raise TypeError("expected name and callable")
    _errors[name] = error_handler


def lookup_error(name):
    if name not in _errors:
        raise LookupError("unknown error handler name " + repr(name))
    return _errors[name]
