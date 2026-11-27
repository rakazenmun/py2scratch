ST_MODE = 0

ST_INO = 1

ST_DEV = 2

ST_NLINK = 3

ST_UID = 4

ST_GID = 5

ST_SIZE = 6

ST_ATIME = 7

ST_MTIME = 8

ST_CTIME = 9

S_IFDIR = 16384

S_IFCHR = 8192

S_IFBLK = 24576

S_IFREG = 32768

S_IFIFO = 4096

S_IFLNK = 40960

S_IFSOCK = 49152

S_IFDOOR = 0

S_IFPORT = 0

S_IFWHT = 0

S_ISUID = 2048

S_ISGID = 1024

S_ENFMT = 1024

S_ISVTX = 512

S_IREAD = 256

S_IWRITE = 128

S_IEXEC = 64

S_IRWXU = 448

S_IRUSR = 256

S_IWUSR = 128

S_IXUSR = 64

S_IRWXG = 56

S_IRGRP = 32

S_IWGRP = 16

S_IXGRP = 8

S_IRWXO = 7

S_IROTH = 4

S_IWOTH = 2

S_IXOTH = 1

UF_NODUMP = 1

UF_IMMUTABLE = 2

UF_APPEND = 4

UF_OPAQUE = 8

UF_NOUNLINK = 16

UF_COMPRESSED = 32

UF_HIDDEN = 32768

SF_ARCHIVED = 65536

SF_IMMUTABLE = 131072

SF_APPEND = 262144

SF_NOUNLINK = 1048576

SF_SNAPSHOT = 2097152

FILE_ATTRIBUTE_ARCHIVE = 32

FILE_ATTRIBUTE_COMPRESSED = 2048

FILE_ATTRIBUTE_DEVICE = 64

FILE_ATTRIBUTE_DIRECTORY = 16

FILE_ATTRIBUTE_ENCRYPTED = 16384

FILE_ATTRIBUTE_HIDDEN = 2

FILE_ATTRIBUTE_INTEGRITY_STREAM = 32768

FILE_ATTRIBUTE_NORMAL = 128

FILE_ATTRIBUTE_NOT_CONTENT_INDEXED = 8192

FILE_ATTRIBUTE_NO_SCRUB_DATA = 131072

FILE_ATTRIBUTE_OFFLINE = 4096

FILE_ATTRIBUTE_READONLY = 1

FILE_ATTRIBUTE_REPARSE_POINT = 1024

FILE_ATTRIBUTE_SPARSE_FILE = 512

FILE_ATTRIBUTE_SYSTEM = 4

FILE_ATTRIBUTE_TEMPORARY = 256

FILE_ATTRIBUTE_VIRTUAL = 65536



def S_IMODE(mode):
    return mode & 0o7777

def S_IFMT(mode):
    return mode & 0o170000

def S_ISDIR(mode):
    return bool(S_IFDIR and S_IFMT(mode) == S_IFDIR)

def S_ISCHR(mode):
    return bool(S_IFCHR and S_IFMT(mode) == S_IFCHR)

def S_ISBLK(mode):
    return bool(S_IFBLK and S_IFMT(mode) == S_IFBLK)

def S_ISREG(mode):
    return bool(S_IFREG and S_IFMT(mode) == S_IFREG)

def S_ISFIFO(mode):
    return bool(S_IFFIFO and S_IFMT(mode) == S_IFFIFO)

def S_ISLNK(mode):
    return bool(S_IFLNK and S_IFMT(mode) == S_IFLNK)

def S_ISSOCK(mode):
    return bool(S_IFSOCK and S_IFMT(mode) == S_IFSOCK)

def S_ISDOOR(mode):
    return bool(S_IFDOOR and S_IFMT(mode) == S_IFDOOR)

def S_ISPORT(mode):
    return bool(S_IFPORT and S_IFMT(mode) == S_IFPORT)

def S_ISWHT(mode):
    return bool(S_IFWHT and S_IFMT(mode) == S_IFWHT)
def filemode(mode):
    kinds = {S_IFDIR: "d", S_IFLNK: "l", S_IFREG: "-", S_IFBLK: "b", S_IFCHR: "c", S_IFIFO: "p", S_IFSOCK: "s"}
    result = kinds.get(S_IFMT(mode), "?")
    for shift, special, lower, upper in ((6, S_ISUID, "s", "S"), (3, S_ISGID, "s", "S"), (0, S_ISVTX, "t", "T")):
        result += "r" if mode & (4 << shift) else "-"
        result += "w" if mode & (2 << shift) else "-"
        execute = bool(mode & (1 << shift))
        if mode & special:
            result += lower if execute else upper
        else:
            result += "x" if execute else "-"
    return result
