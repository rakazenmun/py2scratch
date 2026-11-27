import _errno
import posixpath as _path
import stat as _stat
from io import UnsupportedOperation as _UnsupportedOperation, IOBase as _IOBase
from collections import namedtuple as _namedtuple

O_RDONLY = 0
O_WRONLY = 1
O_RDWR = 2
O_ACCMODE = 3
O_CREAT = 64
O_EXCL = 128
O_TRUNC = 512
O_APPEND = 1024
O_BINARY = 0
O_CLOEXEC = 524288
SEEK_SET = 0
SEEK_CUR = 1
SEEK_END = 2
F_OK = 0
X_OK = 1
W_OK = 2
R_OK = 4

_cwd = "/"
_mask = 0o022
_next_inode = 1
_next_fd = 3
_entries = {}
_fds = {}


def _fail(kind, code, path):
    descriptions = {
        _errno.ENOENT: "No such file or directory", _errno.EEXIST: "File exists",
        _errno.ENOTDIR: "Not a directory", _errno.EISDIR: "Is a directory",
        _errno.ENOTEMPTY: "Directory not empty", _errno.EBADF: "Bad file descriptor",
        _errno.EINVAL: "Invalid argument", _errno.EBUSY: "Device or resource busy",
        _errno.EACCES: "Permission denied",
    }
    message = descriptions.get(code, "Virtual filesystem error")
    error = kind(code, message)
    error.errno = code
    error.strerror = message
    error.filename = path
    raise error


def fspath(path):
    if not isinstance(path, str):
        protocol = getattr(path, "__fspath__", None)
        if protocol is None:
            raise TypeError("expected a string or path-like object")
        path = protocol()
    if not isinstance(path, str):
        raise TypeError("virtual paths must be strings")
    if "\x00" in path:
        raise ValueError("embedded null character in path")
    return path


def absolute(path):
    path = fspath(path)
    if not path:
        _fail(FileNotFoundError, _errno.ENOENT, path)
    if not path.startswith("/"):
        path = _path.join(_cwd, path)
    return "/" + _path.normpath(path).lstrip("/")


class _Node:
    def __init__(self, kind, mode):
        global _next_inode
        self.kind = kind
        self.mode = mode & 0o7777
        self.data = b""
        self.ino = _next_inode
        _next_inode += 1
        self.atime = self.mtime = self.ctime = _clock()


_entries["/"] = _Node("dir", 0o755)
_entries["/tmp"] = _Node("dir", 0o777)
_entries["/home"] = _Node("dir", 0o755)
_entries["/home/scratch"] = _Node("dir", 0o755)


def _node(path):
    if path not in _entries:
        _fail(FileNotFoundError, _errno.ENOENT, path)
    return _entries[path]


def _directory(path):
    result = _node(path)
    if result.kind != "dir":
        _fail(NotADirectoryError, _errno.ENOTDIR, path)
    return result


def _parent(path):
    return _directory(_path.dirname(path) or "/")


def getcwd():
    return _cwd


def chdir(path):
    global _cwd
    target = absolute(path)
    _directory(target)
    _cwd = target


def umask(mask):
    global _mask
    previous = _mask
    _mask = mask & 0o777
    return previous


def mkdir(path, mode=0o777, *, dir_fd=None):
    target = absolute(path)
    if target in _entries:
        _fail(FileExistsError, _errno.EEXIST, target)
    parent = _parent(target)
    _entries[target] = _Node("dir", mode & ~_mask)
    parent.mtime = _clock()


def makedirs(name, mode=0o777, exist_ok=False):
    target = absolute(name)
    if target in _entries:
        if exist_ok and _entries[target].kind == "dir":
            return
        _fail(FileExistsError, _errno.EEXIST, target)
    parent = _path.dirname(target)
    if parent not in _entries:
        makedirs(parent, exist_ok=True)
    mkdir(target, mode)


def _children(path):
    prefix = "/" if path == "/" else path + "/"
    return [key[len(prefix):] for key in _entries if key.startswith(prefix)
            and key != path and "/" not in key[len(prefix):] and key[len(prefix):]]


