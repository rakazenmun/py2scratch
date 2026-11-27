import fixture_package.values
from fixture_package import values, units
from fixture_package.values import twice
import math as m

print(fixture_package.label, fixture_package.values is values, twice(6), units.scale(3, 4))
print(m.sqrt(81), m.ceil(-3.2), m.floor(-3.2), m.factorial(6), m.gcd(18, 24))
print(abs(m.sin(m.pi / 6) - 0.5) < 1e-9)
try:
    from fixture_package import absent
except ImportError:
    print("missing")
name = "A🙂b"
value = -42
width = 8
print(f"{name!r}: {value:05d} |{name:^{width}}|")
