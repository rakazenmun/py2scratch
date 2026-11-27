import sys as _sys

CRITICAL = FATAL = 50
ERROR = 40
WARNING = WARN = 30
INFO = 20
DEBUG = 10
NOTSET = 0
BASIC_FORMAT = "%(levelname)s:%(name)s:%(message)s"
_level_names = {CRITICAL: "CRITICAL", ERROR: "ERROR", WARNING: "WARNING", INFO: "INFO", DEBUG: "DEBUG", NOTSET: "NOTSET"}
_name_levels = {name: level for level, name in _level_names.items()}
_name_levels.update({"WARN": WARNING, "FATAL": FATAL})


def addLevelName(level, levelName):
    _level_names[level] = levelName
    _name_levels[levelName] = level


def getLevelName(level):
    if level in _level_names:
        return _level_names[level]
    if level in _name_levels:
        return _name_levels[level]
    return "Level " + str(level)


def getLevelNamesMapping():
    return dict(_name_levels)


def _level(value):
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value in _name_levels:
        return _name_levels[value]
    raise ValueError("unknown logging level")


def _percent(template, args):
    result = ""
    offset, index = 0, 0
    while offset < len(template):
        char = template[offset]
        offset += 1
        if char != "%":
            result += char
            continue
        if offset < len(template) and template[offset] == "%":
            result += "%"
            offset += 1
            continue
        if offset < len(template) and template[offset] == "(":
            end = template.find(")", offset)
            if end < 0:
                raise ValueError("invalid logging format")
            value = args[template[offset + 1:end]]
            offset = end + 1
        else:
            value = args[index]
            index += 1
        start = offset
        while offset < len(template) and template[offset] in "0123456789.-+# ":
            offset += 1
        if offset >= len(template):
            raise ValueError("incomplete logging format")
        spec, kind = template[start:offset], template[offset]
        offset += 1
        if kind == "s":
            text = str(value)
        elif kind == "r":
            text = repr(value)
        elif kind in "diu":
            text = str(int(value))
        elif kind in "xXo":
            text = format(int(value), kind)
        elif kind == "f":
            precision = int(spec[spec.find(".") + 1:]) if "." in spec else 6
            scale = 10 ** precision
            rounded = round(abs(float(value)) * scale)
            whole, fraction = divmod(rounded, scale)
            text = ("-" if value < 0 else "") + str(whole)
            if precision:
                text += "." + str(fraction).zfill(precision)
            spec = spec[:spec.find(".")] if "." in spec else spec
        else:
            raise NotImplementedError("unsupported percent format")
        width = int(spec) if spec and (spec.isdecimal() or spec[0] == "-" and spec[1:].isdecimal()) else 0
        if width > 0:
            text = text.rjust(width, "0" if spec.startswith("0") else " ")
        elif width < 0:
            text = text.ljust(-width)
        result += text
    return result


class LogRecord:
    def __init__(self, name, level, pathname, lineno, msg, args, exc_info, func=None, sinfo=None, **kwargs):
        self.name = name
        self.levelno = level
        self.levelname = getLevelName(level)
        self.pathname = pathname
        self.filename = pathname.rsplit("/", 1)[-1]
        self.module = self.filename.rsplit(".", 1)[0]
        self.lineno = lineno
        self.msg, self.args = msg, args
        self.exc_info, self.funcName, self.stack_info = exc_info, func, sinfo
        for key, value in kwargs.items():
            setattr(self, key, value)

    def getMessage(self):
        if not self.args:
            return str(self.msg)
        args = self.args[0] if len(self.args) == 1 and isinstance(self.args[0], dict) else self.args
        return _percent(str(self.msg), args)


class Formatter:
    def __init__(self, fmt=None, datefmt=None, style="%", validate=True, *, defaults=None):
        if style != "%":
            raise NotImplementedError("logging formatter supports percent style")
        self._fmt = fmt if fmt is not None else "%(message)s"
        self.datefmt = datefmt
        self.defaults = {} if defaults is None else dict(defaults)

    def format(self, record):
        record.message = record.getMessage()
        values = dict(self.defaults)
        values.update(_instance_fields(record))
        return _percent(self._fmt, values)


