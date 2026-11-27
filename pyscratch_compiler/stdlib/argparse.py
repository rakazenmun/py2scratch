import sys as _sys

SUPPRESS = "==SUPPRESS=="
OPTIONAL = "?"
ZERO_OR_MORE = "*"
ONE_OR_MORE = "+"
REMAINDER = "..."
PARSER = "A..."
_missing = object()


class ArgumentError(Exception):
    pass


class ArgumentTypeError(Exception):
    pass


class Namespace:
    def __init__(self, **kwargs):
        for name, value in kwargs.items():
            setattr(self, name, value)

    def __repr__(self):
        return "Namespace(" + ", ".join(name + "=" + repr(value) for name, value in _instance_fields(self).items()) + ")"

    def __eq__(self, other):
        return isinstance(other, Namespace) and _instance_fields(self) == _instance_fields(other)


class Action:
    def __init__(self, option_strings, dest, nargs=None, const=None, default=None, type=None,
                 choices=None, required=False, help=None, metavar=None, action="store"):
        self.option_strings = option_strings
        self.dest = dest
        self.nargs = nargs
        self.const = const
        self.default = default
        self.type = type
        self.choices = choices
        self.required = required
        self.help = help
        self.metavar = metavar
        self.action = action


class _Group:
    def __init__(self, parser, required=False):
        self.parser = parser
        self.required = required
        self.actions = []

    def add_argument(self, *args, **kwargs):
        action = self.parser.add_argument(*args, **kwargs)
        self.actions.append(action)
        return action