def listdir(path="."):
    if isinstance(path, int):
        path = _descriptor(path).name
    target = absolute(path)
    _directory(target)
    return _children(target)


def rmdir(path, *, dir_fd=None):
    target = absolute(path)
    _directory(target)
    if target == "/" or target == _cwd or _cwd.startswith(target + "/"):
        _fail(OSError, _errno.EBUSY, target)
    if _children(target):
        _fail(OSError, _errno.ENOTEMPTY, target)
    del _entries[target]
    _parent(target).mtime = _clock()


def removedirs(name):
    target = absolute(name)
    rmdir(target)
    parent = _path.dirname(target)
    while parent != "/":
        try:
            rmdir(parent)
        except OSError:
            return
        parent = _path.dirname(parent)


def unlink(path, *, dir_fd=None):
    target = absolute(path)
    entry = _node(target)
    if entry.kind == "dir":
        _fail(IsADirectoryError, _errno.EISDIR, target)
    del _entries[target]
    _parent(target).mtime = _clock()


remove = unlink


def rename(src, dst, *, src_dir_fd=None, dst_dir_fd=None):
    global _cwd
    source, target = absolute(src), absolute(dst)
    entry = _node(source)
    if source == target:
        return
    if source == "/" or target.startswith(source + "/"):
        _fail(OSError, _errno.EINVAL, target)
    _parent(target)
    if target in _entries:
        existing = _entries[target]
        if entry.kind != existing.kind:
            _fail(IsADirectoryError if existing.kind == "dir" else NotADirectoryError,
                  _errno.EISDIR if existing.kind == "dir" else _errno.ENOTDIR, target)
        if existing.kind == "dir" and _children(target):
            _fail(OSError, _errno.ENOTEMPTY, target)
        del _entries[target]
    keys = [key for key in _entries if key == source or key.startswith(source + "/")]
    moving = {target + key[len(source):]: _entries[key] for key in keys}
    for key in keys:
        del _entries[key]
    _entries.update(moving)
    if _cwd == source or _cwd.startswith(source + "/"):
        _cwd = target + _cwd[len(source):]
    for state in _fds.values():
        if state.name == source or state.name.startswith(source + "/"):
            state.name = target + state.name[len(source):]
    entry.ctime = _clock()
    _parent(source).mtime = _clock()
    _parent(target).mtime = _clock()


replace = rename

_stat_result = _namedtuple("stat_result", "st_mode st_ino st_dev st_nlink st_uid st_gid st_size st_atime st_mtime st_ctime", module="os")
def _atime_ns(self):
    return int(self.st_atime * 1000000000)
def _mtime_ns(self):
    return int(self.st_mtime * 1000000000)
def _ctime_ns(self):
    return int(self.st_ctime * 1000000000)
_stat_result.st_atime_ns = property(_atime_ns)
_stat_result.st_mtime_ns = property(_mtime_ns)
_stat_result.st_ctime_ns = property(_ctime_ns)


def stat_result(sequence):
    return _stat_result(*sequence)


def _stat_node(node):
    mode = (_stat.S_IFDIR if node.kind == "dir" else _stat.S_IFREG) | node.mode
    return _stat_result(mode, node.ino, 1, 1, 0, 0, len(node.data), node.atime, node.mtime, node.ctime)


def stat(path, *, dir_fd=None, follow_symlinks=True):
    if isinstance(path, int):
        return _stat_node(_descriptor(path).node)
    return _stat_node(_node(absolute(path)))


lstat = stat


def fstat(fd):
    return _stat_node(_descriptor(fd).node)


def chmod(path, mode, *, dir_fd=None, follow_symlinks=True):
    entry = _descriptor(path).node if isinstance(path, int) else _node(absolute(path))
    entry.mode = mode & 0o7777
    entry.ctime = _clock()


def utime(path, times=None, *, ns=None, dir_fd=None, follow_symlinks=True):
    entry = _descriptor(path).node if isinstance(path, int) else _node(absolute(path))
    if times is not None and ns is not None:
        raise ValueError("specify times or ns")
    if ns is not None:
        times = (ns[0] / 1000000000, ns[1] / 1000000000)
    if times is None:
        times = (_clock(), _clock())
    entry.atime, entry.mtime = times
    entry.ctime = _clock()


