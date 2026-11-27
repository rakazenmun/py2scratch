import sys as _sys
import time as _time
import posixpath as _path
from string import Template as _Template

CRITICAL = FATAL = 50
ERROR = 40
WARNING = WARN = 30
INFO = 20
DEBUG = 10
NOTSET = 0
BASIC_FORMAT = "%(levelname)s:%(name)s:%(message)s"
_level_names = {CRITICAL: "CRITICAL", ERROR: "ERROR", WARNING: "WARNING", INFO: "INFO", DEBUG: "DEBUG", NOTSET: "NOTSET"}
_name_levels = {name: level for level, name in _level_names.items()}
_start_time = _time.time()
raiseExceptions = True
logThreads = True
logProcesses = True
logMultiprocessing = True
logAsyncioTasks = True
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


class LogRecord:
    def __init__(self, name, level, pathname, lineno, msg, args, exc_info, func=None, sinfo=None, **kwargs):
        self.name = name
        self.levelno = level
        self.levelname = getLevelName(level)
        self.pathname = pathname
        self.filename = pathname.replace("\\", "/").rsplit("/", 1)[-1]
        self.module = self.filename.rsplit(".", 1)[0]
        self.lineno = lineno
        if args and len(args) == 1 and isinstance(args[0], dict) and args[0]:
            args = args[0]
        self.msg, self.args = msg, args
        self.exc_info, self.funcName, self.stack_info = exc_info, func, sinfo
        self.created = _time.time()
        self.msecs = int((self.created - int(self.created)) * 1000) + 0.0
        self.relativeCreated = (self.created - _start_time) * 1000
        self.thread = 0 if logThreads else None
        self.threadName = "MainThread" if logThreads else None
        self.process = 0 if logProcesses else None
        self.processName = "MainProcess" if logMultiprocessing else None
        self.taskName = None
        self.exc_text = None
        for key, value in kwargs.items():
            setattr(self, key, value)

    def getMessage(self):
        if not self.args:
            return str(self.msg)
        if isinstance(self.args, dict):
            return str(self.msg) % self.args
        return str(self.msg) % self.args

    def __repr__(self):
        return "<LogRecord: " + self.name + ", " + str(self.levelno) + ", " + self.pathname + ", " + str(self.lineno) + ", " + repr(self.msg) + ">"


class Formatter:
    converter = staticmethod(_time.localtime)
    default_time_format = "%Y-%m-%d %H:%M:%S"
    default_msec_format = "%s,%03d"

    def __init__(self, fmt=None, datefmt=None, style="%", validate=True, *, defaults=None):
        if style not in ("%", "{", "$"):
            raise ValueError("Style must be one of: %,{,$")
        formats = {"%": "%(message)s", "{": "{message}", "$": "$message"}
        self._style = style
        self._fmt = fmt if fmt else formats[style]
        self.datefmt = datefmt
        self.defaults = {} if defaults is None else dict(defaults)
        if validate:
            if style == "%" and "%(" not in self._fmt or style == "{" and "{" not in self._fmt or style == "$" and "$" not in self._fmt:
                raise ValueError("invalid format for selected style")

    def usesTime(self):
        if self._style == "%":
            return "%(asctime)" in self._fmt
        if self._style == "{":
            return "{asctime" in self._fmt
        return "$asctime" in self._fmt or "${asctime}" in self._fmt

    def formatTime(self, record, datefmt=None):
        converted = self.converter(record.created)
        if datefmt:
            return _time.strftime(datefmt, converted)
        value = _time.strftime(self.default_time_format, converted)
        if self.default_msec_format:
            value = self.default_msec_format % (value, record.msecs)
        return value

    def formatException(self, ei):
        kind, value, traceback = ei
        return kind.__name__ + ": " + str(value)

    def formatStack(self, stack_info):
        return stack_info

    def formatMessage(self, record):
        values = dict(self.defaults)
        values.update(_instance_fields(record))
        try:
            if self._style == "%":
                return self._fmt % values
            if self._style == "{":
                return self._fmt.format_map(values)
            return _Template(self._fmt).substitute(values)
        except KeyError as error:
            raise ValueError("Formatting field not found in record: " + repr(error))

    def format(self, record):
        record.message = record.getMessage()
        if self.usesTime():
            record.asctime = self.formatTime(record, self.datefmt)
        result = self.formatMessage(record)
        if record.exc_info and record.exc_info[0] is not None:
            if not record.exc_text:
                record.exc_text = self.formatException(record.exc_info)
        if record.exc_text:
            if not result.endswith("\n"):
                result += "\n"
            result += record.exc_text
        if record.stack_info:
            if not result.endswith("\n"):
                result += "\n"
            result += self.formatStack(record.stack_info)
        return result


