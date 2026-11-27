import stat as _stat
from _vfs import stat as _metadata
from posixpath import commonprefix


def exists(path):
    try:
        _metadata(path)
    except (OSError, ValueError):
        return False
    return True


lexists = exists


def isfile(path):
    try:
        return _stat.S_ISREG(_metadata(path).st_mode)
    except (OSError, ValueError):
        return False


def isdir(path):
    try:
        return _stat.S_ISDIR(_metadata(path).st_mode)
    except (OSError, ValueError):
        return False


def getsize(filename):
    return _metadata(filename).st_size


def getmtime(filename):
    return _metadata(filename).st_mtime


def getatime(filename):
    return _metadata(filename).st_atime


def getctime(filename):
    return _metadata(filename).st_ctime


def samestat(s1, s2):
    return s1.st_ino == s2.st_ino and s1.st_dev == s2.st_dev


def samefile(f1, f2):
    return samestat(_metadata(f1), _metadata(f2))


def sameopenfile(fd1, fd2):
    return samefile(fd1, fd2)
