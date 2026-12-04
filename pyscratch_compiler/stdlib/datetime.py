MINYEAR = 1
MAXYEAR = 9999

_DAYS_BEFORE_MONTH = (0, 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)
_MONTH_LENGTHS = (0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
_MONTH_NAMES = ("", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
_DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_DAY_US = 86400000000
_SECOND_US = 1000000
_EPOCH = 719163


def _leap(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _month_days(year, month):
    if month == 2 and _leap(year):
        return 29
    return _MONTH_LENGTHS[month]


def _before_year(year):
    n = year - 1
    return 365 * n + n // 4 - n // 100 + n // 400


def _ordinal(year, month, day):
    return _before_year(year) + _DAYS_BEFORE_MONTH[month] + (1 if month > 2 and _leap(year) else 0) + day


def _date_parts(ordinal):
    if not isinstance(ordinal, int):
        raise TypeError("ordinal must be an integer")
    if not 1 <= ordinal <= 3652059:
        raise ValueError("ordinal out of range")
    lo, hi = 1, 10000
    while hi - lo > 1:
        middle = (lo + hi) // 2
        if _before_year(middle) < ordinal:
            lo = middle
        else:
            hi = middle
    day = ordinal - _before_year(lo)
    month = 1
    while day > _month_days(lo, month):
        day -= _month_days(lo, month)
        month += 1
    return lo, month, day


def _validate_date(year, month, day):
    if not all(isinstance(value, int) for value in (year, month, day)):
        raise TypeError("date fields must be integers")
    if not MINYEAR <= year <= MAXYEAR or not 1 <= month <= 12 or not 1 <= day <= _month_days(year, month):
        raise ValueError("date fields out of range")


def _validate_clock(hour, minute, second, microsecond, fold):
    if not all(isinstance(value, int) for value in (hour, minute, second, microsecond, fold)):
        raise TypeError("time fields must be integers")
    if not 0 <= hour < 24 or not 0 <= minute < 60 or not 0 <= second < 60 or not 0 <= microsecond < _SECOND_US:
        raise ValueError("time fields out of range")
    if fold not in (0, 1):
        raise ValueError("fold must be 0 or 1")


def _date_iso(year, month, day):
    return str(year).zfill(4) + "-" + str(month).zfill(2) + "-" + str(day).zfill(2)


def _week_one(year):
    fourth = _ordinal(year, 1, 4)
    return fourth - (fourth - 1) % 7


def _iso_parts(text):
    if not isinstance(text, str):
        raise TypeError("ISO date must be a string")
    if len(text) == 10 and text[4] == "-" and text[7] == "-" and "W" not in text:
        parts = (text[:4], text[5:7], text[8:])
    elif len(text) == 8 and text.isdecimal() and text.isascii():
        parts = (text[:4], text[4:6], text[6:])
    elif "W" in text:
        if not text.isascii():
            raise ValueError("invalid ISO date")
        y, _, rest = text.partition("W")
        y = y.removesuffix("-")
        if len(y) != 4 or len(rest) not in (2, 3, 4):
            raise ValueError("invalid ISO week date")
        weekday = rest[2:].removeprefix("-") or "1"
        return date.fromisocalendar(int(y), int(rest[:2]), int(weekday))._parts()
    else:
        raise ValueError("invalid ISO date")
    if not all(part.isascii() and part.isdecimal() for part in parts):
        raise ValueError("invalid ISO date")
    return tuple(int(part) for part in parts)


def _rounded(top, bottom):
    quotient, remainder = divmod(top, bottom)
    if remainder * 2 > bottom or (remainder * 2 == bottom and quotient % 2):
        quotient += 1
    return quotient


class timedelta:
    def __init__(self, days=0, seconds=0, microseconds=0, milliseconds=0, minutes=0, hours=0, weeks=0):
        fields = ((days, _DAY_US), (seconds, _SECOND_US), (microseconds, 1),
                  (milliseconds, 1000), (minutes, 60000000), (hours, 3600000000), (weeks, 7 * _DAY_US))
        top, bottom = 0, 1
        for value, scale in fields:
            if not isinstance(value, (int, float)):
                raise TypeError("timedelta components must be numbers")
            n, d = value.as_integer_ratio()
            if d > bottom:
                top *= d // bottom
                bottom = d
            top += n * scale * (bottom // d)
        total = _rounded(top, bottom)
        self._days, rest = divmod(total, _DAY_US)
        if abs(self._days) > 999999999:
            raise OverflowError("timedelta days out of range")
        self._seconds, self._microseconds = divmod(rest, _SECOND_US)

    @property
    def days(self):
        return self._days

    @property
    def seconds(self):
        return self._seconds

    @property
    def microseconds(self):
        return self._microseconds

    def _us(self):
        return self.days * _DAY_US + self.seconds * _SECOND_US + self.microseconds

    def total_seconds(self):
        return self._us() / _SECOND_US

    def __bool__(self):
        return bool(self.days or self.seconds or self.microseconds)

    def __repr__(self):
        options = []
        for name in ("days", "seconds", "microseconds"):
            value = getattr(self, name)
            if value:
                options.append(name + "=" + str(value))
        return "datetime.timedelta(" + (", ".join(options) if options else "0") + ")"

    def __str__(self):
        hour, remainder = divmod(self.seconds, 3600)
        minute, second = divmod(remainder, 60)
        display = str(hour) + ":" + str(minute).zfill(2) + ":" + str(second).zfill(2)
        if self.days:
            display = str(self.days) + (" day, " if abs(self.days) == 1 else " days, ") + display
        if self.microseconds:
            display += "." + str(self.microseconds).zfill(6)
        return display

    def __eq__(self, other):
        return self._us() == other._us() if isinstance(other, timedelta) else NotImplemented

    def __lt__(self, other):
        return self._us() < other._us() if isinstance(other, timedelta) else NotImplemented

    def __le__(self, other):
        return self._us() <= other._us() if isinstance(other, timedelta) else NotImplemented

    def __gt__(self, other):
        return self._us() > other._us() if isinstance(other, timedelta) else NotImplemented

    def __ge__(self, other):
        return self._us() >= other._us() if isinstance(other, timedelta) else NotImplemented

    def __add__(self, other):
        return timedelta(microseconds=self._us() + other._us()) if isinstance(other, timedelta) else NotImplemented

    __radd__ = __add__

    def __sub__(self, other):
        return timedelta(microseconds=self._us() - other._us()) if isinstance(other, timedelta) else NotImplemented

    def __neg__(self):
        return timedelta(microseconds=-self._us())

    def __pos__(self):
        return self

    def __abs__(self):
        return -self if self.days < 0 else self

    def __mul__(self, factor):
        if not isinstance(factor, (int, float)):
            return NotImplemented
        n, d = factor.as_integer_ratio()
        return timedelta(microseconds=_rounded(self._us() * n, d))

    __rmul__ = __mul__

    def __truediv__(self, divisor):
        if isinstance(divisor, timedelta):
            return self._us() / divisor._us()
        if isinstance(divisor, (int, float)):
            n, d = divisor.as_integer_ratio()
            if n < 0:
                n, d = -n, -d
            return timedelta(microseconds=_rounded(self._us() * d, n))
        return NotImplemented

    def __floordiv__(self, divisor):
        if isinstance(divisor, timedelta):
            return self._us() // divisor._us()
        if isinstance(divisor, int):
            return timedelta(microseconds=self._us() // divisor)
        return NotImplemented

    def __mod__(self, divisor):
        return timedelta(microseconds=self._us() % divisor._us()) if isinstance(divisor, timedelta) else NotImplemented


class _IsoCalendarDate:
    def __init__(self, year, week, weekday):
        self.year, self.week, self.weekday = year, week, weekday

    def __getitem__(self, i):
        return (self.year, self.week, self.weekday)[i]

    def __iter__(self):
        return iter((self.year, self.week, self.weekday))

    def __len__(self):
        return 3

    def __eq__(self, other):
        return tuple(self) == (tuple(other) if isinstance(other, _IsoCalendarDate) else other)

    def __repr__(self):
        return "datetime.IsoCalendarDate(year=" + str(self.year) + ", week=" + str(self.week) + ", weekday=" + str(self.weekday) + ")"


class date:
    def __init__(self, year, month, day):
        _validate_date(year, month, day)
        self._year, self._month, self._day = year, month, day

    @property
    def year(self):
        return self._year

    @property
    def month(self):
        return self._month

    @property
    def day(self):
        return self._day

    def _parts(self):
        return self.year, self.month, self.day

    def toordinal(self):
        return _ordinal(self.year, self.month, self.day)

    @classmethod
    def today(cls):
        return cls.fromtimestamp(_clock())

    @classmethod
    def fromtimestamp(cls, timestamp, /):
        return cls.fromordinal(_EPOCH + int(timestamp // 86400))

    @classmethod
    def fromordinal(cls, ordinal, /):
        return cls(*_date_parts(ordinal))

    @classmethod
    def fromisoformat(cls, text, /):
        return cls(*_iso_parts(text))

    @classmethod
    def fromisocalendar(cls, year, week, day):
        if not all(isinstance(value, int) for value in (year, week, day)):
            raise TypeError("ISO calendar fields must be integers")
        first = _week_one(year)
        if not MINYEAR <= year <= MAXYEAR or not 1 <= day <= 7 or not 1 <= week <= (_week_one(year + 1) - first) // 7:
            raise ValueError("ISO calendar fields out of range")
        return cls.fromordinal(first + (week - 1) * 7 + day - 1)

    def weekday(self):
        return (self.toordinal() - 1) % 7

    def isoweekday(self):
        return self.weekday() + 1

    def isocalendar(self):
        ordinal = self.toordinal()
        year = self.year
        if ordinal < _week_one(year):
            year -= 1
        elif ordinal >= _week_one(year + 1):
            year += 1
        return _IsoCalendarDate(year, (ordinal - _week_one(year)) // 7 + 1, self.isoweekday())

    def timetuple(self):
        from time import struct_time
        return struct_time((self.year, self.month, self.day, 0, 0, 0,
                            self.weekday(), self.toordinal() - date(self.year, 1, 1).toordinal() + 1, -1))

    def isoformat(self):
        return _date_iso(*self._parts())

    __str__ = isoformat

    def __repr__(self):
        return "datetime.date(" + ", ".join(str(value) for value in self._parts()) + ")"

    def replace(self, year=None, month=None, day=None):
        return type(self)(self.year if year is None else year, self.month if month is None else month,
                          self.day if day is None else day)

    def __eq__(self, other):
        if isinstance(other, date) and not isinstance(other, datetime):
            return self._parts() == other._parts()
        return NotImplemented

    def __lt__(self, other):
        if isinstance(other, date) and not isinstance(other, datetime):
            return self._parts() < other._parts()
        return NotImplemented

    def __le__(self, other):
        if isinstance(other, date) and not isinstance(other, datetime):
            return self._parts() <= other._parts()
        return NotImplemented

    def __gt__(self, other):
        if isinstance(other, date) and not isinstance(other, datetime):
            return self._parts() > other._parts()
        return NotImplemented

    def __ge__(self, other):
        if isinstance(other, date) and not isinstance(other, datetime):
            return self._parts() >= other._parts()
        return NotImplemented

    def __add__(self, other):
        if not isinstance(other, timedelta):
            return NotImplemented
        value = self.toordinal() + other.days
        if not 1 <= value <= 3652059:
            raise OverflowError("date out of range")
        return type(self).fromordinal(value)

    __radd__ = __add__

    def __sub__(self, other):
        if isinstance(other, timedelta):
            return self + timedelta(days=-other.days)
        if isinstance(other, date) and not isinstance(other, datetime):
            return timedelta(self.toordinal() - other.toordinal())
        return NotImplemented

    def ctime(self):
        day = str(self.day).rjust(2)
        return _DAY_NAMES[self.weekday()][:3] + " " + _MONTH_NAMES[self.month][:3] + " " + day + " 00:00:00 " + str(self.year)

    def strftime(self, format):
        return _strftime(format, self, None)


def _clock_fields(clock):
    return clock.hour, clock.minute, clock.second, clock.microsecond


def _offset_text(offset, separator=":"):
    if offset is None:
        return ""
    microseconds = offset._us()
    sign = "-" if microseconds < 0 else "+"
    hours, rest = divmod(abs(microseconds), 3600000000)
    minutes, rest = divmod(rest, 60000000)
    seconds, micro = divmod(rest, _SECOND_US)
    result = sign + str(hours).zfill(2) + separator + str(minutes).zfill(2)
    if seconds or micro:
        result += separator + str(seconds).zfill(2)
        if micro:
            result += "." + str(micro).zfill(6)
    return result


class tzinfo:
    def utcoffset(self, dt):
        raise NotImplementedError("utcoffset")

    def dst(self, dt):
        raise NotImplementedError("dst")

    def tzname(self, dt):
        raise NotImplementedError("tzname")

    def fromutc(self, dt):
        return dt + self.utcoffset(dt)


class timezone(tzinfo):
    def __init__(self, offset, name=None, /):
        if not isinstance(offset, timedelta):
            raise TypeError("offset must be timedelta")
        if abs(offset._us()) >= _DAY_US:
            raise ValueError("offset must be less than one day")
        if name is not None and not isinstance(name, str):
            raise TypeError("name must be a string")
        self._offset, self._name = offset, name

    def utcoffset(self, dt):
        return self._offset

    def dst(self, dt):
        return None

    def tzname(self, dt):
        return self._name if self._name is not None else ("UTC" + _offset_text(self._offset) if self._offset else "UTC")

    def __str__(self):
        return self.tzname(None)

    def __eq__(self, other):
        return self._offset == other._offset if isinstance(other, timezone) else NotImplemented


def _clock_iso(clock, timespec):
    if timespec == "auto":
        timespec = "microseconds" if clock.microsecond else "seconds"
    values = [str(clock.hour).zfill(2)]
    if timespec in ("minutes", "seconds", "milliseconds", "microseconds"):
        values.append(str(clock.minute).zfill(2))
    if timespec in ("seconds", "milliseconds", "microseconds"):
        values.append(str(clock.second).zfill(2))
    if timespec not in ("hours", "minutes", "seconds", "milliseconds", "microseconds"):
        raise ValueError("unknown timespec")
    suffix = ""
    if timespec == "milliseconds":
        suffix = "." + str(clock.microsecond // 1000).zfill(3)
    elif timespec == "microseconds":
        suffix = "." + str(clock.microsecond).zfill(6)
    return ":".join(values) + suffix + _offset_text(clock.utcoffset())


def _parse_clock(text):
    text = text.removeprefix("T")
    tz = None
    if text.endswith("Z"):
        tz, text = UTC, text[:-1]
    else:
        for i, char in enumerate(text):
            if char in "+-":
                raw = text[i + 1:]
                h, m, s, us, _ = _parse_clock(raw)
                tz = timezone(timedelta(hours=h, minutes=m, seconds=s, microseconds=us) * (-1 if char == "-" else 1))
                text = text[:i]
                break
    major, marker, fraction = text.replace(",", ".").partition(".")
    if ":" in major:
        pieces = major.split(":")
    else:
        pieces = [major[i:i + 2] for i in range(0, len(major), 2)]
    if not 1 <= len(pieces) <= 3 or not all(len(val) == 2 and val.isascii() and val.isdecimal() for val in pieces):
        raise ValueError("invalid ISO time")
    if marker and (not fraction or not fraction.isascii() or not fraction.isdecimal()):
        raise ValueError("invalid ISO time fraction")
    hour, minute, second = ([int(val) for val in pieces] + [0, 0])[:3]
    micro = int((fraction + "000000")[:6]) if marker else 0
    return hour, minute, second, micro, tz


class _Clock:
    def _set_clock(self, hour, minute, second, microsecond, tz, fold):
        _validate_clock(hour, minute, second, microsecond, fold)
        if tz is not None and not isinstance(tz, tzinfo):
            raise TypeError("tzinfo must derive from datetime.tzinfo")
        self._hour, self._minute, self._second, self._microsecond = hour, minute, second, microsecond
        self._tzinfo, self._fold = tz, fold

    @property
    def hour(self):
        return self._hour

    @property
    def minute(self):
        return self._minute

    @property
    def second(self):
        return self._second

    @property
    def microsecond(self):
        return self._microsecond

    @property
    def tzinfo(self):
        return self._tzinfo

    @property
    def fold(self):
        return self._fold

    def _zone_arg(self):
        return None

    def utcoffset(self):
        return self.tzinfo.utcoffset(self._zone_arg()) if self.tzinfo is not None else None

    def dst(self):
        return self.tzinfo.dst(self._zone_arg()) if self.tzinfo is not None else None

    def tzname(self):
        return self.tzinfo.tzname(self._zone_arg()) if self.tzinfo is not None else None

    def _clock_us(self):
        return ((self.hour * 60 + self.minute) * 60 + self.second) * _SECOND_US + self.microsecond


class time(_Clock):
    def __init__(self, hour=0, minute=0, second=0, microsecond=0, tzinfo=None, *, fold=0):
        self._set_clock(hour, minute, second, microsecond, tzinfo, fold)

    @classmethod
    def fromisoformat(cls, text, /):
        return cls(*_parse_clock(text))

    def replace(self, hour=None, minute=None, second=None, microsecond=None, tzinfo=True, *, fold=None):
        return type(self)(self.hour if hour is None else hour, self.minute if minute is None else minute,
                          self.second if second is None else second, self.microsecond if microsecond is None else microsecond,
                          self.tzinfo if tzinfo is True else tzinfo, fold=self.fold if fold is None else fold)

    def isoformat(self, timespec="auto"):
        return _clock_iso(self, timespec)

    __str__ = isoformat

    def __eq__(self, other):
        if not isinstance(other, time):
            return NotImplemented
        a, b = self.utcoffset(), other.utcoffset()
        if a is None or b is None:
            return a is b and self._clock_us() == other._clock_us()
        return self._clock_us() - a._us() == other._clock_us() - b._us()

    def strftime(self, format):
        return _strftime(format, date(1900, 1, 1), self)


class datetime(date, _Clock):
    def __init__(self, year, month, day, hour=0, minute=0, second=0, microsecond=0, tzinfo=None, *, fold=0):
        date.__init__(self, year, month, day)
        self._set_clock(hour, minute, second, microsecond, tzinfo, fold)

    def _zone_arg(self):
        return self

    @classmethod
    def now(cls, tz=None):
        return cls.fromtimestamp(_clock(), tz)

    @classmethod
    def today(cls):
        return cls.now()

    @classmethod
    def utcnow(cls):
        return cls.fromtimestamp(_clock(), None)

    @classmethod
    def utcfromtimestamp(cls, timestamp, /):
        return cls.fromtimestamp(timestamp, None)

    @classmethod
    def fromtimestamp(cls, timestamp, tz=None):
        value = cls(1970, 1, 1, tzinfo=tz) + timedelta(seconds=timestamp)
        return value if tz is None else tz.fromutc(value)

    @classmethod
    def strptime(cls, date_string, format):
        return cls(*_parse_strptime(date_string, format))

    def replace(self, year=None, month=None, day=None, hour=None, minute=None, second=None, microsecond=None, tzinfo=True, *, fold=None):
        return type(self)(self.year if year is None else year, self.month if month is None else month,
                          self.day if day is None else day, self.hour if hour is None else hour,
                          self.minute if minute is None else minute, self.second if second is None else second,
                          self.microsecond if microsecond is None else microsecond,
                          self.tzinfo if tzinfo is True else tzinfo, fold=self.fold if fold is None else fold)

    def astimezone(self, tz=None):
        tz = timezone.utc if tz is None else tz
        old = self.utcoffset()
        utc_value = self - (old or timedelta(0))
        return tz.fromutc(utc_value.replace(tzinfo=tz))

    def timetuple(self):
        from time import struct_time
        dst = self.dst()
        return struct_time(self._parts() + _clock_fields(self)[:3] + (self.weekday(), self.toordinal() - date(self.year, 1, 1).toordinal() + 1, -1 if dst is None else int(bool(dst))))

    def utctimetuple(self):
        from time import struct_time
        utc = self - (self.utcoffset() or timedelta(0))
        return struct_time(utc._parts() + _clock_fields(utc)[:3] + (utc.weekday(), utc.toordinal() - date(utc.year, 1, 1).toordinal() + 1, 0))

    def ctime(self):
        return _DAY_NAMES[self.weekday()][:3] + " " + _MONTH_NAMES[self.month][:3] + " " + str(self.day).rjust(2) + " " + ":".join(str(v).zfill(2) for v in _clock_fields(self)[:3]) + " " + str(self.year)

    @classmethod
    def fromisoformat(cls, text, /):
        if len(text) in (8, 10) and "T" not in text and " " not in text:
            return cls(*_iso_parts(text))
        length = 10 if text[4:5] == "-" else 8
        return cls(*(_iso_parts(text[:length]) + _parse_clock(text[length + 1:])))

    @classmethod
    def combine(cls, day, clock, /, tzinfo=None):
        zone = clock.tzinfo if tzinfo is None else tzinfo
        return cls(*(day._parts() + _clock_fields(clock)), tzinfo=zone, fold=clock.fold)

    def date(self):
        return date(*self._parts())

    def time(self):
        return time(*_clock_fields(self), fold=self.fold)

    def timetz(self):
        return time(*_clock_fields(self), tzinfo=self.tzinfo, fold=self.fold)

    def isoformat(self, sep="T", timespec="auto"):
        if not isinstance(sep, str) or len(sep) != 1:
            raise TypeError("separator must be one character")
        return self.date().isoformat() + sep + _clock_iso(self, timespec)

    def __str__(self):
        return self.isoformat(" ")

    def _local_us(self):
        return (self.toordinal() - 1) * _DAY_US + self._clock_us()

    def _comparable_difference(self, other):
        if self.tzinfo is other.tzinfo:
            return self._local_us() - other._local_us()
        left, right = self.utcoffset(), other.utcoffset()
        if (left is None) != (right is None):
            return None
        delta = self._local_us() - other._local_us()
        return delta if left is None else delta - left._us() + right._us()

    def _compare(self, other, operation):
        if not isinstance(other, datetime):
            return False if operation == "==" else NotImplemented
        difference = self._comparable_difference(other)
        if operation == "==":
            return difference == 0
        if difference is None:
            raise TypeError("cannot compare naive and aware datetimes")
        if operation == "<":
            return difference < 0
        if operation == "<=":
            return difference <= 0
        if operation == ">":
            return difference > 0
        return difference >= 0

    def __eq__(self, other):
        return self._compare(other, "==")

    def __lt__(self, other):
        return self._compare(other, "<")

    def __le__(self, other):
        return self._compare(other, "<=")

    def __gt__(self, other):
        return self._compare(other, ">")

    def __ge__(self, other):
        return self._compare(other, ">=")

    def __add__(self, other):
        if not isinstance(other, timedelta):
            return NotImplemented
        ordinal, rest = divmod(self._local_us() + other._us(), _DAY_US)
        if not 0 <= ordinal < 3652059:
            raise OverflowError("datetime out of range")
        hour, rest = divmod(rest, 3600000000)
        minute, rest = divmod(rest, 60000000)
        second, micro = divmod(rest, _SECOND_US)
        return type(self)(*(_date_parts(ordinal + 1) + (hour, minute, second, micro)), tzinfo=self.tzinfo)

    __radd__ = __add__

    def __sub__(self, other):
        if isinstance(other, timedelta):
            return self + (-other)
        if isinstance(other, datetime):
            difference = self._comparable_difference(other)
            if difference is None:
                raise TypeError("cannot subtract naive and aware datetimes")
            return timedelta(microseconds=difference)
        return NotImplemented

    def timestamp(self):
        offset = self.utcoffset()
        if offset is None:
            offset = timedelta(0)
        return (self._local_us() - (_EPOCH - 1) * _DAY_US - offset._us()) / _SECOND_US

    def strftime(self, format):
        return _strftime(format, self, self)


def _strftime(format, value, clock):
    if not isinstance(format, str):
        raise TypeError("format must be a string")
    hour, minute, second, micro = (0, 0, 0, 0) if clock is None else _clock_fields(clock)
    weekday = value.weekday()
    month = _MONTH_NAMES[value.month]
    table = {
        "%": "%", "a": _DAY_NAMES[weekday][:3], "A": _DAY_NAMES[weekday], "w": str((weekday + 1) % 7),
        "d": str(value.day).zfill(2), "b": month[:3], "B": month, "m": str(value.month).zfill(2),
        "y": str(value.year % 100).zfill(2), "Y": str(value.year), "H": str(hour).zfill(2),
        "I": str(hour % 12 or 12).zfill(2), "p": "AM" if hour < 12 else "PM", "M": str(minute).zfill(2),
        "S": str(second).zfill(2), "f": str(micro).zfill(6), "j": str(value.toordinal() - _before_year(value.year)).zfill(3),
        "z": _offset_text(clock.utcoffset(), "") if clock is not None else "",
        "Z": (clock.tzname() or "") if clock is not None else "",
    }
    text = []
    i = 0
    while i < len(format):
        if format[i] == "%" and i + 1 < len(format):
            code = format[i + 1]
            text.append(table.get(code, "%" + code))
            i += 2
        else:
            text.append(format[i])
            i += 1
    return "".join(text)


UTC = timezone(timedelta())
timezone.utc = UTC
timezone.min = timezone(timedelta(hours=-23, minutes=-59))
timezone.max = timezone(timedelta(hours=23, minutes=59))
date.min, date.max, date.resolution = date(1, 1, 1), date(9999, 12, 31), timedelta(1)
time.min, time.max, time.resolution = time(), time(23, 59, 59, 999999), timedelta(microseconds=1)
datetime.min, datetime.max, datetime.resolution = datetime(1, 1, 1), datetime(9999, 12, 31, 23, 59, 59, 999999), timedelta(microseconds=1)
timedelta.min, timedelta.max, timedelta.resolution = timedelta(-999999999), timedelta(999999999, 86399, 999999), timedelta(microseconds=1)


def _parse_strptime(text, fmt):
    import re
    patterns = {
        "Y": "[0-9]{4}", "y": "[0-9]{2}", "m": "[0-9]{1,2}", "d": " ?[0-9]{1,2}",
        "H": "[0-9]{1,2}", "I": "[0-9]{1,2}", "M": "[0-9]{1,2}", "S": "[0-9]{1,2}",
        "f": "[0-9]{1,6}", "j": "[0-9]{1,3}", "U": "[0-9]{1,2}", "W": "[0-9]{1,2}",
        "w": "[0-6]", "u": "[1-7]", "G": "[0-9]{4}", "V": "[0-9]{1,2}",
        "p": "AM|PM", "Z": "UTC|GMT", "z": "Z|[+-][0-9]{2}:?[0-9]{2}(?::?[0-9]{2}(?:\\.[0-9]{1,6})?)?",
        "a": "|".join(name[:3] for name in _DAY_NAMES), "A": "|".join(_DAY_NAMES),
        "b": "|".join(name[:3] for name in _MONTH_NAMES[1:]), "B": "|".join(_MONTH_NAMES[1:]),
    }
    for directive, expanded in (("%c", "%a %b %d %H:%M:%S %Y"), ("%x", "%m/%d/%y"), ("%X", "%H:%M:%S")):
        fmt = fmt.replace(directive, expanded)
    expression, fields = "", []
    index = 0
    while index < len(fmt):
        char = fmt[index]
        index += 1
        if char != "%":
            if char.isspace():
                while index < len(fmt) and fmt[index].isspace():
                    index += 1
                expression += r"\s+"
            else:
                expression += re.escape(char)
            continue
        key = fmt[index:index + 1]
        index += 1
        if key == "%":
            expression += "%"
        elif key in patterns:
            fields.append(key)
            expression += "(" + patterns[key] + ")"
        else:
            raise ValueError("unsupported strptime directive " + key)
    match = re.fullmatch(expression, text, re.IGNORECASE)
    if match is None:
        raise ValueError("time data does not match format")
    values = dict(zip(fields, match.groups()))
    year = int(values.get("Y", "1900"))
    if "y" in values and "Y" not in values:
        short = int(values["y"])
        year = 2000 + short if short <= 68 else 1900 + short
    month = int(values.get("m", "1"))
    for key in ("B", "b"):
        if key in values:
            names = [name.lower() if key == "B" else name[:3].lower() for name in _MONTH_NAMES]
            month = names.index(values[key].lower())
    day = int(values.get("d", "1").strip())
    if "G" in values and "V" in values:
        weekday = int(values.get("u", "1"))
        target = date.fromisocalendar(int(values["G"]), int(values["V"]), weekday)
        year, month, day = target.year, target.month, target.day
    elif "j" in values:
        day_date = date(year, 1, 1) + timedelta(days=int(values["j"]) - 1)
        year, month, day = day_date.year, day_date.month, day_date.day
    elif ("W" in values or "U" in values) and any(key in values for key in ("w","u","A","a")):
        start = 0 if "W" in values else 6
        if "u" in values:
            weekday = int(values["u"]) - 1
        elif "w" in values:
            weekday = (int(values["w"]) + 6) % 7
        else:
            key = "A" if "A" in values else "a"
            day_names = [name.lower() if key == "A" else name[:3].lower() for name in _DAY_NAMES]
            weekday = day_names.index(values[key].lower())
        jan1 = date(year, 1, 1)
        offset = (start - jan1.weekday()) % 7
        week = int(values["W" if start == 0 else "U"])
        target = jan1 + timedelta(days=offset + 7 * (week - 1) + (weekday - start) % 7)
        year, month, day = target.year, target.month, target.day
    hour = int(values.get("H", values.get("I", "0")))
    if "I" in values:
        if not 1 <= hour <= 12:
            raise ValueError("invalid 12-hour clock")
        hour = hour % 12 + (12 if values.get("p", "AM").upper() == "PM" else 0)
    minute, second = int(values.get("M", "0")), int(values.get("S", "0"))
    microsecond = int(values.get("f", "0").ljust(6, "0"))
    zone = None
    if "z" in values:
        raw = values["z"]
        if raw.upper() == "Z":
            zone = timezone.utc
        else:
            numbers, _, fraction = raw[1:].replace(":", "").partition(".")
            hours, minutes, seconds = int(numbers[:2]), int(numbers[2:4]), int(numbers[4:] or "0")
            if minutes >= 60 or seconds >= 60:
                raise ValueError("invalid UTC offset")
            delta = timedelta(hours=hours, minutes=minutes, seconds=seconds, microseconds=int((fraction or "0").ljust(6,"0")))
            zone = timezone(-delta if raw[0] == "-" else delta)
    return year, month, day, hour, minute, second, microsecond, zone
