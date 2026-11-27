import time
import timeit
import unicodedata as ud
import stringprep

print(tuple(time.gmtime(0)), time.asctime(time.gmtime(86400)))
print(time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(1704067200)))
before = time.monotonic()
time.sleep(0.02)
print(time.monotonic() >= before, time.time() > 1700000000, time.time_ns() > 1700000000000000000)
values = iter([3.0, 7.0])
calls = []
def step():
    calls.append(1)
print(timeit.Timer(step, timer=lambda: next(values)).timeit(3), len(calls))
print(timeit.timeit(step, number=2) >= 0)

for char in ("A", "é", "½", "９", "²", "א", "〇", "ｶ", "́", "(", "🙂"):
    print(char, ud.category(char), ud.combining(char), ud.mirrored(char), ud.bidirectional(char),
          ud.east_asian_width(char), ud.decimal(char, -1), ud.digit(char, -1), ud.numeric(char, -1))
for form in ("NFD", "NFC", "NFKD", "NFKC"):
    s = ud.normalize(form, "ÅﬁガＡé")
    print(form, s, ud.is_normalized(form, s))
print(ud.normalize("NFD", "각"), ud.normalize("NFC", "각"))
print(ud.decomposition("ﬁ"), ud.decomposition("é"))
print(stringprep.in_table_b1("\u00ad"), stringprep.in_table_c12("\u00a0"),
      stringprep.in_table_d1("א"), stringprep.in_table_d2("A"))
print(stringprep.map_table_b2("ß"), stringprep.map_table_b3("İ"), stringprep.map_table_b2("ﬀ"))