class Filter:
    def __init__(self, name=""):
        self.name = name

    def filter(self, record):
        return not self.name or record.name == self.name or record.name.startswith(self.name + ".")


class Filterer:
    def __init__(self):
        self.filters = []

    def addFilter(self, filter):
        if filter not in self.filters:
            self.filters.append(filter)

    def removeFilter(self, filter):
        if filter in self.filters:
            self.filters.pop(self.filters.index(filter))

    def filter(self, record):
        for rule in self.filters:
            value = rule.filter(record) if hasattr(rule, "filter") else rule(record)
            if not value:
                return False
            if isinstance(value, LogRecord):
                record = value
        return record


_default_formatter = Formatter()


class Handler(Filterer):
    def __init__(self, level=NOTSET):
        super().__init__()
        self.level = _level(level)
        self.formatter = None

    def setLevel(self, level):
        self.level = _level(level)

    def setFormatter(self, formatter):
        self.formatter = formatter

    def format(self, record):
        return (self.formatter or _default_formatter).format(record)

    def emit(self, record):
        raise NotImplementedError("emit must be implemented")

    def handle(self, record):
        record = self.filter(record)
        if record:
            self.emit(record)
        return record

    def flush(self):
        pass

    def close(self):
        pass


class StreamHandler(Handler):
    terminator = "\n"

    def __init__(self, stream=None):
        super().__init__()
        self.stream = _sys.stdout if stream is None else stream

    def emit(self, record):
        self.stream.write(self.format(record) + self.terminator)
        self.flush()

    def flush(self):
        if hasattr(self.stream, "flush"):
            self.stream.flush()

    def setStream(self, stream):
        if stream is self.stream:
            return None
        self.flush()
        previous = self.stream
        self.stream = stream
        return previous


class NullHandler(Handler):
    def emit(self, record):
        pass


class Logger(Filterer):
    def __init__(self, name, level=NOTSET):
        super().__init__()
        self.name = name
        self.level = _level(level)
        self.handlers = []
        self.parent = None
        self.propagate = True
        self.disabled = False

    def setLevel(self, level):
        self.level = _level(level)

    def getEffectiveLevel(self):
        logger = self
        while logger is not None:
            if logger.level:
                return logger.level
            logger = logger.parent
        return NOTSET

    def isEnabledFor(self, level):
        return not self.disabled and level > _disabled_level and level >= self.getEffectiveLevel()

    def addHandler(self, handler):
        if handler not in self.handlers:
            self.handlers.append(handler)

    def removeHandler(self, handler):
        if handler in self.handlers:
            self.handlers.pop(self.handlers.index(handler))

    def hasHandlers(self):
        logger = self
        while logger is not None:
            if logger.handlers:
                return True
            logger = logger.parent if logger.propagate else None
        return False

    def handle(self, record):
        if self.disabled:
            return
        record = self.filter(record)
        if not record:
            return
        logger = self
        found = False
        while logger is not None:
            for handler in logger.handlers:
                found = True
                if record.levelno >= handler.level:
                    handler.handle(record)
            logger = logger.parent if logger.propagate else None
        if not found and lastResort is not None and record.levelno >= lastResort.level:
            lastResort.handle(record)

    def log(self, level, msg, *args, **kwargs):
        if not isinstance(level, int):
            raise TypeError("level must be an integer")
        if self.isEnabledFor(level):
            record = LogRecord(self.name, level, "<scratch>", 0, msg, args, kwargs.get("exc_info"))
            for name, value in kwargs.get("extra", {}).items():
                if hasattr(record, name):
                    raise KeyError("cannot overwrite LogRecord attribute")
                setattr(record, name, value)
            self.handle(record)

    def debug(self, msg, *args, **kwargs):
        self.log(DEBUG, msg, *args, **kwargs)

    def info(self, msg, *args, **kwargs):
        self.log(INFO, msg, *args, **kwargs)

    def warning(self, msg, *args, **kwargs):
        self.log(WARNING, msg, *args, **kwargs)

    warn = warning

    def error(self, msg, *args, **kwargs):
        self.log(ERROR, msg, *args, **kwargs)

    def critical(self, msg, *args, **kwargs):
        self.log(CRITICAL, msg, *args, **kwargs)

    fatal = critical

    def exception(self, msg, *args, exc_info=True, **kwargs):
        self.error(msg, *args, exc_info=exc_info, **kwargs)

    def getChild(self, suffix):
        return getLogger(suffix if self is root else self.name + "." + suffix)


