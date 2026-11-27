from zlib import _gzip_compress, _gzip_decompress, error as _error


class BadGzipFile(OSError):
    pass


def compress(data, compresslevel=9, *, mtime=None):
    if mtime is None:
        from time import time
        mtime = int(time())
    return _gzip_compress(bytes(data), compresslevel, mtime)


def decompress(data):
    try:
        return _gzip_decompress(bytes(data))
    except _error as exc:
        raise BadGzipFile(str(exc))


from io import BufferedIOBase as _BufferedIOBase, BytesIO as _BytesIO, UnsupportedOperation as _UnsupportedOperation

READ = 1
WRITE = 2


class GzipFile(_BufferedIOBase):
    def __init__(self, filename=None, mode=None, compresslevel=9, fileobj=None, mtime=None):
        if mode is None:
            mode = getattr(fileobj, "mode", "rb") if fileobj is not None else "rb"
        if "t" in mode or "U" in mode:
            raise ValueError("Invalid mode")
        self.name = str(filename) if filename is not None else getattr(fileobj, "name", "")
        self.mode = READ if mode.startswith("r") else WRITE if mode and mode[0] in "wax" else None
        if self.mode is None:
            raise ValueError("Invalid mode")
        self.myfileobj = None
        if fileobj is None:
            from io import open as _open
            self.myfileobj = fileobj = _open(filename, mode if "b" in mode else mode + "b")
        self.fileobj = fileobj
        self._data = None
        self._position = 0
        self.mtime = mtime
        self._level = compresslevel
        if self.mode == WRITE:
            from time import time
            from zlib import compressobj
            from struct import pack
            if mtime is None:
                mtime = int(time())
            self._compressor = compressobj(compresslevel, wbits=-15)
            self._checksum = 0
            base = self.name.replace("\\", "/").rsplit("/", 1)[-1]
            if base.endswith(".gz"):
                base = base[:-3]
            try:
                encoded_name = base.encode("latin-1")
            except UnicodeError:
                encoded_name = b""
            self.fileobj.write(b"\x1f\x8b\x08" + bytes([8 if encoded_name else 0]) + pack("<I", int(mtime)) + bytes([2 if compresslevel == 9 else 4 if compresslevel == 1 else 0, 255]))
            if encoded_name:
                self.fileobj.write(encoded_name + b"\x00")

    @property
    def closed(self):
        return self.fileobj is None

    def _readable_check(self):
        self._check_closed()
        if self.mode != READ:
            raise _UnsupportedOperation("read")
        if self._data is None:
            from struct import unpack
            compressed = self.fileobj.read()
            if len(compressed) >= 10:
                self.mtime = unpack("<I", compressed[4:8])[0]
            self._data = _BytesIO(decompress(compressed))

    def readable(self):
        return self.mode == READ

    def writable(self):
        return self.mode == WRITE

    def seekable(self):
        return True

    def fileno(self):
        return self.fileobj.fileno()

    def read(self, size=-1):
        self._readable_check()
        return self._data.read(size)

    def read1(self, size=-1):
        return self.read(size)

    def readline(self, size=-1):
        self._readable_check()
        return self._data.readline(size)

    def peek(self, n=1):
        self._readable_check()
        position = self._data.tell()
        result = self._data.read(max(n, 8192))
        self._data.seek(position)
        return result

    def write(self, data):
        self._check_closed()
        if self.mode != WRITE:
            raise _UnsupportedOperation("write")
        from binascii import crc32
        data = bytes(data)
        self._checksum = crc32(data, self._checksum)
        self._position += len(data)
        self.fileobj.write(self._compressor.compress(data))
        return len(data)

    def tell(self):
        self._check_closed()
        if self.mode == READ:
            return self._data.tell() if self._data is not None else 0
        return self._position

    def seek(self, offset, whence=0):
        self._check_closed()
        if self.mode == READ:
            self._readable_check()
            return self._data.seek(offset, whence)
        if whence == 1:
            offset += self._position
        elif whence != 0:
            raise ValueError("seek from end unsupported in write mode")
        if offset < self._position:
            raise OSError("negative seek in write mode")
        self.write(bytes(offset - self._position))
        return self._position

    def rewind(self):
        if self.mode != READ:
            raise OSError("rewind in write mode")
        self.seek(0)

    def flush(self, zlib_mode=2):
        self._check_closed()
        if self.mode == WRITE:
            self.fileobj.write(self._compressor.flush(zlib_mode))
        self.fileobj.flush()

    def close(self):
        if not self.closed:
            stream = self.fileobj
            if self.mode == WRITE:
                from struct import pack
                stream.write(self._compressor.flush())
                stream.write(pack("<II", self._checksum, self._position & 0xffffffff))
            self.fileobj = None
            if self.myfileobj is not None:
                self.myfileobj.close()
                self.myfileobj = None


def open(filename, mode="rb", compresslevel=9, encoding=None, errors=None, newline=None):
    text = "t" in mode
    if text and "b" in mode:
        raise ValueError("Invalid mode")
    if not text and any(value is not None for value in (encoding, errors, newline)):
        raise ValueError("encoding errors and newline only supported in text mode")
    mode = mode.replace("t", "")
    if hasattr(filename, "read") or hasattr(filename, "write"):
        stream = GzipFile(None, mode, compresslevel, filename)
    else:
        stream = GzipFile(filename, mode, compresslevel)
    if text:
        from io import TextIOWrapper
        return TextIOWrapper(stream, encoding, errors, newline)
    return stream
