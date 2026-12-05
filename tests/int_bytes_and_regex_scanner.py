import calendar
import inspect
import re


class Width:
    def __index__(self):
        return 3


class ByteSource:
    def __bytes__(self):
        return b"\xfe\xff"


for value, width, order, signed in [(0, 0, "big", True), (-1, 0, "big", True), (-129, 3, "little", True),
                                     (65535, Width(), "big", False), (2**79 + 21, 11, "little", False)]:
    data = int.to_bytes(value, width, order, signed=signed)
    print(data.hex(), int.from_bytes(data, order, signed=signed))
print(int.from_bytes(ByteSource(), "little", signed=True), int.from_bytes(iter([1, Width(), 4])))
print(bool.from_bytes(bytes=b"\x01"), False.from_bytes(b"\x00"), True.to_bytes(), False.real)
for value, width, order, signed in [(255, 1, "big", True), (-1, 1, "big", False), (0, -1, "big", False),
                                     (1, 1, "bad", False), (1, 1.2, "big", False), (1, 2**63, "big", False)]:
    try:
        value.to_bytes(width, order, signed=signed)
    except (ValueError, TypeError, OverflowError) as error:
        print(type(error).__name__)

for member in (calendar.Day.WEDNESDAY, calendar.Month.DECEMBER, inspect.BufferFlags.WRITABLE, re.RegexFlag.MULTILINE):
    print(type(member).from_bytes(bytes=member.to_bytes()) == member, member.from_bytes(member.to_bytes()) is member)
    print(type(member.conjugate()) is int, member.numerator, member.denominator, member.real, member.imag,
          member.is_integer(), member.as_integer_ratio(), member.bit_length(), member.bit_count())

pattern = re.compile(r"(?P<first>a*)|b")
scanner = pattern.scanner("ab ba", 0, 4)
print(scanner.pattern is pattern, dict(pattern.groupindex))
for action in (scanner.search, scanner.match, scanner.search, scanner.match, scanner.search,
               scanner.search, scanner.search, scanner.search):
    match = action()
    print(None if match is None else (match.span(), match.pos, match.endpos, match.lastgroup))
scanner = re.compile("a").scanner("ba")
print(scanner.match(), scanner.search())
print(pattern.scanner("ab", 8, 8).search().span())
