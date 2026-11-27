class GetoptError(Exception):
    def __init__(self, msg, opt=""):
        self.msg = msg
        self.opt = opt

    def __str__(self):
        return self.msg


error = GetoptError


def _long(argument, remaining, names):
    key, marker, value = argument.partition("=")
    direct = [entry for entry in names if entry.rstrip("=") == key]
    if direct:
        option = direct[0]
    else:
        candidates = [entry for entry in names if entry.startswith(key)]
        if not candidates:
            raise GetoptError("option --" + key + " not recognized", key)
        if len(candidates) != 1:
            raise GetoptError("option --" + key + " not a unique prefix", key)
        option = candidates[0]
    name = option.rstrip("=")
    if option.endswith("="):
        if not marker:
            if not remaining:
                raise GetoptError("option --" + name + " requires argument", name)
            value = remaining.pop(0)
    elif marker:
        raise GetoptError("option --" + name + " must not have an argument", name)
    return "--" + name, value


def _short(option, remaining, specification):
    found = []
    while option:
        key, option = option[0], option[1:]
        index = specification.find(key)
        if index == -1 or key == ":":
            raise GetoptError("option -" + key + " not recognized", key)
        value = ""
        if specification[index + 1:index + 2] == ":":
            if option:
                value, option = option, ""
            elif remaining:
                value = remaining.pop(0)
            else:
                raise GetoptError("option -" + key + " requires argument", key)
        found.append(("-" + key, value))
    return found


def _parse(args, shortopts, longopts, stop_at_operand):
    remaining = list(args)
    names = [longopts] if isinstance(longopts, str) else list(longopts)
    opts, operands = [], []
    while remaining:
        argument = remaining.pop(0)
        if argument == "--":
            operands.extend(remaining)
            break
        if argument.startswith("--"):
            opts.append(_long(argument[2:], remaining, names))
        elif argument.startswith("-") and argument != "-":
            opts.extend(_short(argument[1:], remaining, shortopts))
        else:
            operands.append(argument)
            if stop_at_operand:
                operands.extend(remaining)
                break
    return opts, operands


def getopt(args, shortopts, longopts=()):
    return _parse(args, shortopts, longopts, True)


def gnu_getopt(args, shortopts, longopts=()):
    return _parse(args, shortopts.removeprefix("+"), longopts, shortopts.startswith("+"))
