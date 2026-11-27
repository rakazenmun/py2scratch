import re as _re


def translate(pat):
    result = []
    index = 0
    while index < len(pat):
        char = pat[index]
        index += 1
        if char == "*":
            if not result or result[-1] != ".*":
                result.append(".*")
        elif char == "?":
            result.append(".")
        elif char == "[":
            last = index
            if pat[last:last + 1] == "!":
                last += 1
            if pat[last:last + 1] == "]":
                last += 1
            last = pat.find("]", last)
            if last < 0:
                result.append("\\[")
            else:
                content = pat[index:last]
                index = last + 1
                inverted = content.startswith("!")
                if inverted:
                    content = content[1:]
                parts = []
                cursor = 0
                while cursor < len(content):
                    if cursor + 2 < len(content) and content[cursor + 1] == "-":
                        start, stop = content[cursor], content[cursor + 2]
                        if start <= stop:
                            parts.append(_re.escape(start) + "-" + _re.escape(stop))
                        cursor += 3
                    else:
                        parts.append(_re.escape(content[cursor]))
                        cursor += 1
                if parts:
                    result.append("[" + ("^" if inverted else "") + "".join(parts) + "]")
                else:
                    result.append("." if inverted else "(?!)")
        else:
            result.append(_re.escape(char))
    return "(?s:" + "".join(result) + ")\\Z"


def fnmatchcase(name, pat):
    if isinstance(name, bytes) and isinstance(pat, bytes):
        name, pat = name.decode("latin-1"), pat.decode("latin-1")
    return _re.compile(translate(pat)).match(name) is not None


def fnmatch(name, pat):
    return fnmatchcase(name, pat)


def filter(names, pat):
    return [name for name in names if fnmatch(name, pat)]
