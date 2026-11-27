from posixpath import _common_parts, _path, commonprefix
from _genericpath import exists, lexists, isfile, isdir, getsize, getmtime, getatime, getctime, samefile, sameopenfile, samestat

sep = "\\"
altsep = "/"
pathsep = ";"
curdir = "."
pardir = ".."
extsep = "."
defpath = ".;C:\\bin"
devnull = "nul"
ALLOW_MISSING = object()
supports_unicode_filenames = True


def normcase(s):
    return _path(s).replace("/", "\\").lower()


def splitroot(p):
    p = _path(p)
    windows = p.replace("/", "\\")
    if windows.startswith("\\\\"):
        start = 8 if windows[:8].upper() == "\\\\?\\UNC\\" else 2
        first = windows.find("\\", start)
        if first < 0:
            return p, "", ""
        second = windows.find("\\", first + 1)
        if second < 0:
            return p, "", ""
        return p[:second], p[second:second + 1], p[second + 1:]
    if windows.startswith("\\"):
        return "", p[:1], p[1:]
    if windows[1:2] == ":":
        if windows[2:3] == "\\":
            return p[:2], p[2:3], p[3:]
        return p[:2], "", p[2:]
    return "", "", p


def splitdrive(p):
    drive, root, tail = splitroot(p)
    return drive, root + tail


def isabs(s):
    s = _path(s)
    normalized = s.replace("/", "\\")
    return normalized.startswith("\\") or normalized[1:3] == ":\\"


def join(path, /, *paths):
    drive, root, tail = splitroot(path)
    for next_path in paths:
        next_drive, next_root, next_tail = splitroot(next_path)
        if next_root:
            if next_drive or not drive:
                drive = next_drive
            root, tail = next_root, next_tail
            continue
        if next_drive and next_drive != drive:
            if normcase(next_drive) != normcase(drive):
                drive, root, tail = next_drive, "", next_tail
                continue
            drive = next_drive
        if tail and not tail.endswith(("/", "\\")):
            tail += "\\"
        tail += next_tail
    if tail and not root and drive and not drive.endswith(":"):
        return drive + "\\" + tail
    return drive + root + tail


def split(p):
    drive, root, tail = splitroot(p)
    boundary = max(tail.rfind("\\"), tail.rfind("/")) + 1
    return drive + root + tail[:boundary].rstrip("\\/"), tail[boundary:]


def basename(p):
    return split(p)[1]


def dirname(p):
    return split(p)[0]


def splitext(p):
    p = _path(p)
    boundary = max(p.rfind("\\"), p.rfind("/"))
    dot = p.rfind(".")
    if dot > boundary and p[boundary + 1:dot].strip("."):
        return p[:dot], p[dot:]
    return p, ""


def normpath(path):
    p = _path(path).replace("/", "\\")
    drive, root, tail = splitroot(p)
    parts = []
    for part in tail.split("\\"):
        if not part or part == ".":
            continue
        if part == "..":
            if parts and parts[-1] != "..":
                parts.pop()
            elif not root:
                parts.append(part)
        else:
            parts.append(part)
    return drive + root + "\\".join(parts) or "."


def commonpath(paths):
    paths = [splitroot(_path(p).replace("/", "\\")) for p in paths]
    if not paths:
        raise ValueError("commonpath requires paths")
    drive, root, _ = paths[0]
    if any(normcase(d) != normcase(drive) or bool(r) != bool(root) for d, r, _ in paths):
        raise ValueError("paths must share a drive and root")
    components = [[part for part in tail.split("\\") if part and part != "."] for _, _, tail in paths]
    folded = [[normcase(part) for part in parts] for parts in components]
    return drive + root + "\\".join(_common_parts(components, folded))


def relpath(path, start="."):
    path, start = _path(path), _path(start if start is not None else ".")
    if not path:
        raise ValueError("no path specified")
    drive, root, tail = splitroot(normpath(path))
    base_drive, base_root, base_tail = splitroot(normpath(start))
    if normcase(drive) != normcase(base_drive) or bool(root) != bool(base_root):
        raise ValueError("paths must share a drive and root")
    if not root:
        depth = 1 + tail.count("..") + base_tail.count("..")
        prefix = "\\" + "\\".join("<cwd" + str(index) + ">" for index in range(depth))
        tail = splitroot(normpath(join(prefix, tail)))[2]
        base_tail = splitroot(normpath(join(prefix, base_tail)))[2]
    target = [part for part in tail.split("\\") if part and part != "."]
    origin = [part for part in base_tail.split("\\") if part and part != "."]
    common = len(_common_parts([target, origin], [[normcase(item) for item in target], [normcase(item) for item in origin]]))
    return "\\".join([".."] * (len(origin) - common) + target[common:]) or "."

# The Scratch filesystem is POSIX-like; Windows paths remain lexical.
def abspath(path):
    from _vfs import getcwd
    path = _path(path)
    return normpath(path if isabs(path) else join(getcwd(), path))


def realpath(path, *, strict=False):
    return abspath(path)


def expanduser(path):
    # No Windows user environment is inherited by a Scratch project.
    return _path(path)


def expandvars(path):
    return _path(path)


def islink(path):
    _path(path)
    return False


def isjunction(path):
    _path(path)
    return False


def ismount(path):
    drive, root, rest = splitroot(abspath(path))
    return not rest and (bool(root) or drive.startswith("\\"))
