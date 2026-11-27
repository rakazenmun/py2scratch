from math import factorial

boundary = 9007199254740991
big = boundary + 2
print(big, big + 1, big - 5)
assert big == 9007199254740993
assert big != float(big)
assert 9007199254740992 == float(big)
assert big > float(big)
assert int(float(10 ** 30)) == 1000000000000000019884624838656

first = 987654321012345678909876543210
second = 12345678987654321
print(first * second)
for left in (first, -first):
    for right in (second, -second):
        q = left // right
        r = left % right
        assert q * right + r == left
        print(q, r)

print(factorial(40))
mask = (1 << 117) | (1 << 80) | 19
print(mask, ~mask, mask & -37, mask ^ -37, -mask >> 81)
assert (True ^ False) is True
assert (-mask >> 10 ** 40) == -1
assert (10 ** 325 + 10 ** 325) / (10 ** 325) == 2.0
assert 9007199254740991.0 // 1.0 == boundary
try:
    2 ** -(10 ** 325)
except OverflowError:
    print("exponent overflow")
print(abs(-first), int("  -9_007_199_254_740_993  "))
print({boundary + 1: "lower", big: "upper"})

signed = range(big + 9, big - 9, -3)
print(signed, list(signed), signed[-3], list(signed[::-2]))
print(len(range(big)), (big - 1) in range(big), 3.0 in range(8))
assert range(0, 2, 2) == range(0, 1, 9)
assert range(0, 10 ** 40)[-1] == 10 ** 40 - 1
try:
    len(range(10 ** 40))
except OverflowError:
    print("length overflow")