class BufferingFormatter:
    def __init__(self, linefmt=None):
        self.linefmt = _default_formatter if linefmt is None else linefmt

    def formatHeader(self, records):
        return ""

    def formatFooter(self, records):
        return ""

    def format(self, records):
        if not records:
            return ""
        return self.formatHeader(records) + "".join(self.linefmt.format(record) for record in records) + self.formatFooter(records)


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
_handlers = {}
_handler_list = []
_log_record_factory = LogRecord


def setLogRecordFactory(factory):
    global _log_record_factory
    _log_record_factory = factory


def getLogRecordFactory():
    return _log_record_factory


def makeLogRecord(dict):
    record = _log_record_factory(None, 0, "", 0, "", (), None, None)
    for name, value in dict.items():
        setattr(record, name, value)
    return record


def getHandlerByName(name):
    return _handlers.get(name)


def getHandlerNames():
    return frozenset(_handlers)


class Handler(Filterer):
    def __init__(self, level=NOTSET):
        super().__init__()
        self.level = _level(level)
        self.formatter = None
        self._name = None
        self._closed = False
        self.createLock()
        _handler_list.append(self)

    def createLock(self):
        self.lock = None

    def acquire(self):
        if self.lock is not None:
            self.lock.acquire()

    def release(self):
        if self.lock is not None:
            self.lock.release()

    def get_name(self):
        return self._name

    def set_name(self, name):
        if self._name in _handlers and _handlers[self._name] is self:
            del _handlers[self._name]
        self._name = name
        if name is not None:
            _handlers[name] = self

    name = property(get_name, set_name)

    def handleError(self, record):
        if raiseExceptions:
            kind, value, traceback = _sys.exc_info()
            if value is not None:
                _sys.stderr.write("--- Logging error ---\n" + kind.__name__ + ": " + str(value) + "\n")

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
            self.acquire()
            try:
                self.emit(record)
            finally:
                self.release()
        return record

    def flush(self):
        pass

    def close(self):
        self._closed = True
        if self._name in _handlers and _handlers[self._name] is self:
            del _handlers[self._name]


class StreamHandler(Handler):
    terminator = "\n"

    def __init__(self, stream=None):
        super().__init__()
        self.stream = _sys.stderr if stream is None else stream

    def emit(self, record):
        try:
            self.stream.write(self.format(record) + self.terminator)
            self.flush()
        except RecursionError:
            raise
        except Exception:
            self.handleError(record)

    def flush(self):
        self.acquire()
        try:
            if self.stream is not None and hasattr(self.stream, "flush"):
                self.stream.flush()
        finally:
            self.release()

    def setStream(self, stream):
        if stream is self.stream:
            return None
        self.flush()
        previous = self.stream
        self.stream = stream
        return previous


class FileHandler(StreamHandler):
    def __init__(self, filename, mode="a", encoding=None, delay=False, errors=None):
        self.baseFilename = _path.abspath(filename)
        self.mode, self.encoding, self.errors = mode, encoding, errors
        self.delay = delay
        Handler.__init__(self)
        self.stream = None if delay else self._open()

    def _open(self):
        return open(self.baseFilename, self.mode, encoding=self.encoding, errors=self.errors)

    def emit(self, record):
        if self.stream is None:
            if self.mode == "w" and self._closed:
                return
            self.stream = self._open()
        super().emit(record)

    def close(self):
        self.acquire()
        try:
            if self.stream is not None:
                self.flush()
                stream = self.stream
                self.stream = None
                stream.close()
        finally:
            Handler.close(self)
            self.release()


class NullHandler(Handler):
    def handle(self, record):
        pass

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
        self.callHandlers(record)

    def callHandlers(self, record):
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

    def findCaller(self, stack_info=False, stacklevel=1):
        return "(unknown file)", 0, "(unknown function)", None

    def makeRecord(self, name, level, fn, lno, msg, args, exc_info, func=None, extra=None, sinfo=None):
        record = _log_record_factory(name, level, fn, lno, msg, args, exc_info, func, sinfo)
        for key, value in (extra or {}).items():
            if key in ("message", "asctime") or hasattr(record, key):
                raise KeyError("Attempt to overwrite " + repr(key) + " in LogRecord")
            setattr(record, key, value)
        return record

    def log(self, level, msg, *args, **kwargs):
        if not isinstance(level, int):
            raise TypeError("level must be an integer")
        if self.isEnabledFor(level):
            fn, lno, func, sinfo = self.findCaller(kwargs.get("stack_info", False), kwargs.get("stacklevel", 1))
            exc_info = kwargs.get("exc_info")
            if isinstance(exc_info, BaseException):
                exc_info = (type(exc_info), exc_info, None)
            elif exc_info and not isinstance(exc_info, tuple):
                exc_info = _sys.exc_info()
            record = self.makeRecord(self.name, level, fn, lno, msg, args, exc_info, func, kwargs.get("extra"), sinfo)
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

    def getChildren(self):
        return set(logger for logger in _loggers.values() if logger.parent is self)