def access(path, mode, *, dir_fd=None, effective_ids=False, follow_symlinks=True):
    try:
        entry = _node(absolute(path))
    except OSError:
        return False
    return mode == F_OK or ((entry.mode >> 6) & mode) == mode


class _Descriptor:
    def __init__(self, name, node, readable, writable, append):
        global _next_fd
        self.name = name
        self.node = node
        self.readable = readable
        self.writable = writable
        self.append = append
        self.position = len(node.data) if append else 0
        self.closed = False
        self.fd = _next_fd
        _next_fd += 1
        _fds[self.fd] = self


def _descriptor(fd):
    if fd not in _fds:
        _fail(OSError, _errno.EBADF, fd)
    return _fds[fd]


def _open_path(name, readable, writable, append, create, truncate, exclusive, mode):
    path = absolute(name)
    if path in _entries:
        node = _entries[path]
        if exclusive and create:
            _fail(FileExistsError, _errno.EEXIST, path)
        if node.kind == "dir":
            _fail(IsADirectoryError, _errno.EISDIR, path)
    else:
        if not create:
            _fail(FileNotFoundError, _errno.ENOENT, path)
        parent = _parent(path)
        node = _Node("file", mode & ~_mask)
        _entries[path] = node
        parent.mtime = _clock()
    if truncate:
        node.data = b""
        node.mtime = _clock()
    return _Descriptor(path, node, readable, writable, append)


def open_fd(path, flags, mode=0o777, *, dir_fd=None):
    access_mode = flags & O_ACCMODE
    if access_mode not in (O_RDONLY, O_WRONLY, O_RDWR):
        _fail(OSError, _errno.EINVAL, path)
    supported = O_ACCMODE | O_CREAT | O_EXCL | O_TRUNC | O_APPEND | O_CLOEXEC
    if flags & ~supported:
        raise NotImplementedError("unsupported virtual descriptor flags")
    return _open_path(path, access_mode != O_WRONLY, access_mode != O_RDONLY, bool(flags & O_APPEND),
                      bool(flags & O_CREAT), bool(flags & O_TRUNC), bool(flags & O_EXCL), mode).fd


def close(fd):
    state = _descriptor(fd)
    state.closed = True
    del _fds[fd]


def _read_bytes(state, size, line=False):
    if not state.readable:
        _fail(OSError, _errno.EBADF, state.fd)
    data, start = state.node.data, state.position
    if start >= len(data):
        return b""
    end = len(data) if size < 0 else min(len(data), start + size)
    if line:
        for index in range(start, end):
            if data[index] == 10:
                end = index + 1
                break
    state.position = end
    state.node.atime = _clock()
    return data[start:end]


def _write_bytes(state, data):
    if not state.writable:
        _fail(OSError, _errno.EBADF, state.fd)
    if not isinstance(data, bytes):
        raise TypeError("write requires bytes")
    if not data:
        return 0
    previous = state.node.data
    start = len(previous) if state.append else state.position
    if start > len(previous):
        previous += bytes(start - len(previous))
    end = start + len(data)
    state.node.data = previous[:start] + data + previous[end:]
    state.position = end
    state.node.mtime = state.node.ctime = _clock()
    return len(data)


def read(fd, n):
    if n < 0:
        _fail(OSError, _errno.EINVAL, fd)
    return _read_bytes(_descriptor(fd), n)


def write(fd, data):
    return _write_bytes(_descriptor(fd), data)


def _seek(state, offset, whence):
    if whence == SEEK_SET:
        position = offset
    elif whence == SEEK_CUR:
        position = state.position + offset
    elif whence == SEEK_END:
        position = len(state.node.data) + offset
    else:
        raise ValueError("invalid seek origin")
    if position < 0:
        raise ValueError("negative seek position")
    state.position = position
    return position


def lseek(fd, offset, how):
    return _seek(_descriptor(fd), offset, how)


