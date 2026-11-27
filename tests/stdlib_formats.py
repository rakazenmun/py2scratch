from array import array
import calendar
import codecs
import configparser
import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, Inexact, ROUND_HALF_UP, localcontext
from difflib import SequenceMatcher, unified_diff
from io import StringIO
import math
import struct

fields = struct.Struct(">bH2sefd")
packed = fields.pack(-2, 65535, b"ok", 1.5, 0.125, -3.25)
print(packed.hex(), fields.unpack(packed))
assert packed == bytes.fromhex("feffff6f6b3e003e000000c00a000000000000")
assert struct.pack("<Q", 2**64 - 1) == b"\xff" * 8
assert struct.unpack(">e", b"\x00\x01") == (2**-24,)
assert math.copysign(1.0, struct.unpack(">d", bytes.fromhex("8000000000000000"))[0]) == -1
assert struct.calcsize("@bi") == 8
assert list(struct.iter_unpack(">h", b"\x00\x01\xff\xfe")) == [(1,), (-2,)]
try:
    struct.pack(">b", 128)
except struct.error:
    print("struct range checked")

arr = array("H", [1, 0x1234])
original = arr.tobytes()
arr.byteswap()
assert arr.tolist() == [256, 0x3412]
arr.frombytes(original)
print(arr.tolist(), arr[1:].tobytes().hex(), arr.typecode, arr.itemsize)
assert array("f", [1.5, -0.25]).tolist() == [1.5, -0.25]

decoder = codecs.getincrementaldecoder("utf-8")()
assert decoder.decode(b"\xf0\x9f") == ""
assert decoder.decode(b"\x99\x82") == "🙂"
assert decoder.decode(b"", True) == ""
print(codecs.getencoder("latin-1")("Café"), codecs.decode(b"61", "hex"))

output = StringIO(newline="")
writer = csv.DictWriter(output, ["name", "score"], lineterminator="\n")
writer.writeheader()
writer.writerows([{"name": 'A "quoted", name\nsecond line', "score": 7}, {"name": "B"}])
output.seek(0)
reader = csv.DictReader(output)
print(next(reader), next(reader), reader.line_num)
assert next(reader, None) is None
assert list(csv.reader(['a;"b;c";d'], delimiter=";")) == [["a", "b;c", "d"]]
try:
    list(csv.reader(['"not closed'], strict=True))
except csv.Error:
    print("csv rejected incomplete quote")

options = configparser.ConfigParser(interpolation=configparser.ExtendedInterpolation())
options.read_string("[src]\nRoot = /demo\n[build]\npath = ${src:root}/releases\nactive = YES\ncount = 15\n")
print(options["build"]["path"], options.getboolean("build","active"), options["build"].getint("count"))
assert options.getint("build", "missing", fallback=12) == 12
try:
    options.read_string("[collision]\nName=x\nname=y\n")
except configparser.DuplicateOptionError as error:
    print(error.section, error.option, error.lineno)

day = date.fromisocalendar(2020, 53, 7)
print(day, tuple(day.isocalendar()), day.strftime("%A %b %d"))
assert day == date.fromisoformat("20210103")
assert (date(2028, 3, 1) - date(2028, 2, 28)).days == 2
when = datetime.fromisoformat("2028-02-29T23:55:00+05:30")
print(when.isoformat(), (when + timedelta(minutes=10)).isoformat(), when.strftime("%z"))
assert when.utcoffset() == timedelta(hours=5, minutes=30)
assert datetime(1970, 1, 1, 0, 0, 1, tzinfo=timezone.utc).timestamp() == 1.0
assert timedelta(days=1) / 2 == timedelta(hours=12)
assert calendar.monthrange(1900, 2)[1] == 28 and calendar.monthrange(2000, 2)[1] == 29
print(calendar.monthcalendar(2028, 2)[0], calendar.weekheader(2))

with localcontext(prec=6, rounding=ROUND_HALF_UP) as ctx:
    v = Decimal("1.00") / Decimal(7)
    assert ctx.flags[Inexact]
    print(v, Decimal("12.345").quantize(Decimal(".01")), (Decimal("3.00") / Decimal(2)))
    assert Decimal("1.250").normalize().as_integer_ratio() == (5, 4)
assert Decimal("0.10") * Decimal("3") == Decimal(".30")

matcher = SequenceMatcher(None, "abcd", "abXYd")
print(matcher.get_opcodes(), matcher.ratio())
print(list(unified_diff(["a\n", "b\n"], ["a\n", "c\n"], fromfile="old", tofile="new")))
