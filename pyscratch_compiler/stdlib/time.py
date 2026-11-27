from math import floor as _floor
from datetime import datetime as _datetime, timedelta as _timedelta, timezone as _timezone
from collections import namedtuple as _namedtuple

_struct_time = _namedtuple("struct_time", "tm_year tm_mon tm_mday tm_hour tm_min tm_sec tm_wday tm_yday tm_isdst", module="time")
_epoch = _datetime(1970, 1, 1, tzinfo=_timezone.utc)


def struct_time(sequence):
    return _struct_time(*sequence)


def time_ns():
    return int(time() * 1000000000)


def monotonic_ns():
    return int(monotonic() * 1000000000)


def perf_counter_ns():
    return int(perf_counter() * 1000000000)


def sleep(secs, /):
    _sleep(secs)


def gmtime(seconds=None, /):
    seconds = time() if seconds is None else seconds
    value = _epoch + _timedelta(seconds=_floor(seconds))
    return _struct_time(value.year, value.month, value.day, value.hour, value.minute, value.second,
                        value.weekday(), value.toordinal() - _datetime(value.year, 1, 1).toordinal() + 1, 0)


def _datetime_from_tuple(value):
    return _datetime(value[0], value[1], value[2], value[3], value[4], value[5])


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
    return gmtime(seconds)


def ctime(seconds=None, /):
    return asctime(localtime(seconds))


def mktime(t, /):
    from datetime import date
    day = date(t[0], t[1], 1) + _timedelta(days=t[2] - 1)
    return float((day.toordinal() - date(1970, 1, 1).toordinal()) * 86400 + t[3] * 3600 + t[4] * 60 + t[5])


def strptime(string, format="%a %b %d %H:%M:%S %Y", /):
    parsed = _datetime.strptime(string, format)
    return parsed.timetuple()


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
