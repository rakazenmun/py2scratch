from fractions import Fraction
from copy import copy, deepcopy
from io import StringIO
import math
x = Fraction("-13/20")
y = Fraction("12.5e-2")
assert (x.numerator, x.denominator) == (-13,20)
assert y == Fraction(1,8)
print(x, y, repr(x))
print([x + y, x - 2, 2 - y, Fraction(2,5) * 5, 3 / Fraction(2,7), Fraction(3,5) ** -3])
print(x // y, y // x, x % y, 2 % x, int(x), float(y), +y)
print(Fraction(math.pi).limit_denominator(1000), Fraction(0.1).as_integer_ratio())
print(round(Fraction(3,2)), round(Fraction(5,2)), round(Fraction(29,19),2), round(2.675,2))
assert x < 0 < y < math.inf and y > -math.inf and not (y >= math.nan)
assert 0.125 == y and x != None and 4 != y and 4 >= y
assert sum([x,y,1]) == Fraction(19,40)
try:
    x + []
except TypeError:
    print("bad add")

class Node:
    def __init__(self, value):
        self.value = value

n = Node({"children": [1,2]})
setattr(n, "".join(["x", "-dynamic"]), [n])
assert hasattr(n, 'x-dynamic')
p = copy(n)
q = deepcopy(n)
assert p is not n and p.value is n.value
assert q is not n and q.value is not n.value
assert getattr(q, "x-dynamic")[0] is q
delattr(q, "x-dynamic")
assert getattr(q, "x-dynamic", 0) == 0
child = [7]
parent = [child,child]
parent.append(parent)
result = deepcopy(parent)
assert result is result[2] and result[0] is result[1] and result[0] is not child
assert deepcopy(y) is y
print(result)
buf = StringIO()
print(x, [y], file=buf, flush=True)
print(buf.getvalue(), end="")
assert math.floor(x) == -1 and math.ceil(x) == 0 and math.trunc(x) == 0
