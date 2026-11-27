import logging
import warnings
from io import StringIO
from pathlib import Path

record = logging.LogRecord("demo", logging.INFO, "demo.py", 7, "value=%02d", (3,), None, "run")
record.created = 0
record.msecs = 125.0
for style, fmt in [("%", "%(name)s/%(message)s"), ("{", "{levelname}: {message}"), ("$", "$name-$message")]:
    formatter = logging.Formatter(fmt, style=style)
    print(formatter.format(record), formatter.usesTime())
print(logging.Formatter("%(asctime)s", datefmt="%Y-%m-%d").format(record))
print(logging.Formatter("%(asctime)s").format(record))
print(logging.BufferingFormatter(logging.Formatter("%(message)s;")).format([record, record]))

old_factory = logging.getLogRecordFactory()
def factory(*args, **kwargs):
    record = old_factory(*args, **kwargs)
    record.tag = "factory"
    return record
logging.setLogRecordFactory(factory)
stream = StringIO()
handler = logging.StreamHandler(stream)
handler.name = "named"
handler.setFormatter(logging.Formatter("%(tag)s:%(name)s:%(message)s"))
logger = logging.getLogger("project")
logger.setLevel(logging.INFO)
logger.addHandler(handler)
logger.propagate = False
child = logger.getChild("child")
child.info("hello %s", "world")
print(stream.getvalue().strip())
print(logging.getHandlerByName("named") is handler, sorted(logging.getHandlerNames()))
print(sorted(x.name for x in logger.getChildren()))
adapter = logging.LoggerAdapter(child, {})
print(adapter.name, adapter.getEffectiveLevel(), adapter.hasHandlers())
logging.setLogRecordFactory(old_factory)
handler.close()
print(logging.getHandlerByName("named") is None)

class CustomLogger(logging.Logger):
    def tag(self):
        return "custom"
logging.setLoggerClass(CustomLogger)
print(logging.getLoggerClass() is CustomLogger, logging.getLogger("another").tag())
logging.setLoggerClass(logging.Logger)

path = Path("logging-virtual-fixture.txt")
try:
    f = logging.FileHandler(path, "w", encoding="utf-8", delay=True)
    print(f.stream is None)
    f.setFormatter(logging.Formatter("%(message)s"))
    f.handle(record)
    f.close()
    print(path.read_text(encoding="utf-8").strip())
finally:
    path.unlink()

capture = StringIO()
wh = logging.StreamHandler(capture)
wh.setFormatter(logging.Formatter("%(message)s"))
wl = logging.getLogger("py.warnings")
wl.setLevel(logging.WARNING)
wl.addHandler(wh)
wl.propagate = False
logging.captureWarnings(True)
warnings.warn_explicit("example", UserWarning, "no_actual_source.py", 3)
logging.captureWarnings(False)
print(capture.getvalue().strip())
