import re as _re


DEFAULTSECT = "DEFAULT"
_MISSING = object()


MAX_INTERPOLATION_DEPTH = 10


class Error(Exception):
    pass


class NoSectionError(Error):
    def __init__(self, section):
        self.section = section

    def __str__(self):
        return "No section: " + repr(self.section)


class DuplicateSectionError(Error):
    def __init__(self, section, source=None, lineno=None):
        self.section, self.source, self.lineno = section, source, lineno


class DuplicateOptionError(Error):
    def __init__(self, section, option, source=None, lineno=None):
        self.section, self.option, self.source, self.lineno = section, option, source, lineno


class NoOptionError(Error):
    def __init__(self, option, section):
        self.option, self.section = option, section


class ParsingError(Error):
    def __init__(self, source=None):
        self.source = source
        self.errors = []

    def append(self, lineno, line):
        self.errors.append((lineno, line))


class MissingSectionHeaderError(ParsingError):
    def __init__(self, filename, lineno, line):
        self.source, self.lineno, self.line = filename, lineno, line


class InterpolationError(Error):
    def __init__(self, option, section, msg):
        self.option, self.section, self.msg = option, section, msg

    def __str__(self):
        return self.msg


class InterpolationMissingOptionError(InterpolationError):
    def __init__(self, option, section, rawval, reference):
        self.option, self.section, self.rawval, self.reference = option, section, rawval, reference
        self.msg = "invalid interpolation reference " + repr(reference)


class InterpolationSyntaxError(InterpolationError):
    pass


class InterpolationDepthError(InterpolationError):
    def __init__(self, option, section, rawval):
        self.option, self.section, self.rawval = option, section, rawval
        self.msg = "interpolation recursion limit exceeded"


class Interpolation:
    def before_get(self, parser, section, option, value, defaults):
        return value

    def before_set(self, parser, section, option, value):
        return value

    def before_read(self, parser, section, option, value):
        return value

    def before_write(self, parser, section, option, value):
        return value


def _interpolate_basic(parser, section, option, value, vars, depth):
    if depth > MAX_INTERPOLATION_DEPTH:
        raise InterpolationDepthError(option, section, value)
    result = []
    while value:
        head, marker, rest = value.partition("%")
        result.append(head)
        if not marker:
            break
        if rest.startswith("%"):
            result.append("%")
            value = rest[1:]
            continue
        key, delim, suffix = rest[1:].partition(")s")
        if not rest.startswith("(") or not delim or not key:
            raise InterpolationSyntaxError(option, section, "invalid percent interpolation")
        key = parser.optionxform(key)
        if key not in vars:
            raise InterpolationMissingOptionError(option, section, value, key)
        found = vars[key]
        result.append(_interpolate_basic(parser, section, key, found, vars, depth + 1))
        value = suffix
    return "".join(result)


class BasicInterpolation(Interpolation):
    def before_get(self, parser, section, option, value, defaults):
        return _interpolate_basic(parser, section, option, value, defaults, 1)

    def before_set(self, parser, section, option, value):
        remaining = value
        while "%" in remaining:
            _, _, remaining = remaining.partition("%")
            if remaining.startswith("%"):
                remaining = remaining[1:]
            elif remaining.startswith("(") and ")s" in remaining:
                remaining = remaining.partition(")s")[2]
            else:
                raise ValueError("invalid percent interpolation")
        return value


class LegacyInterpolation(Interpolation):
    def before_get(self, parser, section, option, value, defaults):
        for depth in range(MAX_INTERPOLATION_DEPTH):
            if "%(" not in value:
                return value
            try:
                value = value % defaults
            except KeyError as error:
                raise InterpolationMissingOptionError(option, section, value, error.args[0])
        raise InterpolationDepthError(option, section, value)