class ArgumentParser:
    def __init__(self, prog=None, usage=None, description=None, epilog=None, parents=(), formatter_class=None,
                 prefix_chars="-", fromfile_prefix_chars=None, argument_default=None, conflict_handler="error",
                 add_help=True, allow_abbrev=True, exit_on_error=True):
        if fromfile_prefix_chars is not None or formatter_class is not None or conflict_handler != "error":
            raise NotImplementedError("file arguments, custom formatters and conflict replacement are unsupported")
        self.prog = prog if prog is not None else (getattr(_sys, "argv", ["program"]) or ["program"])[0]
        self.usage, self.description, self.epilog = usage, description, epilog
        self.prefix_chars = prefix_chars
        self.argument_default = argument_default
        self.allow_abbrev, self.exit_on_error = allow_abbrev, exit_on_error
        self._actions, self._positions, self._options, self._groups, self._defaults = [], [], {}, [], {}
        for parent in parents:
            for action in parent._actions:
                self._add_action(action)
        if add_help:
            prefix = "-" if "-" in prefix_chars else prefix_chars[0]
            self.add_argument(prefix + "h", prefix * 2 + "help", action="help", help="show this help message and exit")

    def _add_action(self, action):
        self._actions.append(action)
        if action.option_strings:
            for option in action.option_strings:
                if option in self._options:
                    raise ArgumentError("conflicting option string: " + option)
                self._options[option] = action
        else:
            self._positions.append(action)
        return action

    def add_argument(self, *names, action="store", nargs=None, const=None, default=_missing, type=None,
                     choices=None, required=False, help=None, metavar=None, dest=None, version=None):
        if not names:
            raise TypeError("missing argument name")
        options = list(names) if names[0][0] in self.prefix_chars else []
        if dest is None:
            preferred = next((name for name in options if len(name) > 2 and name[0] == name[1]), names[0])
            dest = preferred.lstrip(self.prefix_chars).replace("-", "_") if options else preferred
        if default is _missing:
            if dest in self._defaults:
                default = self._defaults[dest]
            elif action == "store_true":
                default = False
            elif action == "store_false":
                default = True
            else:
                default = self.argument_default
        if action in ("store_true", "store_false", "store_const", "append_const", "count", "help", "version"):
            nargs = 0
        elif action not in ("store", "append", "extend"):
            raise NotImplementedError("unsupported argparse action: " + str(action))
        if action == "store_true":
            const = True
        elif action == "store_false":
            const = False
        record = Action(options, dest, nargs, const, default, type, choices, required, help, metavar, action)
        record.version = version
        return self._add_action(record)

    def add_argument_group(self, title=None, description=None):
        return _Group(self)

    def add_mutually_exclusive_group(self, *, required=False):
        group = _Group(self, required)
        self._groups.append(group)
        return group

    def set_defaults(self, **kwargs):
        self._defaults.update(kwargs)
        for action in self._actions:
            if action.dest in kwargs:
                action.default = kwargs[action.dest]

    def get_default(self, dest):
        for action in self._actions:
            if action.dest == dest:
                return action.default
        return self._defaults.get(dest)

    def _option(self, text):
        if text in self._options:
            return self._options[text]
        if self.allow_abbrev and len(text) > 2 and text[0] == text[1]:
            matches = [action for name, action in self._options.items() if name.startswith(text)]
            if len(matches) > 1:
                raise ArgumentError("ambiguous option: " + text)
            if matches:
                return matches[0]
        return None

    def _looks_option(self, value):
        if len(value) < 2 or value[0] not in self.prefix_chars:
            return False
        try:
            float(value)
            return value in self._options
        except ValueError:
            return True

    def _value(self, action, raw):
        try:
            value = raw if action.type is None else action.type(raw)
        except (ValueError, TypeError, ArgumentTypeError):
            raise ArgumentError("invalid value for " + action.dest + ": " + str(raw))
        if action.choices is not None and value not in action.choices:
            raise ArgumentError("invalid choice for " + action.dest + ": " + str(value))
        return value

    def _assign(self, namespace, action, raw):
        kind = action.action
        if kind == "help":
            self.print_help()
            self.exit()
        if kind == "version":
            print(action.version)
            self.exit()
        if kind == "count":
            value = (getattr(namespace, action.dest, None) or 0) + 1
        elif kind in ("store_const", "append_const", "store_true", "store_false"):
            value = action.const
        elif not raw and action.nargs == "?":
            value = action.const if action.option_strings else action.default
        elif action.nargs is None or action.nargs == "?":
            value = self._value(action, raw[0])
        else:
            value = [self._value(action, item) for item in raw]
        if kind in ("append", "append_const", "extend"):
            previous = getattr(namespace, action.dest, None)
            result = [] if previous is None else list(previous)
            if kind == "extend":
                result.extend(value)
            else:
                result.append(value)
            value = result
        if value != SUPPRESS:
            setattr(namespace, action.dest, value)

    def _minimum(self, action):
        if action.nargs in ("?", "*", REMAINDER):
            return 0
        if action.nargs == "+" or action.nargs is None:
            return 1
        return action.nargs

    def parse_known_args(self, args=None, namespace=None):
        args = list((getattr(_sys, "argv", []) or [])[1:] if args is None else args)
        namespace = Namespace() if namespace is None else namespace
        for action in self._actions:
            if action.action not in ("help", "version") and action.default != SUPPRESS and not hasattr(namespace, action.dest):
                setattr(namespace, action.dest, action.default)
        for name, value in self._defaults.items():
            if not hasattr(namespace, name):
                setattr(namespace, name, value)
        seen, positions, extras = [], [], []
        index = 0
        try:
            while index < len(args):
                word = args[index]
                index += 1
                if word == "--":
                    positions.extend(args[index:])
                    break
                if not self._looks_option(word):
                    positions.append(word)
                    continue
                name, separator, attached = word.partition("=")
                action = self._option(name)
                if action is None and len(name) > 2 and name[1] not in self.prefix_chars:
                    action = self._option(name[:2])
                    if action is not None:
                        attached = name[2:] + (separator + attached if separator else "")
                        if action.nargs == 0:
                            for flag in attached:
                                extra_action = self._option(name[0] + flag)
                                if extra_action is None or extra_action.nargs != 0:
                                    raise ArgumentError("unrecognized combined option")
                            self._assign(namespace, action, [])
                            seen.append(action)
                            for flag in attached:
                                extra_action = self._option(name[0] + flag)
                                self._assign(namespace, extra_action, [])
                                seen.append(extra_action)
                            continue
                        separator = "="
                if action is None:
                    extras.append(word)
                    continue
                raw = [attached] if separator else []
                minimum = self._minimum(action)
                maximum = 1 if action.nargs is None or action.nargs == "?" else action.nargs
                if maximum in ("*", "+", REMAINDER):
                    maximum = len(args)
                while len(raw) < maximum and index < len(args) and (action.nargs == REMAINDER or not self._looks_option(args[index]) and args[index] != "--"):
                    raw.append(args[index])
                    index += 1
                if len(raw) < minimum or len(raw) > maximum:
                    raise ArgumentError("incorrect number of arguments for " + name)
                self._assign(namespace, action, raw)
                seen.append(action)
            cursor = 0
            for position, action in enumerate(self._positions):
                required_after = sum(self._minimum(item) for item in self._positions[position + 1:])
                available = max(0, len(positions) - cursor - required_after)
                minimum = self._minimum(action)
                if available < minimum:
                    raise ArgumentError("required argument: " + action.dest)
                count = available if action.nargs in ("*", "+", REMAINDER) else min(available, 1 if action.nargs == "?" or action.nargs is None else action.nargs)
                self._assign(namespace, action, positions[cursor:cursor + count])
                cursor += count
                seen.append(action)
            extras.extend(positions[cursor:])
            for action in self._actions:
                if action.required and action not in seen:
                    raise ArgumentError("required option: " + action.dest)
                if action not in seen and isinstance(action.default, str) and action.default != SUPPRESS and action.type is not None:
                    setattr(namespace, action.dest, self._value(action, action.default))
            for group in self._groups:
                count = sum(action in seen for action in group.actions)
                if count > 1 or (group.required and not count):
                    raise ArgumentError("mutually exclusive group constraint")
        except ArgumentError as error:
            if self.exit_on_error:
                self.error(str(error))
            raise
        return namespace, extras

    def parse_args(self, args=None, namespace=None):
        result, extras = self.parse_known_args(args, namespace)
        if extras:
            self.error("unrecognized arguments: " + " ".join(extras))
        return result

    def format_usage(self):
        if self.usage is not None:
            return "usage: " + self.usage.replace("%(prog)s", self.prog) + "\n"
        entries = []
        for action in self._actions:
            label = action.option_strings[0] if action.option_strings else action.dest
            if action.option_strings and action.nargs != 0:
                label += " " + (action.metavar or action.dest.upper())
            if action.option_strings and not action.required or action.nargs in ("?", "*"):
                label = "[" + label + "]"
            entries.append(label)
        return "usage: " + self.prog + (" " + " ".join(entries) if entries else "") + "\n"

    def format_help(self):
        sections = [self.format_usage()]
        if self.description:
            sections.append(self.description + "\n")
        for action in self._actions:
            if action.help != SUPPRESS:
                label = ", ".join(action.option_strings) if action.option_strings else action.dest
                sections.append("  " + label + ("  " + action.help if action.help else "") + "\n")
        if self.epilog:
            sections.append(self.epilog + "\n")
        return "".join(sections)

    def print_help(self, file=None):
        print(self.format_help(), end="", file=file)

    def print_usage(self, file=None):
        print(self.format_usage(), end="", file=file)

    def exit(self, status=0, message=None):
        if message:
            print(message, end="")
        _sys.exit(status)

    def error(self, message):
        self.print_usage()
        self.exit(2, self.prog + ": error: " + message + "\n")
