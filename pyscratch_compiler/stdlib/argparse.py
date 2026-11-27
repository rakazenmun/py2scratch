import sys as _sys
import re as _re


def _(message):
    return message

SUPPRESS = "==SUPPRESS=="
OPTIONAL = "?"
ZERO_OR_MORE = "*"
ONE_OR_MORE = "+"
REMAINDER = "..."
PARSER = "A..."
_missing = object()


class ArgumentError(Exception):
    def __init__(self, argument, message=None):
        if message is None:
            self.argument_name, self.message = None, str(argument)
        else:
            if argument is None:
                self.argument_name = None
            elif argument.option_strings:
                self.argument_name = "/".join(argument.option_strings)
            else:
                self.argument_name = argument.metavar or argument.dest
            self.message = message

    def __str__(self):
        return ("argument " + self.argument_name + ": " if self.argument_name else "") + self.message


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

    def __repr__(self):
        names = ("option_strings", "dest", "nargs", "const", "default", "type",
                 "choices", "required", "help", "metavar")
        return type(self).__name__ + "(" + ", ".join(name + "=" + repr(getattr(self, name)) for name in names) + ")"

    def format_usage(self):
        return self.option_strings[0]

    def __call__(self, parser, namespace, values, option_string=None):
        raise NotImplementedError("Action must implement __call__")


class BooleanOptionalAction(Action):
    def __init__(self, option_strings, dest, default=None, type=None,
                 choices=None, required=False, help=None, metavar=None):
        options = []
        for option in option_strings:
            options.append(option)
            if option.startswith("--"):
                options.append("--no-" + option[2:])
        super().__init__(options, dest, 0, None, default, type, choices, required, help, metavar)

    def __call__(self, parser, namespace, values, option_string=None):
        if option_string in self.option_strings:
            setattr(namespace, self.dest, not option_string.startswith("--no-"))

    def format_usage(self):
        return " | ".join(self.option_strings)


class FileType:
    def __init__(self, mode="r", bufsize=-1, encoding=None, errors=None):
        self._mode, self._bufsize = mode, bufsize
        self._encoding, self._errors = encoding, errors

    def __call__(self, string):
        if string == "-":
            if "r" in self._mode:
                return _sys.stdin.buffer if "b" in self._mode else _sys.stdin
            if any(c in self._mode for c in "wax"):
                return _sys.stdout.buffer if "b" in self._mode else _sys.stdout
            raise ValueError("argument '-' with mode " + repr(self._mode))
        try:
            return open(string, self._mode, self._bufsize, self._encoding, self._errors)
        except OSError as error:
            raise ArgumentTypeError("can't open " + repr(string) + ": " + str(error))

    def __repr__(self):
        args = [repr(self._mode)]
        if self._bufsize != -1:
            args.append(repr(self._bufsize))
        if self._encoding is not None:
            args.append("encoding=" + repr(self._encoding))
        if self._errors is not None:
            args.append("errors=" + repr(self._errors))
        return "FileType(" + ", ".join(args) + ")"


class _SubParsersAction(Action):
    def __init__(self, prog, parser_class, dest, required, help, metavar):
        super().__init__([], dest, PARSER, None, SUPPRESS, None, {}, required, help, metavar, "subparsers")
        self._prog = prog
        self._parser_class = parser_class
        self._choices_actions = []

    def add_parser(self, name, **kwargs):
        aliases = list(kwargs.pop("aliases", ()))
        help = kwargs.pop("help", None)
        for value in [name] + aliases:
            if value in self.choices:
                raise ArgumentError(self, "conflicting subparser: " + value)
        if "prog" not in kwargs:
            kwargs["prog"] = self._prog + " " + name
        parser = self._parser_class(**kwargs)
        self.choices[name] = parser
        for alias in aliases:
            self.choices[alias] = parser
        if help is not None:
            label = name + (" (" + ", ".join(aliases) + ")" if aliases else "")
            self._choices_actions.append(Action([], label, None, help=help, metavar=label))
        return parser

    def _get_subactions(self):
        return self._choices_actions


