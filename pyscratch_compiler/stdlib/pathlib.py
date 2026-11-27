from fnmatch import fnmatchcase as _fnmatch
import posixpath as _posix
import ntpath as _nt

_SAFE_URI = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._~/"


def _path_quote(text):
    result = []
    hex_digits = "0123456789ABCDEF"
    for byte in text.encode("utf-8"):
        char = chr(byte) if byte < 128 else ""
        if char and char in _SAFE_URI:
            result.append(char)
        else:
            result.append("%" + hex_digits[byte // 16] + hex_digits[byte % 16])
    return "".join(result)


class PurePath:
    _windows = False

    def __init__(self, *pathsegments):
        implementation = _nt if self._windows else _posix
        path = implementation.join("", *pathsegments)
        if self._windows:
            path = path.replace("/", "\\")
        self._drive, root, tail = implementation.splitroot(path)
        if self._windows and self._drive.startswith("\\\\") and not root:
            root = "\\"
        self._root = root
        self._sep = implementation.sep
        self._components = tuple(part for part in tail.split(self._sep) if part and part != ".")

    @property
    def drive(self):
        return self._drive

    @property
    def root(self):
        return self._root

    @property
    def anchor(self):
        return self._drive + self._root

    @property
    def parts(self):
        return (self.anchor,) + self._components if self.anchor else self._components

    @property
    def name(self):
        return self._components[-1] if self._components else ""

    @property
    def suffix(self):
        p = self.name.rfind(".")
        return self.name[p:] if 0 < p < len(self.name) - 1 else ""

    @property
    def suffixes(self):
        name = self.name
        if name.endswith("."):
            return []
        return ["." + part for part in name.lstrip(".").split(".")[1:]]

    @property
    def stem(self):
        suffix = self.suffix
        return self.name[:-len(suffix)] if suffix else self.name

    @property
    def parent(self):
        if not self._components:
            return self
        return self._from_parts(self._components[:-1])

    @property
    def parents(self):
        return tuple(self._from_parts(self._components[:index]) for index in range(len(self._components) - 1, -1, -1))

    def with_segments(self, *pathsegments):
        return type(self)(*pathsegments)

    def _from_parts(self, components):
        return self.with_segments(self.anchor + self._sep.join(components))

    def __str__(self):
        return self.anchor + self._sep.join(self._components) or "."

    def __repr__(self):
        return ("PureWindowsPath(" if self._windows else "PurePosixPath(") + repr(self.as_posix()) + ")"

    def __fspath__(self):
        return str(self)

    def as_posix(self):
        path = str(self)
        return path.replace("\\", "/") if self._windows else path

    def __bytes__(self):
        return str(self).encode()

    def _equal_parts(self, case_sensitive=None):
        if case_sensitive is None:
            case_sensitive = not self._windows
        return self.parts if case_sensitive else tuple(item.lower() for item in self.parts)

    def __eq__(self, other):
        return isinstance(other, PurePath) and self._windows == other._windows and self._equal_parts() == other._equal_parts()

    def __lt__(self, other):
        if not isinstance(other, PurePath) or self._windows != other._windows:
            return NotImplemented
        return self._equal_parts() < other._equal_parts()

    def __le__(self, other):
        if not isinstance(other, PurePath) or self._windows != other._windows:
            return NotImplemented
        return self._equal_parts() <= other._equal_parts()

    def __gt__(self, other):
        if not isinstance(other, PurePath) or self._windows != other._windows:
            return NotImplemented
        return self._equal_parts() > other._equal_parts()

    def __ge__(self, other):
        if not isinstance(other, PurePath) or self._windows != other._windows:
            return NotImplemented
        return self._equal_parts() >= other._equal_parts()

    def joinpath(self, *pathsegments):
        return self.with_segments(str(self), *pathsegments)

    def __truediv__(self, part):
        return self.joinpath(part)

    def __rtruediv__(self, part):
        return self.with_segments(part, str(self))

    def with_name(self, name):
        if not self.name:
            raise ValueError("path has an empty name")
        replacement = self.with_segments(name)
        if replacement.anchor or len(replacement._components) != 1 or replacement.name != name:
            raise ValueError("invalid name")
        return self.parent / name

    def with_stem(self, stem):
        return self.with_name(stem + self.suffix)

    def with_suffix(self, suffix):
        if suffix and (not suffix.startswith(".") or suffix == "."):
            raise ValueError("invalid suffix")
        return self.with_name(self.stem + suffix)

    def is_absolute(self):
        return bool(self._root and (not self._windows or self._drive))

    def is_reserved(self):
        if not self._windows or self.anchor.startswith("\\\\"):
            return False
        name = self.name.partition(".")[0].partition(":")[0].rstrip(" ").upper()
        return name in ("CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$") or len(name) == 4 and name[:3] in ("COM", "LPT") and name[-1] in "123456789¹²³"

    def as_uri(self):
        if not self.is_absolute():
            raise ValueError("relative path has no URI")
        path = self.as_posix()
        if self._windows and path[1:2] == ":":
            return "file:///" + path[:2] + _path_quote(path[2:])
        if self._windows:
            return "file:" + _path_quote(path)
        return "file://" + _path_quote(path)

    def is_relative_to(self, other, *more):
        target = self.with_segments(other, *more)
        anchor, other_anchor = self.anchor, target.anchor
        if self._windows:
            anchor, other_anchor = anchor.lower(), other_anchor.lower()
        return anchor == other_anchor and self._equal_parts()[:len(target.parts)] == target._equal_parts()

    def relative_to(self, other, *more, walk_up=False):
        target = self.with_segments(other, *more)
        case_sensitive = not self._windows
        anchor = self.anchor if case_sensitive else self.anchor.lower()
        target_anchor = target.anchor if case_sensitive else target.anchor.lower()
        if anchor != target_anchor:
            raise ValueError("paths have different anchors")
        source_parts, target_parts = self._equal_parts(), target._equal_parts()
        index = 0
        while index < min(len(source_parts), len(target_parts)) and source_parts[index] == target_parts[index]:
            index += 1
        if index < len(target_parts) and not walk_up:
            raise ValueError("path is not within the supplied path")
        if ".." in target_parts[index:]:
            raise ValueError("cannot walk up through '..'")
        return self.with_segments(*([".."] * (len(target_parts) - index) + list(self.parts[index:])))

    def match(self, path_pattern, *, case_sensitive=None):
        pattern = self.with_segments(path_pattern)
        if not pattern.parts:
            raise ValueError("empty pattern")
        source, target = self._equal_parts(case_sensitive), pattern._equal_parts(case_sensitive)
        if pattern.anchor:
            if len(source) != len(target):
                return False
        elif len(source) < len(target):
            return False
        pairs = zip(source[-len(target):], target)
        return all(_fnmatch(value, glob) for value, glob in pairs)


class PurePosixPath(PurePath):
    pass


class PureWindowsPath(PurePath):
    _windows = True


class Path(PurePosixPath):
    def __repr__(self):
        return "PosixPath(" + repr(self.as_posix()) + ")"

    @classmethod
    def cwd(cls):
        from _vfs import getcwd
        return cls(getcwd())

    @classmethod
    def home(cls):
        return cls("/home/scratch")

    def absolute(self):
        return self.with_segments(_posix.abspath(self))

    def resolve(self, strict=False):
        return self.with_segments(_posix.realpath(self, strict=strict))

    def expanduser(self):
        result = _posix.expanduser(self)
        if result.startswith("~"):
            raise RuntimeError("Could not determine home directory")
        return self.with_segments(result)

    def stat(self, *, follow_symlinks=True):
        from _vfs import stat
        return stat(self, follow_symlinks=follow_symlinks)

    def lstat(self):
        return self.stat(follow_symlinks=False)

    def exists(self, *, follow_symlinks=True):
        return _posix.exists(self)

    def is_file(self):
        return _posix.isfile(self)

    def is_dir(self):
        return _posix.isdir(self)

    def is_mount(self):
        return _posix.ismount(self)

    def is_symlink(self):
        return _posix.islink(self)

    def is_junction(self):
        return False

    def is_block_device(self):
        from stat import S_ISBLK
        return self.exists() and S_ISBLK(self.stat().st_mode)

    def is_char_device(self):
        from stat import S_ISCHR
        return self.exists() and S_ISCHR(self.stat().st_mode)

    def is_socket(self):
        from stat import S_ISSOCK
        return self.exists() and S_ISSOCK(self.stat().st_mode)

    def is_fifo(self):
        from stat import S_ISFIFO
        return self.exists() and S_ISFIFO(self.stat().st_mode)

    def samefile(self, other_path):
        return _posix.samefile(self, other_path)

    def open(self, mode="r", buffering=-1, encoding=None, errors=None, newline=None):
        from _vfs import open as _open
        return _open(self, mode, buffering, encoding, errors, newline)

    def read_bytes(self):
        with self.open("rb") as stream:
            return stream.read()

    def read_text(self, encoding=None, errors=None):
        with self.open("r", encoding=encoding, errors=errors) as stream:
            return stream.read()

    def write_bytes(self, data):
        if not isinstance(data, bytes):
            raise TypeError("expected a bytes-like object")
        with self.open("wb") as stream:
            return stream.write(data)

    def write_text(self, data, encoding=None, errors=None, newline=None):
        if not isinstance(data, str):
            raise TypeError("data must be str")
        with self.open("w", encoding=encoding, errors=errors, newline=newline) as stream:
            return stream.write(data)

    def iterdir(self):
        from _vfs import listdir
        for name in listdir(self):
            yield self / name

    def mkdir(self, mode=0o777, parents=False, exist_ok=False):
        from _vfs import makedirs, mkdir
        if parents:
            makedirs(self, mode, exist_ok=exist_ok)
        else:
            try:
                mkdir(self, mode)
            except FileExistsError:
                if not exist_ok or not self.is_dir():
                    raise

    def rmdir(self):
        from _vfs import rmdir
        rmdir(self)

    def unlink(self, missing_ok=False):
        from _vfs import unlink
        try:
            unlink(self)
        except FileNotFoundError:
            if not missing_ok:
                raise

    def rename(self, target):
        from _vfs import rename
        rename(self, target)
        return self.with_segments(target)

    def replace(self, target):
        return self.rename(target)

    def chmod(self, mode, *, follow_symlinks=True):
        from _vfs import chmod
        chmod(self, mode, follow_symlinks=follow_symlinks)

    def lchmod(self, mode):
        self.chmod(mode, follow_symlinks=False)

    def touch(self, mode=0o666, exist_ok=True):
        from _vfs import utime, open_fd, close, O_CREAT, O_EXCL, O_WRONLY
        if exist_ok:
            try:
                utime(self)
                return
            except FileNotFoundError:
                pass
        flags = O_CREAT | O_WRONLY | (0 if exist_ok else O_EXCL)
        close(open_fd(self, flags, mode))

    def walk(self, top_down=True, on_error=None, follow_symlinks=False):
        from _vfs import walk
        for root, dirs, files in walk(self, top_down, on_error, follow_symlinks):
            if str(self) == ".":
                root = _posix.relpath(root, str(self.absolute()))
            elif not self.is_absolute():
                root = _posix.join(str(self), _posix.relpath(root, str(self.absolute())))
            yield self.with_segments(root), dirs, files

    def _glob(self, parts, case_sensitive):
        if not parts:
            if self.exists():
                yield self
            return
        part = parts[0]
        if part == "**":
            yield from self._glob(parts[1:], case_sensitive)
            if self.is_dir():
                for child in self.iterdir():
                    if child.is_dir():
                        yield from child._glob(parts, case_sensitive)
        elif self.is_dir():
            for child in self.iterdir():
                name = child.name
                if not case_sensitive:
                    name = name.lower()
                if _fnmatch(name, part if case_sensitive else part.lower()):
                    yield from child._glob(parts[1:], case_sensitive)

    def glob(self, pattern, *, case_sensitive=None):
        if not pattern:
            raise ValueError("Unacceptable pattern")
        if _posix.isabs(pattern):
            raise NotImplementedError("Non-relative patterns are unsupported")
        for candidate in self._glob([p for p in pattern.split("/") if p and p != "."], case_sensitive is not False):
            if not pattern.endswith("/") or candidate.is_dir():
                yield candidate

    def rglob(self, pattern, *, case_sensitive=None):
        return self.glob("**/" + pattern, case_sensitive=case_sensitive)

    def owner(self):
        raise NotImplementedError("Scratch has no host user database")

    def group(self):
        raise NotImplementedError("Scratch has no host group database")

    def readlink(self):
        raise OSError("not a symbolic link")

    def symlink_to(self, target, target_is_directory=False):
        raise NotImplementedError("virtual filesystem symbolic links are not implemented")

    def hardlink_to(self, target):
        raise NotImplementedError("virtual filesystem hard links are not implemented")


class PosixPath(Path):
    pass


class WindowsPath(PureWindowsPath):
    def __init__(self, *args):
        raise NotImplementedError("WindowsPath is unavailable on the virtual POSIX platform")