def _truncate(state, size):
    if not state.writable:
        _fail(OSError, _errno.EBADF, state.fd)
    if size < 0:
        raise ValueError("negative file size")
    data = state.node.data
    state.node.data = data[:size] if size <= len(data) else data + bytes(size - len(data))
    state.node.mtime = state.node.ctime = _clock()
    return size


def ftruncate(fd, length):
    _truncate(_descriptor(fd), length)


def truncate(path, length):
    if isinstance(path, int):
        ftruncate(path, length)
    else:
        with open(path, "r+b") as stream:
            stream.truncate(length)


def _parse_mode(mode):
    if not isinstance(mode, str) or any(char not in "rwax+bt" for char in mode):
        raise ValueError("invalid file mode")
    bases = [char for char in mode if char in "rwax"]
    if len(bases) != 1 or len(set(mode)) != len(mode) or "b" in mode and "t" in mode:
        raise ValueError("invalid file mode")
    base = bases[0]
    return base, "b" in mode, base == "r" or "+" in mode, base != "r" or "+" in mode


class VirtualFile(_IOBase):
    def __init__(self, state, name, mode, binary, readable, writable, encoding, errors, newline, closefd):
        self._state = state
        self.name = name
        self.mode = mode
        self._binary = binary
        self._readable = readable
        self._writable = writable
        self.encoding = None if binary else encoding or "utf-8"
        self.errors = None if binary else errors or "strict"
        self._newline = newline
        self._closefd = closefd
        self._closed = False

    @property
    def closed(self):
        return self._closed or self._state.closed

    def _check(self):
        if self.closed:
            raise ValueError("I/O operation on closed file")

    def readable(self):
        self._check()
        return self._readable

    def writable(self):
        self._check()
        return self._writable

    def seekable(self):
        self._check()
        return True

    def fileno(self):
        self._check()
        return self._state.fd

    def isatty(self):
        self._check()
        return False

    def flush(self):
        self._check()

    def close(self):
        if not self._closed:
            self._closed = True
            if self._closefd and not self._state.closed:
                close(self._state.fd)

    def tell(self):
        self._check()
        return self._state.position

    def seek(self, offset, whence=0):
        self._check()
        if not self._binary and whence != SEEK_SET and offset != 0:
            raise _UnsupportedOperation("nonzero relative seek in text mode")
        return _seek(self._state, offset, whence)

    def _read_text(self, size, line):
        state = self._state
        data = state.node.data
        start = state.position
        if start >= len(data) or size == 0:
            return ""
        raw = data[start:].decode(self.encoding, self.errors)
        cursor, length = 0, 0
        pieces = []
        while cursor < len(raw) and (size < 0 or length < size):
            char = raw[cursor]
            cursor += 1
            if self._newline is None and char == "\r":
                if cursor < len(raw) and raw[cursor] == "\n":
                    cursor += 1
                char = "\n"
            elif self._newline == "" and char == "\r" and cursor < len(raw) and raw[cursor] == "\n":
                if size < 0 or length + 2 <= size:
                    char += "\n"
                    cursor += 1
            pieces.append(char)
            length += len(char)
            if line:
                if self._newline in (None, "") and (char.endswith("\n") or char.endswith("\r")):
                    break
                if self._newline and ("".join(pieces[-2:])).endswith(self._newline):
                    break
        state.position = len(data) if cursor == len(raw) else start + len(raw[:cursor].encode(self.encoding, self.errors))
        state.node.atime = _clock()
        return "".join(pieces)

    def read(self, size=-1):
        self._check()
        if not self._readable:
            raise _UnsupportedOperation("not readable")
        size = -1 if size is None else size
        return _read_bytes(self._state, size) if self._binary else self._read_text(size, False)

    def readline(self, size=-1):
        self._check()
        if not self._readable:
            raise _UnsupportedOperation("not readable")
        return _read_bytes(self._state, size, True) if self._binary else self._read_text(size, True)

    def readlines(self, hint=-1):
        result = []
        length = 0
        for line in self:
            result.append(line)
            length += len(line)
            if hint > 0 and length > hint:
                break
        return result

    def __iter__(self):
        self._check()
        return self

    def __next__(self):
        line = self.readline()
        if not line:
            raise StopIteration
        return line

    def write(self, value):
        self._check()
        if not self._writable:
            raise _UnsupportedOperation("not writable")
        if self._binary:
            return _write_bytes(self._state, value)
        if not isinstance(value, str):
            raise TypeError("text file write requires str")
        data = value.replace("\n", self._newline) if self._newline in ("\r", "\r\n") else value
        _write_bytes(self._state, data.encode(self.encoding, self.errors))
        return len(value)

    def writelines(self, lines):
        for line in lines:
            self.write(line)

    def truncate(self, size=None):
        self._check()
        if not self._writable:
            raise _UnsupportedOperation("not writable")
        return _truncate(self._state, self.tell() if size is None else size)

    def __enter__(self):
        self._check()
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()