class _Group:
    def __init__(self, parser, title=None, description=None, required=False, mutex=False, section=None):
        self.parser = parser
        self.title, self.description = title, description
        self.required, self.mutex = required, mutex
        self.section = section
        self.actions = []
        self._group_actions = self.actions

    def add_argument(self, *args, **kwargs):
        action = self.parser.add_argument(*args, **kwargs)
        if self.mutex:
            if action.required:
                raise ValueError("mutually exclusive arguments must be optional")
            self.actions.append(action)
            if self.section is not None:
                self.parser._place_action(action, self.section)
        else:
            self.parser._place_action(action, self)
        return action

    def add_mutually_exclusive_group(self, *, required=False):
        group = _Group(self.parser, required=required, mutex=True, section=self if not self.mutex else self.section)
        self.parser._groups.append(group)
        return group

    def set_defaults(self, **kwargs):
        self.parser.set_defaults(**kwargs)

    def get_default(self, dest):
        return self.parser.get_default(dest)


class HelpFormatter(object):

    def __init__(self, prog, indent_increment=2, max_help_position=24, width=None):
        if width is None:
            width = 78
        self._prog = prog
        self._indent_increment = indent_increment
        self._max_help_position = min(max_help_position, max(width - 20, indent_increment * 2))
        self._width = width
        self._current_indent = 0
        self._level = 0
        self._action_max_length = 0
        self._root_section = self._Section(self, None)
        self._current_section = self._root_section
        self._whitespace_matcher = _re.compile('\\s+', _re.ASCII)
        self._long_break_matcher = _re.compile('\\n\\n\\n+')

    def _indent(self):
        self._current_indent += self._indent_increment
        self._level += 1

    def _dedent(self):
        self._current_indent -= self._indent_increment
        assert self._current_indent >= 0, 'Indent decreased below 0.'
        self._level -= 1

    class _Section(object):

        def __init__(self, formatter, parent, heading=None):
            self.formatter = formatter
            self.parent = parent
            self.heading = heading
            self.items = []

        def format_help(self):
            if self.parent is not None:
                self.formatter._indent()
            join = self.formatter._join_parts
            item_help = join([func(*args) for func, args in self.items])
            if self.parent is not None:
                self.formatter._dedent()
            if not item_help:
                return ''
            if self.heading != SUPPRESS and self.heading is not None:
                current_indent = self.formatter._current_indent
                heading_text = _('%(heading)s:') % dict(heading=self.heading)
                heading = '%*s%s\n' % (current_indent, '', heading_text)
            else:
                heading = ''
            return join(['\n', heading, item_help, '\n'])

    def _add_item(self, func, args):
        self._current_section.items.append((func, args))

    def start_section(self, heading):
        self._indent()
        section = self._Section(self, self._current_section, heading)
        self._add_item(section.format_help, [])
        self._current_section = section

    def end_section(self):
        self._current_section = self._current_section.parent
        self._dedent()

    def add_text(self, text):
        if text != SUPPRESS and text is not None:
            self._add_item(self._format_text, [text])

    def add_usage(self, usage, actions, groups, prefix=None):
        if usage != SUPPRESS:
            args = (usage, actions, groups, prefix)
            self._add_item(self._format_usage, args)

    def add_argument(self, action):
        if action.help != SUPPRESS:
            get_invocation = self._format_action_invocation
            invocation_lengths = [len(get_invocation(action)) + self._current_indent]
            for subaction in self._iter_indented_subactions(action):
                invocation_lengths.append(len(get_invocation(subaction)) + self._current_indent)
            action_length = max(invocation_lengths)
            self._action_max_length = max(self._action_max_length, action_length)
            self._add_item(self._format_action, [action])

    def add_arguments(self, actions):
        for action in actions:
            self.add_argument(action)

    def format_help(self):
        help = self._root_section.format_help()
        if help:
            help = self._long_break_matcher.sub('\n\n', help)
            help = help.strip('\n') + '\n'
        return help

    def _join_parts(self, part_strings):
        return ''.join([part for part in part_strings if part and part != SUPPRESS])

    def _format_usage(self, usage, actions, groups, prefix):
        if prefix is None:
            prefix = _('usage: ')
        if usage is not None:
            usage = usage % dict(prog=self._prog)
        elif usage is None and (not actions):
            usage = '%(prog)s' % dict(prog=self._prog)
        elif usage is None:
            prog = '%(prog)s' % dict(prog=self._prog)
            optionals = []
            positionals = []
            for action in actions:
                if action.option_strings:
                    optionals.append(action)
                else:
                    positionals.append(action)
            format = self._format_actions_usage
            action_usage = format(optionals + positionals, groups)
            usage = ' '.join([s for s in [prog, action_usage] if s])
            text_width = self._width - self._current_indent
            if len(prefix) + len(usage) > text_width:
                part_regexp = '\\(.*?\\)+(?=\\s|$)|\\[.*?\\]+(?=\\s|$)|\\S+'
                opt_usage = format(optionals, groups)
                pos_usage = format(positionals, groups)
                opt_parts = _re.findall(part_regexp, opt_usage)
                pos_parts = _re.findall(part_regexp, pos_usage)
                assert ' '.join(opt_parts) == opt_usage
                assert ' '.join(pos_parts) == pos_usage

                def get_lines(parts, indent, prefix=None):
                    lines = []
                    line = []
                    indent_length = len(indent)
                    if prefix is not None:
                        line_len = len(prefix) - 1
                    else:
                        line_len = indent_length - 1
                    for part in parts:
                        if line_len + 1 + len(part) > text_width and line:
                            lines.append(indent + ' '.join(line))
                            line = []
                            line_len = indent_length - 1
                        line.append(part)
                        line_len += len(part) + 1
                    if line:
                        lines.append(indent + ' '.join(line))
                    if prefix is not None:
                        lines[0] = lines[0][indent_length:]
                    return lines
                if len(prefix) + len(prog) <= 0.75 * text_width:
                    indent = ' ' * (len(prefix) + len(prog) + 1)
                    if opt_parts:
                        lines = get_lines([prog] + opt_parts, indent, prefix)
                        lines.extend(get_lines(pos_parts, indent))
                    elif pos_parts:
                        lines = get_lines([prog] + pos_parts, indent, prefix)
                    else:
                        lines = [prog]
                else:
                    indent = ' ' * len(prefix)
                    parts = opt_parts + pos_parts
                    lines = get_lines(parts, indent)
                    if len(lines) > 1:
                        lines = []
                        lines.extend(get_lines(opt_parts, indent))
                        lines.extend(get_lines(pos_parts, indent))
                    lines = [prog] + lines
                usage = '\n'.join(lines)
        return '%s%s\n\n' % (prefix, usage)

    def _format_actions_usage(self, actions, groups):
        group_actions = set()
        inserts = {}
        for group in groups:
            if not group._group_actions:
                raise ValueError(f'empty group {group}')
            try:
                start = actions.index(group._group_actions[0])
            except ValueError:
                continue
            else:
                group_action_count = len(group._group_actions)
                end = start + group_action_count
                if actions[start:end] == group._group_actions:
                    suppressed_actions_count = 0
                    for action in group._group_actions:
                        group_actions.add(action)
                        if action.help == SUPPRESS:
                            suppressed_actions_count += 1
                    exposed_actions_count = group_action_count - suppressed_actions_count
                    if not exposed_actions_count:
                        continue
                    if not group.required:
                        if start in inserts:
                            inserts[start] += ' ['
                        else:
                            inserts[start] = '['
                        if end in inserts:
                            inserts[end] += ']'
                        else:
                            inserts[end] = ']'
                    elif exposed_actions_count > 1:
                        if start in inserts:
                            inserts[start] += ' ('
                        else:
                            inserts[start] = '('
                        if end in inserts:
                            inserts[end] += ')'
                        else:
                            inserts[end] = ')'
                    for i in range(start + 1, end):
                        inserts[i] = '|'
        parts = []
        for i, action in enumerate(actions):
            if action.help == SUPPRESS:
                parts.append(None)
                if inserts.get(i) == '|':
                    inserts.pop(i)
                elif inserts.get(i + 1) == '|':
                    inserts.pop(i + 1)
            elif not action.option_strings:
                default = self._get_default_metavar_for_positional(action)
                part = self._format_args(action, default)
                if action in group_actions:
                    if part[0] == '[' and part[-1] == ']':
                        part = part[1:-1]
                parts.append(part)
            else:
                option_string = action.option_strings[0]
                if action.nargs == 0:
                    part = action.format_usage()
                else:
                    default = self._get_default_metavar_for_optional(action)
                    args_string = self._format_args(action, default)
                    part = '%s %s' % (option_string, args_string)
                if not action.required and action not in group_actions:
                    part = '[%s]' % part
                parts.append(part)
        for i in sorted(inserts, reverse=True):
            parts[i:i] = [inserts[i]]
        text = ' '.join([item for item in parts if item is not None])
        open = '[\\[(]'
        close = '[\\])]'
        text = _re.sub('(%s) ' % open, '\\1', text)
        text = _re.sub(' (%s)' % close, '\\1', text)
        text = _re.sub('%s *%s' % (open, close), '', text)
        text = text.strip()
        return text

    def _format_text(self, text):
        if '%(prog)' in text:
            text = text % dict(prog=self._prog)
        text_width = max(self._width - self._current_indent, 11)
        indent = ' ' * self._current_indent
        return self._fill_text(text, text_width, indent) + '\n\n'

    def _format_action(self, action):
        help_position = min(self._action_max_length + 2, self._max_help_position)
        help_width = max(self._width - help_position, 11)
        action_width = help_position - self._current_indent - 2
        action_header = self._format_action_invocation(action)
        if not action.help:
            tup = (self._current_indent, '', action_header)
            action_header = '%*s%s\n' % tup
        elif len(action_header) <= action_width:
            tup = (self._current_indent, '', action_width, action_header)
            action_header = '%*s%-*s  ' % tup
            indent_first = 0
        else:
            tup = (self._current_indent, '', action_header)
            action_header = '%*s%s\n' % tup
            indent_first = help_position
        parts = [action_header]
        if action.help and action.help.strip():
            help_text = self._expand_help(action)
            if help_text:
                help_lines = self._split_lines(help_text, help_width)
                parts.append('%*s%s\n' % (indent_first, '', help_lines[0]))
                for line in help_lines[1:]:
                    parts.append('%*s%s\n' % (help_position, '', line))
        elif not action_header.endswith('\n'):
            parts.append('\n')
        for subaction in self._iter_indented_subactions(action):
            parts.append(self._format_action(subaction))
        return self._join_parts(parts)

    def _format_action_invocation(self, action):
        if not action.option_strings:
            default = self._get_default_metavar_for_positional(action)
            return ' '.join(self._metavar_formatter(action, default)(1))
        else:
            parts = []
            if action.nargs == 0:
                parts.extend(action.option_strings)
            else:
                default = self._get_default_metavar_for_optional(action)
                args_string = self._format_args(action, default)
                for option_string in action.option_strings:
                    parts.append('%s %s' % (option_string, args_string))
            return ', '.join(parts)

    def _metavar_formatter(self, action, default_metavar):
        if action.metavar is not None:
            result = action.metavar
        elif action.choices is not None:
            result = '{%s}' % ','.join(map(str, action.choices))
        else:
            result = default_metavar

        def format(tuple_size):
            if isinstance(result, tuple):
                return result
            else:
                return (result,) * tuple_size
        return format

    def _format_args(self, action, default_metavar):
        get_metavar = self._metavar_formatter(action, default_metavar)
        if action.nargs is None:
            result = '%s' % get_metavar(1)
        elif action.nargs == OPTIONAL:
            result = '[%s]' % get_metavar(1)
        elif action.nargs == ZERO_OR_MORE:
            metavar = get_metavar(1)
            if len(metavar) == 2:
                result = '[%s [%s ...]]' % metavar
            else:
                result = '[%s ...]' % metavar
        elif action.nargs == ONE_OR_MORE:
            result = '%s [%s ...]' % get_metavar(2)
        elif action.nargs == REMAINDER:
            result = '...'
        elif action.nargs == PARSER:
            result = '%s ...' % get_metavar(1)
        elif action.nargs == SUPPRESS:
            result = ''
        else:
            try:
                formats = ['%s' for _ in range(action.nargs)]
            except TypeError:
                raise ValueError('invalid nargs value')
            result = ' '.join(formats) % get_metavar(action.nargs)
        return result

    def _expand_help(self, action):
        params = dict(_instance_fields(action), prog=self._prog)
        for name in list(params):
            if params[name] == SUPPRESS:
                del params[name]
        for name in list(params):
            if hasattr(params[name], '__name__'):
                params[name] = params[name].__name__
        if params.get('choices') is not None:
            params['choices'] = ', '.join(map(str, params['choices']))
        return self._get_help_string(action) % params

    def _iter_indented_subactions(self, action):
        try:
            get_subactions = action._get_subactions
        except AttributeError:
            pass
        else:
            self._indent()
            yield from get_subactions()
            self._dedent()

    def _split_lines(self, text, width):
        text = self._whitespace_matcher.sub(' ', text).strip()
        import textwrap
        return textwrap.wrap(text, width)

    def _fill_text(self, text, width, indent):
        text = self._whitespace_matcher.sub(' ', text).strip()
        import textwrap
        return textwrap.fill(text, width, initial_indent=indent, subsequent_indent=indent)

    def _get_help_string(self, action):
        return action.help

    def _get_default_metavar_for_optional(self, action):
        return action.dest.upper()

    def _get_default_metavar_for_positional(self, action):
        return action.dest

