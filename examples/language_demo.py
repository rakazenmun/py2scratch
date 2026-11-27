from feature_helpers import record
import feature_helpers


def counter(start=0):
    value = start

    def increment(amount=1, *, scale=1):
        nonlocal value
        value += amount * scale
        return value

    return increment


class Meter:
    label = "base"

    def __init__(self, name):
        self.name = name

    def read(self):
        return self.label + ":" + self.name


class SmartMeter(Meter):
    label = "smart"

    def read(self):
        return super().read() + "!"


class BadReading(ValueError):
    pass


def readings(finish):
    try:
        for i in range(1, finish):
            yield i * i
    finally:
        print("closed")


take = counter(10)
other = counter()
print(take(scale=3), take(), other(4), take())
print(SmartMeter("A").read(), isinstance(SmartMeter("B"), Meter))
buckets = {"A": [1, 2, 3], "a": [4], (1, "x"): 9}
alias = buckets["A"]
alias.append(5)
print(buckets["A"][::-2], buckets["a"], buckets[(1, "x")])
print(len({i % 3 for i in range(7)}), {x: x * x for x in range(4) if x % 2})
print([x + y for x in range(2) for y in range(2) if x != y])
print("A🙂B"[::-1], len("A🙂B"))
try:
    raise BadReading("sensor offline")
except (IndexError, ValueError) as error:
    print("caught", error)
finally:
    print("cleanup")

source = readings(4)
print(next(source), next(source))
for number in source:
    print(number)
print(next(source, "end"))
print([value + 1 for value in (i * 2 for i in range(3))])
print(record("first"), record("second"), feature_helpers.visits)