class ExtendedInterpolation(Interpolation):
    def before_get(self, parser, section, option, value, defaults):
        return self._expand(parser, section, option, value, defaults, 1)

    def _expand(self, parser, section, option, value, defaults, depth):
        if depth > MAX_INTERPOLATION_DEPTH:
            raise InterpolationDepthError(option, section, value)
        output = []
        while value:
            head, marker, tail = value.partition("$")
            output.append(head)
            if not marker:
                break
            if tail.startswith("$"):
                output.append("$")
                value = tail[1:]
                continue
            key, closing, value = tail[1:].partition("}")
            if not tail.startswith("{") or not closing or not key:
                raise InterpolationSyntaxError(option, section, "invalid dollar interpolation")
            scope, colon, name = key.partition(":")
            if colon:
                source = scope
                try:
                    variables = parser._items(source)
                except NoSectionError:
                    raise InterpolationMissingOptionError(option, section, tail, key)
            else:
                source, name, variables = section, key, defaults
            name = parser.optionxform(name)
            if name not in variables:
                raise InterpolationMissingOptionError(option, section, tail, key)
            output.append(self._expand(parser, source, name, variables[name], variables, depth + 1))
        return "".join(output)


class _MutableMapping:
    def get(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            return default

    def pop(self, key, default=_MISSING):
        try:
            value = self[key]
        except KeyError:
            if default is _MISSING:
                raise
            return default
        del self[key]
        return value

    def popitem(self):
        try:
            key = next(iter(self))
        except StopIteration:
            raise KeyError()
        value = self[key]
        del self[key]
        return key, value

    def clear(self):
        while True:
            try:
                self.popitem()
            except KeyError:
                return

    def setdefault(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            self[key] = default
            return default

    def update(self, other=(), /, **kwargs):
        if hasattr(other, "keys"):
            for key in other.keys():
                self[key] = other[key]
        else:
            for key, value in other:
                self[key] = value
        for key, value in kwargs.items():
            self[key] = value


class SectionProxy(_MutableMapping):
    def __init__(self, parser, name):
        self._parser = parser
        self._name = name

    @property
    def parser(self):
        return self._parser

    @property
    def name(self):
        return self._name

    def __repr__(self):
        return "<Section: " + self._name + ">"

    def __eq__(self, other):
        if hasattr(other, "items"):
            return dict(self.items()) == dict(other.items())
        return NotImplemented

    def __getitem__(self, key):
        if not self.parser.has_option(self.name, key):
            raise KeyError(key)
        return self.parser.get(self.name, key)

    def __setitem__(self, key, value):
        if not isinstance(key, str) or not isinstance(value, str) and (value is not None or not self.parser._allow_no_value):
            raise TypeError("option and value must be strings")
        self.parser.set(self.name, key, value)

    def __delitem__(self, key):
        if not self.parser.remove_option(self.name, key):
            raise KeyError(key)

    def __iter__(self):
        return iter(self.parser.options(self.name))

    def __len__(self):
        return len(self.parser.options(self.name))

    def __contains__(self, key):
        return self.parser.has_option(self.name, key)

    def keys(self):
        return list(self)

    def items(self):
        return [(key, self[key]) for key in self]

    def values(self):
        return [self[key] for key in self]

    def get(self, option, fallback=None, *, raw=False, vars=None):
        return self.parser.get(self.name, option, raw=raw, vars=vars, fallback=fallback)

    def getint(self, option, fallback=None, *, raw=False, vars=None):
        return self.parser.getint(self.name, option, raw=raw, vars=vars, fallback=fallback)

    def getfloat(self, option, fallback=None, *, raw=False, vars=None):
        return self.parser.getfloat(self.name, option, raw=raw, vars=vars, fallback=fallback)

    def getboolean(self, option, fallback=None, *, raw=False, vars=None):
        return self.parser.getboolean(self.name, option, raw=raw, vars=vars, fallback=fallback)

    def __getattr__(self, name):
        if name.startswith("get") and name[3:] in self.parser.converters:
            convert = getattr(self.parser, name)
            def get(option, fallback=None, *, raw=False, vars=None):
                return convert(self.name, option, raw=raw, vars=vars, fallback=fallback)
            return get
        raise AttributeError(name)


class RawConfigParser(_MutableMapping):
    NONSPACECRE = _re.compile('\\S', 0)
    OPTCRE = _re.compile('\n        (?P<option>                        # very permissive!\n            (?:(?!=|:)\\S)*             # non-delimiter non-whitespace\n            (?:(?:(?!=|:)\\s)+          # optionally more\n             (?:(?!=|:)\\S)+)*)         #   space-separated words\n        \\s*(?P<vi>=|:)\\s*              # any number of space/tab,\n                                           # followed by any of the\n                                           # allowed delimiters,\n                                           # followed by any space/tab\n        (?P<value>.*)$                     # everything up to eol\n        ', 64)
    OPTCRE_NV = _re.compile('\n        (?P<option>                        # very permissive!\n            (?:(?!=|:)\\S)*             # non-delimiter non-whitespace\n            (?:(?:(?!=|:)\\s)+          # optionally more\n             (?:(?!=|:)\\S)+)*)         #   space-separated words\n        \\s*(?:                             # any number of space/tab,\n        (?P<vi>=|:)\\s*                 # optionally followed by\n                                           # any of the allowed\n                                           # delimiters, followed by any\n                                           # space/tab\n        (?P<value>.*))?$                   # everything up to eol\n        ', 64)
    SECTCRE = _re.compile('\n        \\[                                 # [\n        (?P<header>.+)                     # very permissive!\n        \\]                                 # ]\n        ', 64)

    BOOLEAN_STATES = {"1": True, "yes": True, "true": True, "on": True,
                      "0": False, "no": False, "false": False, "off": False}

    def __init__(self, defaults=None, dict_type=dict, allow_no_value=False, *, delimiters=("=", ":"),
                 comment_prefixes=("#", ";"), inline_comment_prefixes=None, strict=True,
                 empty_lines_in_values=True, default_section=DEFAULTSECT, interpolation=None,
                 converters=None):
        self.default_section = default_section
        self._make = dict_type
        self._sections, self._defaults = dict_type(), dict_type()
        self._proxies = dict_type()
        self._allow_no_value = allow_no_value
        self._delimiters = tuple(delimiters)
        self._comments = tuple(comment_prefixes)
        self._inline = () if inline_comment_prefixes is None else tuple(inline_comment_prefixes)
        self._strict = strict
        self._empty_lines = empty_lines_in_values
        self._interpolation = Interpolation() if interpolation is None else interpolation
        self._converters = ConverterMapping(self)
        if converters:
            self._converters.update(converters)
        if defaults is not None:
            self.read_dict({self.default_section: defaults})

    def _converter(self, converter):
        def read(section, option, *, raw=False, vars=None, fallback=_MISSING):
            return self._converted(converter, section, option, raw, vars, fallback)
        return read

    @property
    def converters(self):
        return self._converters

    def read(self, filenames, encoding=None):
        if isinstance(filenames, str) or hasattr(filenames, "__fspath__"):
            filenames = [filenames]
        result = []
        for filename in filenames:
            try:
                with open(filename, encoding=encoding) as stream:
                    self.read_file(stream, source=str(filename))
            except OSError:
                continue
            result.append(str(filename))
        return result

    def readfp(self, fp, filename=None):
        return self.read_file(fp, filename)

    def keys(self):
        return list(self)

    def values(self):
        return [self[key] for key in self]

    def optionxform(self, optionstr):
        return optionstr.lower()

    def defaults(self):
        return self._defaults

    def sections(self):
        return list(self._sections)

    def add_section(self, section):
        if not isinstance(section, str):
            raise TypeError("section must be a string")
        if section == self.default_section:
            raise ValueError("invalid section name")
        if section in self._sections:
            raise DuplicateSectionError(section)
        self._sections[section] = self._make()

    def has_section(self, section):
        return section in self._sections

    def _section(self, section):
        if section == self.default_section:
            return self._defaults
        if section not in self._sections:
            raise NoSectionError(section)
        return self._sections[section]

    def _items(self, section, vars=None):
        section_data = self._section(section)
        items = self._defaults.copy()
        items.update(section_data)
        if vars is not None:
            for key, value in vars.items():
                items[self.optionxform(key)] = None if value is None else str(value)
        return items

    def options(self, section):
        return list(self._items(section))

    def has_option(self, section, option):
        if section != self.default_section and not self.has_section(section):
            return False
        return self.optionxform(option) in self._section(section) or self.optionxform(option) in self._defaults

    def get(self, section, option, *, raw=False, vars=None, fallback=_MISSING):
        try:
            data = self._items(section, vars)
            key = self.optionxform(option)
            if key not in data:
                raise NoOptionError(option, section)
            value = data[key]
        except (NoSectionError, NoOptionError):
            if fallback is _MISSING:
                raise
            return fallback
        if raw or value is None:
            return value
        return self._interpolation.before_get(self, section, key, value, data)

    def _converted(self, convert, section, option, raw, vars, fallback):
        try:
            value = self.get(section, option, raw=raw, vars=vars)
        except (NoSectionError, NoOptionError):
            if fallback is _MISSING:
                raise
            return fallback
        return convert(value)

    def getint(self, section, option, *, raw=False, vars=None, fallback=_MISSING):
        return self._converted(int, section, option, raw, vars, fallback)

    def getfloat(self, section, option, *, raw=False, vars=None, fallback=_MISSING):
        return self._converted(float, section, option, raw, vars, fallback)

    def _boolean(self, value):
        option = value.lower()
        if option not in self.BOOLEAN_STATES:
            raise ValueError("not a boolean: " + value)
        return self.BOOLEAN_STATES[option]

    def getboolean(self, section, option, *, raw=False, vars=None, fallback=_MISSING):
        return self._converted(self._boolean, section, option, raw, vars, fallback)

    def set(self, section, option, value=None):
        section_data = self._section(section if section else self.default_section)
        option = self.optionxform(option)
        if value is not None:
            value = self._interpolation.before_set(self, section, option, value)
        elif not self._allow_no_value:
            raise TypeError("option value must be a string")
        section_data[option] = value

    def remove_option(self, section, option):
        section_data = self._section(section)
        option = self.optionxform(option)
        if option not in section_data:
            return False
        del section_data[option]
        return True

    def remove_section(self, section):
        if section not in self._sections:
            return False
        del self._sections[section]
        self._proxies.pop(section, None)
        return True

    def items(self, section=_MISSING, raw=False, vars=None):
        if section is _MISSING:
            return [(name, self[name]) for name in self]
        return [(key, self.get(section, key, raw=raw, vars=vars)) for key in self.options(section)]

    def __getitem__(self, section):
        if section not in self:
            raise KeyError(section)
        if section not in self._proxies:
            self._proxies[section] = SectionProxy(self, section)
        return self._proxies[section]

    def __setitem__(self, section, options):
        if section in self and self[section] is options:
            return
        values = list(options.items())
        if section in self:
            self._section(section).clear()
        self.read_dict({section: dict(values)})

    def __delitem__(self, section):
        if section == self.default_section:
            raise ValueError("cannot remove default section")
        if not self.remove_section(section):
            raise KeyError(section)

    def popitem(self):
        for section in self._sections:
            value = self[section]
            self.remove_section(section)
            return section, value
        raise KeyError()

    def __contains__(self, section):
        return section == self.default_section or section in self._sections

    def __iter__(self):
        return iter([self.default_section] + self.sections())

    def __len__(self):
        return 1 + len(self._sections)

    def read_dict(self, dictionary, source="<dict>"):
        seen = set()
        for section, options in dictionary.items():
            section = str(section)
            if section not in self:
                self.add_section(section)
            for key, value in options.items():
                key = self.optionxform(str(key))
                pair = (section, key)
                if self._strict and pair in seen:
                    raise DuplicateOptionError(section, key, source)
                seen.add(pair)
                self.set(section, key, None if value is None else str(value))

    def read_string(self, string, source="<string>"):
        self.read_file(string.splitlines(True), source)

    def _strip_comment(self, line):
        for prefix in self._comments:
            if line.lstrip().startswith(prefix):
                return "", True
        cut = len(line)
        for prefix in self._inline:
            position = line.find(prefix)
            while position != -1:
                if position == 0 or line[position - 1].isspace():
                    cut = min(cut, position)
                    break
                position = line.find(prefix, position + len(prefix))
        return line[:cut].rstrip(), cut != len(line)

    def _split_option(self, content):
        position = len(content)
        marker = ""
        for delimiter in self._delimiters:
            found = content.find(delimiter)
            if 0 <= found < position:
                position, marker = found, delimiter
        if marker:
            return content[:position].rstrip(), content[position + len(marker):].strip()
        return content, None

    def read_file(self, f, source=None):
        source = getattr(f, "name", "<???>") if source is None else source
        seen_sections, seen_options = set(), set()
        section, option, indentation = None, None, 0
        collected = {}
        problem = None
        for lineno, raw in enumerate(f, 1):
            line, comment = self._strip_comment(raw)
            value = line.strip()
            if not value:
                if self._empty_lines and not comment and option is not None:
                    target = collected[(section, option)]
                    if target is not None:
                        target.append("")
                elif not self._empty_lines:
                    option = None
                continue
            indent = len(line) - len(line.lstrip())
            if section is not None and option is not None and indent > indentation:
                if collected[(section, option)] is None:
                    raise ParsingError(source)
                collected[(section, option)].append(value)
                continue
            indentation = indent
            if value.startswith("[") and "]" in value:
                name = value[1:value.rfind("]")]
                if self._strict and name in seen_sections:
                    raise DuplicateSectionError(name, source, lineno)
                if name not in self:
                    self.add_section(name)
                seen_sections.add(name)
                section, option = name, None
                continue
            if section is None:
                raise MissingSectionHeaderError(source, lineno, raw)
            name, string = self._split_option(value)
            if not name or (string is None and not self._allow_no_value):
                if problem is None:
                    problem = ParsingError(source)
                problem.append(lineno, repr(raw))
                continue
            option = self.optionxform(name)
            pair = (section, option)
            if self._strict and pair in seen_options:
                raise DuplicateOptionError(section, option, source, lineno)
            seen_options.add(pair)
            collected[pair] = None if string is None else [string]
        for pair, parts in collected.items():
            section, option = pair
            value = None if parts is None else "\n".join(parts).rstrip()
            self._section(section)[option] = value
        if problem is not None:
            raise problem

    def write(self, fp, space_around_delimiters=True):
        delimiter = self._delimiters[0]
        if space_around_delimiters:
            delimiter = " " + delimiter + " "
        sections = self.sections()
        if self._defaults:
            sections.insert(0, self.default_section)
        for section in sections:
            fp.write("[" + section + "]\n")
            for option, value in self._section(section).items():
                if value is None:
                    fp.write(option + "\n")
                else:
                    fp.write(option + delimiter + str(value).replace("\n", "\n\t") + "\n")
            fp.write("\n")


class ConfigParser(RawConfigParser):
    def __init__(self, *args, interpolation=_MISSING, **kwargs):
        if interpolation is _MISSING:
            interpolation = BasicInterpolation()
        super().__init__(*args, interpolation=interpolation, **kwargs)

    def set(self, section, option, value=None):
        if not isinstance(option, str) or (value is not None and not isinstance(value, str)):
            raise TypeError("option and value must be strings")
        super().set(section, option, value)



class ConverterMapping(_MutableMapping):
    GETTERCRE = _re.compile(r"^get(?P<name>.+)$")

    def __init__(self, parser):
        self._parser = parser
        self._data = {"int": None, "float": None, "boolean": None}

    def __getitem__(self, key):
        return self._data[key]

    def __setitem__(self, key, value):
        if not key or not isinstance(key, str) or not callable(value):
            raise ValueError("invalid converter")
        self._data[key] = value
        setattr(self._parser, "get" + key, self._parser._converter(value))

    def __delitem__(self, key):
        del self._data[key]
        if "get" + key in _instance_fields(self._parser):
            delattr(self._parser, "get" + key)

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def __contains__(self, key):
        return key in self._data

    def keys(self):
        return self._data.keys()

    def items(self):
        return self._data.items()

    def values(self):
        return self._data.values()
