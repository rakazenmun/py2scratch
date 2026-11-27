sep = "/"
altsep = None
pathsep = ":"
curdir = "."
pardir = ".."
extsep = "."
defpath = "/bin:/usr/bin"
devnull = "/dev/null"
ALLOW_MISSING = object()
supports_unicode_filenames = False


def _path(value):
    if not isinstance(value, str):
        protocol = getattr(value, "__fspath__", None)
        value = protocol() if protocol is not None else value
    if not isinstance(value, str):
        raise TypeError("paths must be strings")
    return value


def isabs(s):
    return _path(s).startswith("/")


def normcase(s):
    return _path(s)


def join(a, /, *paths):
    result = _path(a)
    for path in paths:
        path = _path(path)
        if not result or path.startswith("/"):
            result = path
        else:
            result += ("" if result.endswith("/") else "/") + path
    return result


def split(p):
    p = _path(p)
    boundary = p.rfind("/") + 1
    head, tail = p[:boundary], p[boundary:]
    if head.strip("/"):
        head = head.rstrip("/")
    return head, tail


def basename(p):
    return split(p)[1]


def dirname(p):
    return split(p)[0]


def splitdrive(p):
    return "", _path(p)


def splitroot(p):
    p = _path(p)
    if not p.startswith("/"):
        return "", "", p
    if p.startswith("//") and not p.startswith("///"):
        return "", "//", p[2:]
    return "", "/", p[1:]


def _split_extension(path, slash):
    boundary = path.rfind(slash)
    dot = path.rfind(".")
    if dot > boundary and path[boundary + 1:dot].strip("."):
        return path[:dot], path[dot:]
    return path, ""


def splitext(p):
    return _split_extension(_path(p), "/")


def normpath(path):
    _, root, rest = splitroot(path)
    parts = []
    for part in rest.split("/"):
        if not part or part == ".":
            continue
        if part == "..":
            if parts and parts[-1] != "..":
                parts.pop()
            elif not root:
                parts.append(part)
        else:
            parts.append(part)
    return root + "/".join(parts) or "."


def _common_parts(paths, folded):
    common = []
    for index, part in enumerate(folded[0]):
        if not all(index < len(p) and p[index] == part for p in folded):
            break
        common.append(paths[0][index])
    return common


def commonpath(paths):
    paths = [_path(p) for p in paths]
    if not paths:
        raise ValueError("commonpath requires paths")
    absolute = paths[0].startswith("/")
    if any(p.startswith("/") != absolute for p in paths):
        raise ValueError("cannot mix absolute and relative paths")
    parts = [[item for item in p.split("/") if item and item != "."] for p in paths]
    return ("/" if absolute else "") + "/".join(_common_parts(parts, parts))


def commonprefix(m):
    values = list(m)
    if not values:
        return ""
    left, right = min(values), max(values)
    index = 0
    while index < len(left) and left[index] == right[index]:
        index += 1
    return left[:index]


def relpath(path, start="."):
    path = _path(path)
    start = _path(start if start is not None else ".")
    if not path:
        raise ValueError("no path specified")
    if isabs(path) != isabs(start):
        raise ValueError("relative and absolute paths require a real working directory")
    if not isabs(path):
        depth = 1 + path.count("..") + start.count("..")
        components = ["<cwd" + str(index) + ">" for index in range(depth)]
        prefix = "/" + "/".join(components)
        path, start = join(prefix, path), join(prefix, start)
    dest = [part for part in normpath(path).split("/") if part]
    origin = [part for part in normpath(start).split("/") if part]
    common = len(_common_parts([dest, origin], [dest, origin]))
    return "/".join([".."] * (len(origin) - common) + dest[common:]) or "."


def abspath(path):
    from _vfs import getcwd
    path = _path(path)
    return normpath(join(getcwd(), path)) if not isabs(path) else normpath(path)


def realpath(filename, *, strict=False):
    path = abspath(filename)
    if strict:
        from _vfs import stat
        try:
            stat(path)
        except FileNotFoundError:
            if strict is not ALLOW_MISSING:
                raise
    return path


def expanduser(path):
    path = _path(path)
    if path == "~" or path.startswith("~/"):
        return "/home/scratch" + path[1:]
    return path


def expandvars(path):
    # Scratch has no inherited environment.
    return _path(path)


def exists(path):
    from _genericpath import exists
    return exists(path)


lexists = exists


def isfile(path):
    from _genericpath import isfile
    return isfile(path)


def isdir(path):
    from _genericpath import isdir
    return isdir(path)


def islink(path):
    _path(path)
    return False


def isjunction(path):
    _path(path)
    return False


def ismount(path):
    return exists(path) and abspath(path) == "/"


def getsize(filename):
    from _genericpath import getsize
    return getsize(filename)


def getmtime(filename):
    from _genericpath import getmtime
    return getmtime(filename)


def getatime(filename):
    from _genericpath import getatime
    return getatime(filename)


def getctime(filename):
    from _genericpath import getctime
    return getctime(filename)


def samestat(s1, s2):
    from _genericpath import samestat
    return samestat(s1, s2)


def samefile(f1, f2):
    from _genericpath import samefile
    return samefile(f1, f2)


def sameopenfile(fd1, fd2):
    from _genericpath import sameopenfile
    return sameopenfile(fd1, fd2)
