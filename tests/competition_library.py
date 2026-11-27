from bisect import *
from collections import Counter, defaultdict, deque
from functools import cache, cmp_to_key, lru_cache, partial, reduce
from heapq import heapify, heappop, heappush, heappushpop, heapreplace, merge, nlargest, nsmallest
from itertools import (
    accumulate, chain, combinations, combinations_with_replacement, compress, count, cycle,
    dropwhile, filterfalse, groupby, islice, pairwise, permutations, product, repeat,
    starmap, takewhile, zip_longest,
)
from math import comb, factorial, gcd, isqrt, lcm, perm, prod
from operator import add, attrgetter, itemgetter, methodcaller
from statistics import mean, median, median_high, median_low, mode, multimode
from string import ascii_letters, digits, hexdigits

rows = [(2, "b"), (1, "c"), (2, "a")]
rows.sort(key=itemgetter(0), reverse=True)
assert rows == [(2, "b"), (2, "a"), (1, "c")]
print(sorted(rows), sorted(rows, key=cmp_to_key(lambda a, b: (b[0] - a[0]))))
assert min(rows, key=itemgetter(0)) == (1, "c") and max(rows, key=itemgetter(0)) == (2, "b")
assert max([], default="default") == "default"
insort_right(rows, (2, "d"), key=lambda row: -row[0])
assert (bisect_left(rows, -2, key=lambda row: -row[0]), bisect_right(rows, -2, key=lambda row: -row[0])) == (0, 3)

queue = deque(["b", "c"], maxlen=3)
queue.appendleft("a")
queue.append("d")
queue.rotate(-1)
queue.extendleft(["z"])
print(list(queue), len(queue), queue[-1], "d" in queue)
assert queue.copy() == queue
queue[1] = "x"
del queue[-1]
while queue:
    print(queue.popleft())

counts = Counter("acbbbaa")
counts.update(a=3, c=2)
counts.subtract("cb")
assert counts["missing"] == 0 and "missing" not in counts
print(counts.most_common(), counts.total(), sorted(counts.elements()))
print(dict(counts + Counter(a=1, d=5)), dict(counts - Counter(a=99)), dict(counts & Counter(a=2)))
assert counts == Counter(counts, missing=0)
groups = defaultdict(list, z=[9])
groups["abc"].append(11)
groups["abc"].extend(range(2))
groups.setdefault("tmp", [8])
assert groups.get("absent") is None and "absent" not in groups
assert bool(groups) and len(groups) == 3
print(dict(groups.copy()), groups.pop("tmp"))

heap = [(1, "q"), (-1, "a"), (1, "a")]
heapify(heap)
heappush(heap, (5, "z"))
print(heappushpop(heap, (0, "b")), heapreplace(heap, (4, "u")), [heappop(heap) for _ in range(len(heap))])
print(list(merge([1, 3], [2, 4])), nlargest(2, [5, 1, 3]), nsmallest(2, [5, 1, 3]))

assert pow(13, 77, 1000) == (13 ** 77) % 1000
assert pow(3, -1, -11) == -7
print(divmod(-25, 6), gcd(450, -100, 25), lcm(5, 6, 4), isqrt(10 ** 40 + 41))
print(comb(100, 11), perm(15, 8), factorial(16), prod([4, 7, 9], start=3), (-(1 << 99)).bit_length())

print(list(accumulate([1, 2, 3], initial=4)), list(chain.from_iterable([[5], [6, 7]])))
print(list(islice(count(3, 2), 2, 9, 3)), list(islice(cycle("xy"), 5)), list(repeat(1, 3)))
print(list(pairwise("hello")), list(product("AB", "12")), list(combinations("AZE", 2)))
print(list(combinations_with_replacement("AC", 2)), list(permutations("ABC", 2)))
print([(key, list(group)) for key, group in groupby([1, 1, 2, 1, 1])])
print(list(zip_longest("ab", [4], fillvalue="*")), list(filterfalse(None, [0, 2, False, 8])))
print(list(compress("abcd", [1, 0, 0, 1])), list(starmap(add, [(1, 3), (2, 0)])))
print(list(takewhile(lambda x: x < 5, [1, 6, 0])), list(dropwhile(lambda x: x < 5, [1, 6, 0])))


@cache
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


@lru_cache(maxsize=2)
def label(n, *, suffix=""):
    return str(n) + suffix


print(fib(12), tuple(fib.cache_info()), reduce(add, [1, 2, 4], 8), partial(pow, 2)(7))
assert label(1) == "1"
assert label(2, suffix=".") == "2."
assert label(1) == "1"
assert label(3) == "3"
assert label(2, suffix=".") == "2."
print(tuple(label.cache_info()), label.cache_parameters())
label.cache_clear()
assert label.cache_info().currsize == 0


class Row:
    def __init__(self, value):
        self.value = value


assert sorted([Row(4), Row(-1)], key=attrgetter("value"))[0].value == -1
assert methodcaller("split", ",")("a,b") == ["a", "b"]
print(mean([1, 2, 3]), median([1, 2, 10, 11]), median_low([4, 3]), median_high([4, 3]), mode("aaabb"), multimode("baab"))
print(ascii_letters[-4:], digits[:3], hexdigits[-3:])
print(" \u2002hi\t A🙂\n".split(), "".join(["A", "🙂"]), b" left\t123\n".split())
assert int(b"00107") == 107 and b"hello"[1:4] == b"ell"
assert sorted({1, 2} ^ {2, 3}) == [1, 3]
assert "  A🙂 X \n".split(None, 0) == ["A🙂 X \n"]
assert b"  A B  ".split(None, 1) == [b"A", b"B  "]
assert int("  -0x_18F ", 0) == -399
assert int(b"101_010", 2) == 42
assert int("0" * 10, 0) == 0
assert float("  +.125e1 ") == 1.25 and float(b"1_2.5e-1") == 1.25
assert (-(1 << 103) - 9).bit_count() == 3
assert ord("🙂") == 128578 and chr(128578) == "🙂" and ord(b"Z") == 90
assert bytes(range(3)) == b"\x00\x01\x02" and bytes(3) == b"\x00\x00\x00" and bytes() == b""
assert dict([("a", 2)], b=3) == {"a": 2, "b": 3}
assert "hello\r\nworld\n".splitlines(keepends=True) == ["hello\r\n", "world\n"]
assert {1, 2}.union([3, 4]).intersection([2, 4]) == {2, 4}
assert {1, 2}.issubset([1, 2, 3])
for text in ("+", "0x", "0b_2", "001", "1__2"):
    try:
        int(text, 0)
    except ValueError:
        continue
    raise AssertionError("invalid integer accepted")
for text in ("+e20", "_1", "0xFE", "1e-", "1_.2"):
    try:
        float(text)
    except ValueError:
        continue
    raise AssertionError("invalid float accepted")
