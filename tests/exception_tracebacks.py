import inspect
import sys
from types import TracebackType


def bottom():
    marker = "live local"
    return {}["missing"]


def middle():
    return bottom()


def capture():
    try:
        middle()
    except KeyError as error:
        typ, value, tb = sys.exc_info()
        assert typ is KeyError and value is error and error.__traceback__ is tb
        print(isinstance(tb, TracebackType), inspect.istraceback(tb))
        print([entry.function for entry in inspect.trace()])
        print(inspect.getframeinfo(tb.tb_next.tb_next).code_context[0].strip())
        print(tb.tb_frame is inspect.currentframe())
        return error


error = capture()
assert sys.exc_info() == (None, None, None)
the_trace = error.__traceback__
assert error.with_traceback(None) is error and error.__traceback__ is None
assert error.with_traceback(the_trace).__traceback__ is the_trace
manual = TracebackType(tb_next=None, tb_frame=the_trace.tb_frame, tb_lasti=5, tb_lineno=11)
print(manual.tb_next, manual.tb_frame.f_code.co_name, manual.tb_lasti, manual.tb_lineno)
manual.tb_next = the_trace
try:
    manual.tb_next = manual
except ValueError:
    print("cycle blocked")
try:
    error.with_traceback("invalid")
except TypeError:
    print("invalid traceback blocked")


class CustomError(ValueError):
    pass


custom = CustomError("sample")
CustomError.add_note(custom, "first")
ValueError.add_note(custom, "second")
assert CustomError.with_traceback(custom, manual) is custom
print(custom.__notes__, custom.__traceback__ is manual)
for i in range(400):
    temporary = [i, {i: i}, str(i)]
print(the_trace.tb_next.tb_next.tb_frame.f_locals["marker"])


class Observer:
    def __enter__(self):
        return self

    def __exit__(self, kind, value, tb):
        print(kind.__name__, value is sys.exception(), tb is value.__traceback__)
        return True


with Observer():
    raise IndexError("seen")


def reraise():
    try:
        bottom()
    except KeyError:
        raise


try:
    reraise()
except KeyError:
    print([entry.function for entry in inspect.trace()])


def abbreviated():
    try:
        bottom()
    except KeyError as error:
        error.__traceback__ = None
        raise


try:
    abbreviated()
except KeyError:
    print([entry.function for entry in inspect.trace()])

try:
    try:
        raise TypeError("inner")
    except TypeError as inner:
        raise ValueError("outer") from inner
except ValueError as outer:
    print(type(outer.__cause__).__name__, outer.__cause__ is outer.__context__, outer.__suppress_context__)

try:
    try:
        raise LookupError("context")
    except LookupError:
        raise RuntimeError("silent") from None
except RuntimeError as error:
    print(error.__cause__, type(error.__context__).__name__, error.__suppress_context__)