def open(file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
    base, binary, readable, writable = _parse_mode(mode)
    if binary and (encoding is not None or errors is not None or newline is not None):
        raise ValueError("binary mode does not take encoding or newline")
    if not binary and buffering == 0:
        raise ValueError("unbuffered text I/O is unavailable")
    if newline not in (None, "", "\n", "\r", "\r\n"):
        raise ValueError("illegal newline")
    if not binary and encoding is not None:
        normalized = encoding.lower().replace("_", "-")
        if normalized not in ("utf-8", "utf8", "ascii", "latin-1", "latin1", "iso-8859-1"):
            raise NotImplementedError("virtual text files support UTF-8, ASCII and Latin-1")
    if isinstance(file, int):
        state = _descriptor(file)
    else:
        file = fspath(file)
        if not closefd:
            raise ValueError("closefd=False requires a descriptor")
        if opener is None:
            state = _open_path(file, readable, writable, base == "a", base != "r", base == "w", base == "x", 0o666)
        else:
            flags = O_RDWR if readable and writable else O_RDONLY if readable else O_WRONLY
            if base != "r":
                flags |= O_CREAT
            if base == "w":
                flags |= O_TRUNC
            elif base == "a":
                flags |= O_APPEND
            elif base == "x":
                flags |= O_EXCL
            state = _descriptor(opener(file, flags))
    if readable and not state.readable or writable and not state.writable:
        _fail(OSError, _errno.EBADF, state.fd)
    return VirtualFile(state, file, mode, binary, readable, writable, encoding, errors, newline, closefd)


def fdopen(fd, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True):
    return open(fd, mode, buffering, encoding, errors, newline, closefd)


class DirEntry:
    def __init__(self, directory, name):
        self.name = name
        self.path = _path.join(directory, name)

    def __fspath__(self):
        return self.path

    def inode(self):
        return stat(self.path).st_ino

    def stat(self, *, follow_symlinks=True):
        return stat(self.path)

    def is_dir(self, *, follow_symlinks=True):
        return _stat.S_ISDIR(self.stat().st_mode)

    def is_file(self, *, follow_symlinks=True):
        return _stat.S_ISREG(self.stat().st_mode)

    def is_symlink(self):
        return False


class _Scandir:
    def __init__(self, path):
        self._path = fspath(path)
        self._names = iter(listdir(path))
        self._closed = False

    def __iter__(self):
        return self

    def __next__(self):
        if self._closed:
            raise StopIteration
        return DirEntry(self._path, next(self._names))

    def close(self):
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()


def scandir(path="."):
    return _Scandir(path)


def walk(top, topdown=True, onerror=None, followlinks=False):
    root = fspath(top)
    try:
        entries = list(scandir(root))
    except OSError as error:
        if onerror is not None:
            onerror(error)
        return
    dirs = [entry.name for entry in entries if entry.is_dir()]
    files = [entry.name for entry in entries if entry.is_file()]
    if topdown:
        yield root, dirs, files
    for name in dirs:
        yield from walk(_path.join(root, name), topdown, onerror, followlinks)
    if not topdown:
        yield root, dirs, files


def _seed_files(files):
    for name, data in files:
        path = absolute(name)
        parent = _path.dirname(path)
        if parent not in _entries:
            makedirs(parent, exist_ok=True)
        with open(path, "wb") as stream:
            stream.write(data)
