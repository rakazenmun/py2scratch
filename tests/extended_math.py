import math
from math import inf, nan
assert float("NaN") != nan and nan is nan and nan != nan
assert 10**400 < inf and -10**400 > -inf and -inf < inf
assert math.isfinite(9) and math.isinf(inf) and math.isnan(nan)
assert not math.isfinite(nan) and not math.isinf(nan)
assert not nan >= 0 and not inf <= nan and not nan < nan
assert math.isnan(inf - inf) and math.isnan(0.0 * inf)
assert (-inf) ** 3 == -inf and 0.2 ** -inf == inf
assert math.sqrt(inf) == inf and math.exp(-inf) == 0.0
assert math.isclose(math.log(10**500), 500 * math.log(10))
assert math.isclose(math.atan2(1, -1), 3 * math.pi / 4) and math.isclose(math.asin(1), math.pi / 2)
assert math.isclose(math.dist((0, 0, 0), (1, 2, 2)), 3)
print(inf, -inf, nan, float("-0.0"), math.copysign(5, -0.0))
print(-3.0 // inf, -3.0 % inf, math.hypot(3, 4), math.modf(-4.5))
try:
    int(nan)
except ValueError:
    print("int nan")
try:
    int(inf)
except OverflowError:
    print("int inf")
print(1e-5, -1.234e-6, -5e-7, 1e17, 1.2345e18, 1e21, 0.0001)
