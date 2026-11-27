from fractions import Fraction
from decimal import Decimal
print(Fraction.from_float(0.125), Fraction.from_decimal(Decimal("1.125")), Fraction(Decimal("1.10")))
print(Fraction(5,7).real, Fraction(5,7).imag, Fraction(5,7).conjugate())

class Record:
    def __setattr__(self, name, value):
        object.__setattr__(self, name, value * 2)

    def __delattr__(self, name):
        object.__delattr__(self, name)

r = Record()
r.amount = 3
print(r.amount)
object.__setattr__(r,"amount",7)
print(r.amount)
del r.amount
print(hasattr(r,"amount"))
print(str.upper("hello"), str.strip("  example "), list.count([1,2,1],1))

try:
    str.upper(7)
except TypeError:
    print("invalid receiver")

e = ValueError("MiXeD Unicode Ω")
print(str(e), repr(e), e.args)
print(str(KeyError("CaseSensitive")), str(Exception("a","B")))
e.add_note("First Note")
e.add_note("Second Note")
print(e.__notes__, e.with_traceback(None) is e)
print(e.__traceback__, e.__cause__, e.__context__, e.__suppress_context__)
try:
    e.add_note(3)
except TypeError:
    print("note must be a string")

class Unhashable:
    __hash__ = None

try:
    hash(Unhashable())
except TypeError:
    print("unhashable")
try:
    {Unhashable(): "value"}
except TypeError:
    print("unhashable key")
