import calendar
import csv
import difflib
from io import StringIO

print(calendar.APRIL, calendar.NOVEMBER)
print(calendar.Calendar(9).getfirstweekday())
c = calendar.TextCalendar(6)
print(c.formatmonth(2024, 2))
print(c.formatyear(2024, m=4))
h = calendar.HTMLCalendar(0)
print(h.formatmonth(2024, 2))
print(calendar.LocaleTextCalendar(locale='C').formatmonth(2020, 2))
for sample in ('name;score\nA;12\nB;25\n', '"first","second"\n"a","b"\n', 'a\tb\nc\td\n', '"hi, there", 1\n"x", 2\n'):
    dialect = csv.Sniffer().sniff(sample)
    print(repr(dialect.delimiter), dialect.quotechar, dialect.skipinitialspace, dialect.doublequote, csv.Sniffer().has_header(sample))
a = ['alpha\n', 'beta\n', 'delta\n']
b = ['alpha\n', 'betas\n', 'gamma\n']
print(list(difflib.ndiff(a, b)))
print(list(difflib.context_diff(a, b, 'old', 'new')))
print(list(difflib.diff_bytes(difflib.unified_diff, [b'a\xff\n'], [b'b\x80\n'])))
print(difflib.IS_LINE_JUNK('   # '), difflib.IS_CHARACTER_JUNK('\t'))
print(len(difflib.HtmlDiff().make_table(a,b)))
