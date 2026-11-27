import calendar, re
print(calendar.Month.FEBRUARY.value, calendar.Day.MONDAY.name)
print(calendar.FEBRUARY is calendar.Month(2), isinstance(calendar.FEBRUARY, int), isinstance(calendar.FEBRUARY, calendar.Month))
print(list(calendar.Day)[:3], len(calendar.Month), calendar.Month['JUNE'])
print(calendar.weekday(2024,2,29), calendar.monthrange(2024,2))
print(re.RegexFlag(2), re.I | re.M, int(re.I | re.M))
print(re.I is re.IGNORECASE, isinstance(re.I,re.RegexFlag), (re.I | re.M).name)
print(re.findall('abc','ABC abc', re.I))
