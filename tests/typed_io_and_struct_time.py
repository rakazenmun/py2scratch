import datetime
import inspect
import time
import types
import typing

t = time.struct_time((2024, 2, 29, 12, 34, 56, 3, 60, 0, "EST", -18000))
assert type(t) is time.struct_time and isinstance(t, tuple)
print(len(t), t.tm_year, t.tm_yday, t.tm_zone, t.tm_gmtoff, t.count(0), t.index(60))
print(repr(t), time.strftime("%Y-%m-%d %H:%M %z %Z", t))
utc = time.gmtime(0)
print(utc, utc.tm_zone, utc.tm_gmtoff, time.localtime(0).tm_zone)
print(time.strptime("2025-01-02 +0200", "%Y-%m-%d %z").tm_gmtoff)
print(datetime.date(2024, 2, 29).timetuple())

assert typing.get_origin(typing.IO[str]) is typing.IO
assert typing.get_args(typing.IO[str]) == (str,)
assert typing.get_args(types.get_original_bases(typing.BinaryIO)[0]) == (bytes,)
assert typing.get_args(types.get_original_bases(typing.TextIO)[0]) == (str,)
assert issubclass(typing.BinaryIO, typing.IO)
assert issubclass(typing.TextIO, typing.IO)
assert typing.IO.read.__isabstractmethod__
assert typing.get_type_hints(typing.IO.read)["return"] is typing.AnyStr
print(inspect.signature(typing.IO.read))
print(repr(typing.IO[str]))

class Reader(typing.IO[str]):
    def read(self, n=-1):
        return "sample"[:n] if n >= 0 else "sample"

assert Reader.__bases__ == (typing.IO,)
assert typing.get_args(types.get_original_bases(Reader)[0]) == (str,)
print(Reader().read(3), isinstance(Reader(), typing.IO))