root = Logger("root", WARNING)
_loggers = {}
_disabled_level = NOTSET
lastResort = StreamHandler()
lastResort.setLevel(WARNING)


def getLogger(name=None):
    if not name or name == "root":
        return root
    if name not in _loggers:
        logger = Logger(name)
        _loggers[name] = logger
        for current in _loggers.values():
            parent = current.name.rpartition(".")[0]
            while parent and parent not in _loggers:
                parent = parent.rpartition(".")[0]
            current.parent = _loggers[parent] if parent else root
    return _loggers[name]


def disable(level=CRITICAL):
    global _disabled_level
    _disabled_level = _level(level)


def basicConfig(**kwargs):
    if kwargs.get("force", False):
        for handler in root.handlers:
            handler.close()
        root.handlers = []
    if root.handlers:
        return
    if "filename" in kwargs:
        raise NotImplementedError("filesystem logging is unavailable")
    handlers = kwargs.get("handlers")
    if handlers is None:
        handlers = [StreamHandler(kwargs.get("stream"))]
    formatter = Formatter(kwargs.get("format", BASIC_FORMAT), kwargs.get("datefmt"), kwargs.get("style", "%"))
    for handler in handlers:
        if handler.formatter is None:
            handler.setFormatter(formatter)
        root.addHandler(handler)
    if "level" in kwargs:
        root.setLevel(kwargs["level"])


def _root_log(level, msg, args, kwargs):
    if not root.handlers:
        basicConfig()
    root.log(level, msg, *args, **kwargs)


def log(level, msg, *args, **kwargs):
    _root_log(level, msg, args, kwargs)


def debug(msg, *args, **kwargs):
    _root_log(DEBUG, msg, args, kwargs)


def info(msg, *args, **kwargs):
    _root_log(INFO, msg, args, kwargs)


def warning(msg, *args, **kwargs):
    _root_log(WARNING, msg, args, kwargs)


warn = warning


def error(msg, *args, **kwargs):
    _root_log(ERROR, msg, args, kwargs)


def critical(msg, *args, **kwargs):
    _root_log(CRITICAL, msg, args, kwargs)


fatal = critical


def exception(msg, *args, exc_info=True, **kwargs):
    error(msg, *args, exc_info=exc_info, **kwargs)


def shutdown():
    for logger in [root] + list(_loggers.values()):
        for handler in logger.handlers:
            handler.flush()
            handler.close()


class LoggerAdapter:
    def __init__(self, logger, extra=None):
        self.logger = logger
        self.extra = extra if extra is not None else {}

    def process(self, msg, kwargs):
        kwargs["extra"] = self.extra
        return msg, kwargs

    def log(self, level, msg, *args, **kwargs):
        msg, kwargs = self.process(msg, kwargs)
        self.logger.log(level, msg, *args, **kwargs)

    def debug(self, msg, *args, **kwargs):
        self.log(DEBUG, msg, *args, **kwargs)

    def info(self, msg, *args, **kwargs):
        self.log(INFO, msg, *args, **kwargs)

    def warning(self, msg, *args, **kwargs):
        self.log(WARNING, msg, *args, **kwargs)

    def error(self, msg, *args, **kwargs):
        self.log(ERROR, msg, *args, **kwargs)

    def critical(self, msg, *args, **kwargs):
        self.log(CRITICAL, msg, *args, **kwargs)