class RawDescriptionHelpFormatter(HelpFormatter):

    def _fill_text(self, text, width, indent):
        return ''.join((indent + line for line in text.splitlines(keepends=True)))

class RawTextHelpFormatter(RawDescriptionHelpFormatter):

    def _split_lines(self, text, width):
        return text.splitlines()

class ArgumentDefaultsHelpFormatter(HelpFormatter):

    def _get_help_string(self, action):
        help = action.help
        if help is None:
            help = ''
        if '%(default)' not in help:
            if action.default != SUPPRESS:
                defaulting_nargs = [OPTIONAL, ZERO_OR_MORE]
                if action.option_strings or action.nargs in defaulting_nargs:
                    help += _(' (default: %(default)s)')
        return help

class MetavarTypeHelpFormatter(HelpFormatter):

    def _get_default_metavar_for_optional(self, action):
        return action.type.__name__

    def _get_default_metavar_for_positional(self, action):
        return action.type.__name__


class ArgumentParser:
    def __init__(self, prog=None, usage=None, description=None, epilog=None, parents=(), formatter_class=None,
                 prefix_chars="-", fromfile_prefix_chars=None, argument_default=None, conflict_handler="error",
                 add_help=True, allow_abbrev=True, exit_on_error=True):
        if conflict_handler not in ("error", "resolve"):
            raise ValueError("invalid conflict_handler value")
        self.prog = prog if prog is not None else (getattr(_sys, "argv", ["program"]) or ["program"])[0]
        self.usage, self.description, self.epilog = usage, description, epilog
        self.prefix_chars = prefix_chars
        self.argument_default = argument_default
        self.allow_abbrev, self.exit_on_error = allow_abbrev, exit_on_error
        self._actions, self._positions, self._options, self._groups, self._defaults = [], [], {}, [], {}
        self.formatter_class = HelpFormatter if formatter_class is None else formatter_class
        self.fromfile_prefix_chars = fromfile_prefix_chars
        self.conflict_handler = conflict_handler
        self._registries = {"action": {}, "type": {}}
        self._subparsers = None
        self._positional_group = _Group(self, "positional arguments")
        self._optional_group = _Group(self, "options")
        self._action_groups = [self._positional_group, self._optional_group]
        for parent in parents:
            for action in parent._actions:
                self._add_action(action)
        if add_help:
            prefix = "-" if "-" in prefix_chars else prefix_chars[0]
            self.add_argument(prefix + "h", prefix * 2 + "help", action="help", help="show this help message and exit")

    def _place_action(self, action, group):
        for old in self._action_groups:
            if action in old.actions:
                old.actions.remove(action)
        group.actions.append(action)

    def _add_action(self, action):
        if action.option_strings:
            for option in action.option_strings:
                if option in self._options:
                    previous = self._options[option]
                    if self.conflict_handler == "error":
                        raise ArgumentError(action, "conflicting option string: " + option)
                    previous.option_strings.remove(option)
                    if not previous.option_strings:
                        self._actions.remove(previous)
                        for group in self._action_groups + self._groups:
                            if previous in group.actions:
                                group.actions.remove(previous)
                self._options[option] = action
            self._optional_group.actions.append(action)
        else:
            self._positions.append(action)
            self._positional_group.actions.append(action)
        self._actions.append(action)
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
        action = self._registries["action"].get(action, action)
        if type is not None:
            type = self._registries["type"].get(type, type)
            if not callable(type):
                raise ValueError("type must be callable")
        if not isinstance(action, str):
            values = dict(default=default, required=required, help=help)
            if nargs is not None:
                values["nargs"] = nargs
            if const is not None:
                values["const"] = const
            if type is not None:
                values["type"] = type
            if choices is not None:
                values["choices"] = choices
            if metavar is not None:
                values["metavar"] = metavar
            record = action(options, dest, **values)
            return self._add_action(record)
        if action in ("store_true", "store_false", "store_const", "append_const", "count", "help", "version"):
            nargs = 0
        elif action not in ("store", "append", "extend"):
            raise ValueError("unknown action: " + str(action))
        if action == "store_true":
            const = True
        elif action == "store_false":
            const = False
        record = Action(options, dest, nargs, const, default, type, choices, required, help, metavar, action)
        record.version = version
        return self._add_action(record)

    def add_argument_group(self, title=None, description=None):
        group = _Group(self, title, description)
        self._action_groups.append(group)
        return group

    def add_mutually_exclusive_group(self, *, required=False):
        group = _Group(self, required=required, mutex=True)
        self._groups.append(group)
        return group

    def add_subparsers(self, **kwargs):
        if self._subparsers is not None:
            self.error("cannot have multiple subparser arguments")
        title = kwargs.pop("title", None)
        description = kwargs.pop("description", None)
        parser_class = kwargs.pop("parser_class", type(self))
        prog = kwargs.pop("prog", self.prog)
        dest = kwargs.pop("dest", SUPPRESS)
        required = kwargs.pop("required", False)
        help = kwargs.pop("help", None)
        metavar = kwargs.pop("metavar", None)
        if kwargs:
            raise TypeError("unexpected add_subparsers arguments")
        action = _SubParsersAction(prog, parser_class, dest, required, help, metavar)
        self._subparsers = self._add_action(action)
        if title is not None or description is not None:
            self._place_action(action, self.add_argument_group(title or "subcommands", description))
        return action

    def register(self, registry_name, value, object):
        self._registries.setdefault(registry_name, {})[value] = object

    def convert_arg_line_to_args(self, arg_line):
        return [arg_line]

    def _read_args_from_files(self, args):
        expanded = []
        for value in args:
            if value and value[0] in self.fromfile_prefix_chars:
                try:
                    with open(value[1:], "r", encoding="utf-8") as file:
                        nested = []
                        for line in file.read().splitlines():
                            nested.extend(self.convert_arg_line_to_args(line))
                    expanded.extend(self._read_args_from_files(nested))
                except OSError as error:
                    raise ArgumentError(None, str(error))
            else:
                expanded.append(value)
        return expanded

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

    def _assign(self, namespace, action, raw, option_string=None):
        kind = action.action
        if kind == "help":
            self.print_help()
            self.exit()
        if kind == "version":
            print(action.version % {"prog": self.prog})
            self.exit()
        if type(action) is not Action:
            if action.nargs == 0:
                value = []
            elif not raw and action.nargs == "?":
                value = action.const if option_string else action.default
            elif action.nargs is None or action.nargs == "?":
                value = self._value(action, raw[0])
            else:
                value = [self._value(action, item) for item in raw]
            action(self, namespace, value, option_string)
            return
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
        if action.nargs in ("?", "*", REMAINDER, PARSER):
            return 0
        if action.nargs == "+" or action.nargs is None:
            return 1
        return action.nargs

    def parse_known_args(self, args=None, namespace=None):
        args = list((getattr(_sys, "argv", []) or [])[1:] if args is None else args)
        namespace = Namespace() if namespace is None else namespace
        if self.fromfile_prefix_chars is not None:
            args = self._read_args_from_files(args)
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
                    subparser = self._subparsers
                    if subparser is not None:
                        before = self._positions[:self._positions.index(subparser)]
                        minimum_before = sum(self._minimum(item) for item in before)
                        if len(positions) >= minimum_before:
                            if word in subparser.choices:
                                if subparser.dest != SUPPRESS:
                                    setattr(namespace, subparser.dest, word)
                                subnamespace, subextras = subparser.choices[word].parse_known_args(args[index:])
                                for key, value in _instance_fields(subnamespace).items():
                                    setattr(namespace, key, value)
                                extras.extend(subextras)
                                seen.append(subparser)
                                break
                            if not any(item.nargs in ("?", "*", "+") for item in before):
                                raise ArgumentError(subparser, "invalid choice: " + repr(word))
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
                            self._assign(namespace, action, [], name[:2])
                            seen.append(action)
                            for flag in attached:
                                extra_action = self._option(name[0] + flag)
                                self._assign(namespace, extra_action, [], name[0] + flag)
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
                self._assign(namespace, action, raw, name)
                seen.append(action)
            cursor = 0
            for position, action in enumerate(self._positions):
                if action is self._subparsers:
                    continue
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

    def parse_known_intermixed_args(self, args=None, namespace=None):
        if any(action.nargs in (PARSER, REMAINDER) for action in self._positions):
            raise TypeError("parse_intermixed_args does not support this positional nargs")
        if any(not action.option_strings for group in self._groups for action in group.actions):
            raise TypeError("parse_intermixed_args does not support positional mutex groups")
        return self.parse_known_args(args, namespace)

    def parse_intermixed_args(self, args=None, namespace=None):
        namespace, extras = self.parse_known_intermixed_args(args, namespace)
        if extras:
            self.error("unrecognized arguments: " + " ".join(extras))
        return namespace

    def _get_formatter(self):
        return self.formatter_class(prog=self.prog)

    def format_usage(self):
        formatter = self._get_formatter()
        formatter.add_usage(self.usage, self._actions, self._groups)
        return formatter.format_help()

    def format_help(self):
        formatter = self._get_formatter()
        formatter.add_usage(self.usage, self._actions, self._groups)
        formatter.add_text(self.description)
        for group in self._action_groups:
            formatter.start_section(group.title)
            formatter.add_text(group.description)
            formatter.add_arguments(group.actions)
            formatter.end_section()
        formatter.add_text(self.epilog)
        return formatter.format_help()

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
