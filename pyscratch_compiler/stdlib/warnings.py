import re as _re
import sys as _sys

filters = []
defaultaction = "default"
onceregistry = {}
_seen = set()
_recording = None


class WarningMessage:
    def __init__(self, message, category, filename, lineno, file=None, line=None, source=None):
        self.message, self.category = message, category
        self.filename, self.lineno = filename, lineno
        self.file, self.line, self.source = file, line, source


def formatwarning(message, category, filename, lineno, line=None):
    result = filename + ":" + str(lineno) + ": " + category.__name__ + ": " + str(message) + "\n"
    return result + ("  " + line.strip() + "\n" if line else "")


def showwarning(message, category, filename, lineno, file=None, line=None):
    stream = _sys.stdout if file is None else file
    stream.write(formatwarning(message, category, filename, lineno, line))


def _add_filter(record, append):
    if not append:
        if record in filters:
            filters.pop(filters.index(record))
        filters.insert(0, record)
    elif record not in filters:
        filters.append(record)
    _seen.clear()


def filterwarnings(action, message="", category=Warning, module="", lineno=0, append=False):
    if action not in ("error", "ignore", "always", "default", "module", "once"):
        raise AssertionError("invalid warning action")
    if not issubclass(category, Warning):
        raise AssertionError("category must be a Warning subclass")
    if lineno < 0:
        raise AssertionError("line number must be nonnegative")
    message_pattern = _re.compile(message, _re.IGNORECASE) if message else None
    module_pattern = _re.compile(module) if module else None
    _add_filter((action, message_pattern, category, module_pattern, lineno), append)


def simplefilter(action, category=Warning, lineno=0, append=False):
    filterwarnings(action, category=category, lineno=lineno, append=append)


def resetwarnings():
    filters.clear()
    _seen.clear()


def warn_explicit(message, category, filename, lineno, module=None, registry=None, module_globals=None, source=None):
    if isinstance(message, Warning):
        category, warning = type(message), message
        message = str(message)
    else:
        warning = category(message)
    module = filename.removesuffix(".py") if module is None else module
    action = defaultaction
    for candidate, pattern, kind, module_pattern, line in filters:
        if issubclass(category, kind) and (line == 0 or line == lineno) and (pattern is None or pattern.match(message)) and (module_pattern is None or module_pattern.match(module)):
            action = candidate
            break
    if action == "ignore":
        return
    if action == "error":
        raise warning
    if action == "once":
        key = (message, category)
        if key in onceregistry:
            return
        onceregistry[key] = True
    elif action in ("default", "module"):
        key = (message, category, 0 if action == "module" else lineno)
        if registry is not None:
            if key in registry:
                return
            registry[key] = True
        else:
            global_key = (module, key)
            if global_key in _seen:
                return
            _seen.add(global_key)
    if _recording is not None:
        _recording.append(WarningMessage(warning, category, filename, lineno, source=source))
    else:
        showwarning(warning, category, filename, lineno)


def warn(message, category=None, stacklevel=1, source=None, *, skip_file_prefixes=()):
    category = type(message) if isinstance(message, Warning) else category or UserWarning
    warn_explicit(message, category, "<scratch>", 0, "__main__", source=source)


class catch_warnings:
    def __init__(self, *, record=False, module=None, action=None, category=Warning, lineno=0, append=False):
        self._record = record
        self._action = action
        self._category = category
        self._lineno, self._append = lineno, append

    def __enter__(self):
        global filters, _recording
        self._filters = filters
        self._recording = _recording
        filters = filters.copy()
        _seen.clear()
        if self._action is not None:
            simplefilter(self._action, self._category, self._lineno, self._append)
        if self._record:
            _recording = []
            return _recording
        return None

    def __exit__(self, exc_type, exc_value, traceback):
        global filters, _recording
        filters = self._filters
        _recording = self._recording
        _seen.clear()
        return False


filterwarnings("default", category=DeprecationWarning, module="__main__")
simplefilter("ignore", DeprecationWarning, append=True)
simplefilter("ignore", PendingDeprecationWarning, append=True)
simplefilter("ignore", ImportWarning, append=True)
simplefilter("ignore", ResourceWarning, append=True)
