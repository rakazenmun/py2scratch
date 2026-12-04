from math import floor as _floor
from datetime import datetime as _datetime, timedelta as _timedelta, timezone as _timezone


class struct_time:
    n_fields = 11
    n_sequence_fields = 9
    n_unnamed_fields = 0
    _fields = ('tm_year', 'tm_mon', 'tm_mday', 'tm_hour', 'tm_min', 'tm_sec', 'tm_wday', 'tm_yday', 'tm_isdst')
    _field_defaults = {}
    count = tuple.count
    index = tuple.index

    @property
    def tm_year(self):
        return self[0]

    @property
    def tm_mon(self):
        return self[1]

    @property
    def tm_mday(self):
        return self[2]

    @property
    def tm_hour(self):
        return self[3]

    @property
    def tm_min(self):
        return self[4]

    @property
    def tm_sec(self):
        return self[5]

    @property
    def tm_wday(self):
        return self[6]

    @property
    def tm_yday(self):
        return self[7]

    @property
    def tm_isdst(self):
        return self[8]

    @property
    def tm_zone(self):
        return _structseq_tail(self)[0]

    @property
    def tm_gmtoff(self):
        return _structseq_tail(self)[1]

    def __repr__(self):
        return "time.struct_time(" + ", ".join(name + "=" + repr(value) for name, value in zip(self._fields, self)) + ")"

    __str__ = __repr__


def _make_struct_time(sequence, /):
    values = tuple(sequence)
    if not 9 <= len(values) <= 11:
        raise TypeError("time.struct_time requires a 9 to 11 element sequence")
    extras = values[9:] + (None,) * (11 - len(values))
    return _structseq_new(struct_time, values[:9], extras)


_mark_namedtuple(struct_time)
struct_time._pyscratch_factory = _make_struct_time
_epoch = _datetime(1970, 1, 1, tzinfo=_timezone.utc)


def time_ns():
    return int(time() * 1000000000)


def monotonic_ns():
    return int(monotonic() * 1000000000)


def perf_counter_ns():
    return int(perf_counter() * 1000000000)


def sleep(secs, /):
    _sleep(secs)


def _utc_time(seconds, zone):
    seconds = time() if seconds is None else seconds
    value = _epoch + _timedelta(seconds=_floor(seconds))
    return struct_time((value.year, value.month, value.day, value.hour, value.minute, value.second,
                        value.weekday(), value.toordinal() - _datetime(value.year, 1, 1).toordinal() + 1, 0, zone, 0))


def gmtime(seconds=None, /):
    return _utc_time(seconds, "GMT")


def _datetime_from_tuple(value):
    offset = getattr(value, "tm_gmtoff", None)
    zone = getattr(value, "tm_zone", None)
    tz = None
    if offset is not None:
        tz = _timezone(_timedelta(seconds=offset)) if zone is None else _timezone(_timedelta(seconds=offset), zone)
    return _datetime(value[0], value[1], value[2], value[3], value[4], value[5], tzinfo=tz)


def asctime(t=None, /):
    t = gmtime() if t is None else t
    days = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    return days[t[6]] + " " + months[t[1] - 1] + " " + str(t[2]).rjust(2) + " " + ":".join(str(item).zfill(2) for item in t[3:6]) + " " + str(t[0])


def strftime(format, t=None, /):
    return _datetime_from_tuple(gmtime() if t is None else t).strftime(format)


timezone = altzone = daylight = 0
tzname = ("UTC", "UTC")
CLOCK_REALTIME = 0
CLOCK_MONOTONIC = 1


def localtime(seconds=None, /):
    return _utc_time(seconds, "UTC")


def ctime(seconds=None, /):
    return asctime(localtime(seconds))


def mktime(t, /):
    from datetime import date
    day = date(t[0], t[1], 1) + _timedelta(days=t[2] - 1)
    return float((day.toordinal() - date(1970, 1, 1).toordinal()) * 86400 + t[3] * 3600 + t[4] * 60 + t[5])


def strptime(string, format="%a %b %d %H:%M:%S %Y", /):
    parsed = _datetime.strptime(string, format)
    offset = parsed.utcoffset()
    zone = parsed.tzname() if "%Z" in format else None
    return struct_time(tuple(parsed.timetuple()) + (zone, int(offset.total_seconds()) if offset is not None else None))


def tzset():
    pass


def clock_gettime(clk_id, /):
    if clk_id == CLOCK_REALTIME:
        return time()
    if clk_id == CLOCK_MONOTONIC:
        return monotonic()
    raise ValueError("unsupported portable clock")


def clock_gettime_ns(clk_id, /):
    return int(clock_gettime(clk_id) * 1000000000)


def clock_getres(clk_id, /):
    if clk_id not in (CLOCK_REALTIME, CLOCK_MONOTONIC):
        raise ValueError("unsupported portable clock")
    return 0.001


def get_clock_info(name, /):
    from types import SimpleNamespace
    if name not in ("time", "monotonic", "perf_counter"):
        raise ValueError("unsupported portable clock")
    return SimpleNamespace(implementation="Scratch runtime", monotonic=name != "time", adjustable=name == "time", resolution=0.001)
