from datetime import datetime,date,time, timedelta,timezone
import time as t
print(date.fromtimestamp(0), datetime.utcfromtimestamp(-1))
print(datetime.fromtimestamp(0, timezone(timedelta(hours=5,minutes=30))).isoformat())
print(datetime(2020,2,29,10,30).replace(year=2024,hour=2))
print(time(10,20,30).replace(minute=13))
for value, fmt in [('2024-02-29 23:15:45.123456+0530','%Y-%m-%d %H:%M:%S.%f%z'),('29 February 24 11:05 pm','%d %B %y %I:%M %p'),('2024 060','%Y %j'),('2024-W09-4','%G-W%V-%u')]:
    print(datetime.strptime(value,fmt).isoformat())
d = datetime(2020,1,2,3,4,5,tzinfo=timezone(timedelta(hours=2)))
print(d.astimezone(timezone.utc).isoformat(), tuple(d.utctimetuple()))
print(d.ctime(), repr(t.ctime(0)), t.mktime(t.gmtime(0)))
print(tuple(t.strptime('2020-01-02','%Y-%m-%d')))
