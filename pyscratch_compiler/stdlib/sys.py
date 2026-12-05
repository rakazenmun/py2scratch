maxsize = 9223372036854775807


class _BufferedInput:
    def read(self, size=-1, /):
        return _read_bytes(size)

    def readline(self, size=-1, /):
        return _read_bytes_line(size)

    def __iter__(self):
        while True:
            line = self.readline()
            if not line:
                return
            yield line


class _TextInput:
    def __init__(self):
        self.buffer = _BufferedInput()

    def read(self, size=-1, /):
        return _read_text(size)

    def readline(self, size=-1, /):
        return _read_line(size)

    def readlines(self, hint=-1, /):
        lines = []
        total = 0
        for line in self:
            lines.append(line)
            total += len(line)
            if hint > 0 and total > hint:
                break
        return lines

    def __iter__(self):
        while True:
            line = self.readline()
            if not line:
                return
            yield line


class _TextOutput:
    def write(self, text, /):
        if not isinstance(text, str):
            raise TypeError("write expects a string")
        _raw_print(text, end="")
        return len(text)

    def writelines(self, lines, /):
        for line in lines:
            self.write(line)

    def flush(self):
        pass


stdin = _TextInput()
stdout = _TextOutput()



__stdin__, __stdout__ = stdin, stdout
stderr = __stderr__ = _TextOutput()
stdin.encoding = stdout.encoding = stderr.encoding = "utf-8"
stdin.errors = stdout.errors = stderr.errors = "strict"


def _stream_isatty():
    return False


def _stream_flush():
    pass


stdin.isatty = stdout.isatty = stderr.isatty = _stream_isatty
stdin.flush = _stream_flush
maxunicode = 0x10ffff
byteorder = "little"
platform = "scratch"
version = "3.12.0 (PyScratch portable runtime)"
hexversion = 0x030c00f0
api_version = 0
executable = ""
prefix = exec_prefix = base_prefix = base_exec_prefix = "/"
platlibdir = "lib"
argv = ["main.py"]
orig_argv = list(argv)
path = []
meta_path = []
path_hooks = []
path_importer_cache = {}
abiflags = ""
warnoptions = []
_xoptions = {}
dont_write_bytecode = True
pycache_prefix = None


class _VersionInfo:
    major = 3
    minor = 12
    micro = 0
    releaselevel = "final"
    serial = 0

    def __iter__(self):
        return iter((self.major, self.minor, self.micro, self.releaselevel, self.serial))

    def __getitem__(self, index):
        return tuple(self)[index]

    def __len__(self):
        return 5

    def __eq__(self, other):
        return tuple(self) == other

    def __lt__(self, other):
        return tuple(self) < other

    def __le__(self, other):
        return tuple(self) <= other

    def __ge__(self, other):
        return tuple(self) >= other

    def __gt__(self, other):
        return tuple(self) > other


version_info = _VersionInfo()


class _Implementation:
    name = "pyscratch"
    version = version_info
    hexversion = 0x030c00f0
    cache_tag = None


implementation = _Implementation()


class _FloatInfo:
    max = 1.7976931348623157e308
    max_exp = 1024
    max_10_exp = 308
    min = 2.2250738585072014e-308
    min_exp = -1021
    min_10_exp = -307
    dig = 15
    mant_dig = 53
    epsilon = 2.220446049250313e-16
    radix = 2
    rounds = 1

    def __iter__(self):
        return iter((self.max, self.max_exp, self.max_10_exp, self.min, self.min_exp,
                     self.min_10_exp, self.dig, self.mant_dig, self.epsilon, self.radix, self.rounds))

    def __getitem__(self, index):
        return tuple(self)[index]

    def __len__(self):
        return 11


float_info = _FloatInfo()
float_repr_style = "short"


class _Modules:
    def __getitem__(self, name):
        return _loaded_modules()[name]

    def __iter__(self):
        return iter(_loaded_modules())

    def __len__(self):
        return len(_loaded_modules())

    def __contains__(self, name):
        return name in _loaded_modules()

    def keys(self):
        return _loaded_modules().keys()

    def values(self):
        return _loaded_modules().values()

    def items(self):
        return _loaded_modules().items()

    def get(self, key, default=None):
        return _loaded_modules().get(key, default)

    def copy(self):
        return _loaded_modules()


modules = _Modules()


def getdefaultencoding():
    return "utf-8"


def getfilesystemencoding():
    return "utf-8"


def getfilesystemencodeerrors():
    return "surrogateescape"


def exception():
    return _current_exception()


def exc_info():
    error = exception()
    return (None, None, None) if error is None else (type(error), error, error.__traceback__)


_interned = {}


def intern(string, /):
    if not isinstance(string, str):
        raise TypeError("intern() argument must be str")
    return _interned.setdefault(string, string)


def gettrace():
    return None


def getprofile():
    return None


def is_finalizing():
    return False


def get_int_max_str_digits():
    return 0


def set_int_max_str_digits(maxdigits):
    if maxdigits != 0:
        raise NotImplementedError("the portable integer conversion does not use CPython's digit limit")


def displayhook(value):
    if value is not None:
        stdout.write(repr(value) + "\n")


def excepthook(typ, value, traceback):
    stderr.write(typ.__name__ + ": " + str(value) + "\n")


__displayhook__, __excepthook__ = displayhook, excepthook