_logger_class = Logger


def setLoggerClass(klass):
    global _logger_class
    if not issubclass(klass, Logger):
        raise TypeError("logger class must derive from Logger")
    _logger_class = klass


def getLoggerClass():
    return _logger_class


root = Logger("root", WARNING)
_loggers = {}
_disabled_level = NOTSET
lastResort = StreamHandler()
lastResort.setLevel(WARNING)


def getLogger(name=None):
    if not name or name == "root":
        return root
    if name not in _loggers:
        logger = _logger_class(name)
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
    if kwargs.pop("force", False):
        for handler in list(root.handlers):
            root.removeHandler(handler)
            handler.close()
    if root.handlers:
        return
    handlers = kwargs.pop("handlers", None)
    filename = kwargs.pop("filename", None)
    stream = kwargs.pop("stream", None)
    filemode = kwargs.pop("filemode", "a")
    encoding = kwargs.pop("encoding", None)
    errors = kwargs.pop("errors", "backslashreplace")
    if filename is not None and stream is not None or handlers is not None and (filename is not None or stream is not None):
        raise ValueError("incompatible basicConfig arguments")
    style = kwargs.pop("style", "%")
    formats = {"%": BASIC_FORMAT, "{": "{levelname}:{name}:{message}", "$": "${levelname}:${name}:${message}"}
    if style not in formats:
        raise ValueError("invalid style")
    formatter = Formatter(kwargs.pop("format", formats[style]), kwargs.pop("datefmt", None), style)
    level = kwargs.pop("level", None)
    if kwargs:
        raise ValueError("Unrecognised argument(s): " + ", ".join(kwargs))
    if handlers is None:
        if filename is not None:
            handlers = [FileHandler(filename, filemode, encoding, errors=errors)]
        else:
            handlers = [StreamHandler(stream)]
    for handler in handlers:
        if handler.formatter is None:
            handler.setFormatter(formatter)
        root.addHandler(handler)
    if level is not None:
        root.setLevel(level)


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


def shutdown(handlerList=None):
    for handler in reversed(_handler_list if handlerList is None else handlerList):
        try:
            handler.acquire()
            try:
                handler.flush()
                handler.close()
            finally:
                handler.release()
        except (OSError, ValueError):
            if raiseExceptions:
                raise


class Manager:
    def __init__(self, rootnode):
        self.root = rootnode
        self.loggerDict = _loggers

    @property
    def disable(self):
        return _disabled_level

    @disable.setter
    def disable(self, value):
        disable(value)

    def getLogger(self, name):
        return getLogger(name)

    def setLoggerClass(self, klass):
        setLoggerClass(klass)

    def setLogRecordFactory(self, factory):
        setLogRecordFactory(factory)


Logger.root = root
Logger.manager = Manager(root)
_saved_showwarning = None


def _showwarning(message, category, filename, lineno, file=None, line=None):
    if file is not None:
        if _saved_showwarning is not None:
            _saved_showwarning(message, category, filename, lineno, file, line)
        return
    import warnings
    text = warnings.formatwarning(message, category, filename, lineno, line)
    logger = getLogger("py.warnings")
    if not logger.handlers:
        logger.addHandler(NullHandler())
    logger.warning("%s", text)


def captureWarnings(capture):
    global _saved_showwarning
    import warnings
    if capture and _saved_showwarning is None:
        _saved_showwarning = warnings.showwarning
        warnings.showwarning = _showwarning
    elif not capture and _saved_showwarning is not None:
        warnings.showwarning = _saved_showwarning
        _saved_showwarning = None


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

    warn = warning

    def exception(self, msg, *args, exc_info=True, **kwargs):
        self.log(ERROR, msg, *args, exc_info=exc_info, **kwargs)

    def isEnabledFor(self, level):
        return self.logger.isEnabledFor(level)

    def setLevel(self, level):
        self.logger.setLevel(level)

    def getEffectiveLevel(self):
        return self.logger.getEffectiveLevel()

    def hasHandlers(self):
        return self.logger.hasHandlers()

    @property
    def name(self):
        return self.logger.name

    @property
    def manager(self):
        return self.logger.manager

    @manager.setter
    def manager(self, value):
        self.logger.manager = value
