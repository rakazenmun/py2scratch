from math import gcd as _gcd, isinf as _isinf, isnan as _isnan


def _digits(text):
    if not text:
        raise ValueError("expected decimal digits")
    if text[0] == "_" or text[-1] == "_" or "__" in text:
        raise ValueError("invalid underscore in fraction")
    if not all(char in "0123456789_" for char in text):
        raise ValueError("invalid decimal digits in fraction")
    return text.replace("_", "")


def _written_ratio(text):
    text = text.strip()
    sign = 1
    if text.startswith(("-", "+")):
        if text[0] == "-":
            sign = -1
        text = text[1:]
    if "/" in text:
        top, _, bottom = text.partition("/")
        return sign * int(_digits(top.rstrip())), int(_digits(bottom.lstrip()))
    text = text.replace("E", "e")
    whole, e, exponent_text = text.partition("e")
    exponent = 0
    if e:
        exponent_sign = 1
        if exponent_text.startswith(("-", "+")):
            if exponent_text[0] == "-":
                exponent_sign = -1
            exponent_text = exponent_text[1:]
        exponent = exponent_sign * int(_digits(exponent_text))
    before, dot, after = whole.partition(".")
    if not before and not after:
        raise ValueError("invalid fraction")
    numerator_digits = _digits(before) if before else ""
    fractional_digits = _digits(after) if after else ""
    numerator = sign * int(numerator_digits + fractional_digits)
    power = exponent - len(fractional_digits)
    if power >= 0:
        return numerator * 10 ** power, 1
    return numerator, 10 ** (-power)


def _round_ratio(n, d):
    whole, rest = divmod(n, d)
    if 2 * rest > d or (2 * rest == d and whole % 2):
        whole += 1
    return whole


class Fraction:
    def __init__(self, numerator=0, denominator=None):
        if denominator is None:
            if isinstance(numerator, int):
                numerator, denominator = int(numerator), 1
            elif isinstance(numerator, (Fraction, float)):
                numerator, denominator = numerator.as_integer_ratio()
            elif isinstance(numerator, str):
                numerator, denominator = _written_ratio(numerator)
            elif type(numerator).__module__ == "decimal" and hasattr(numerator, "as_integer_ratio"):
                numerator, denominator = numerator.as_integer_ratio()
            else:
                raise TypeError("expected a number or string")
        elif not isinstance(numerator, int) or not isinstance(denominator, int):
            raise TypeError("numerator and denominator must be integers")
        if denominator == 0:
            raise ZeroDivisionError("fraction denominator is zero")
        divisor = _gcd(numerator, denominator)
        if denominator < 0:
            divisor = -divisor
        self.numerator = numerator // divisor
        self.denominator = denominator // divisor

    @classmethod
    def from_float(cls, value):
        if not isinstance(value, (int, float)):
            raise TypeError("from_float requires a float or int")
        return cls(value)

    @classmethod
    def from_decimal(cls, value):
        if not isinstance(value, int) and (type(value).__module__ != "decimal" or not hasattr(value, "as_integer_ratio")):
            raise TypeError("from_decimal requires a Decimal or int")
        return cls(value)

    @property
    def real(self):
        return self

    @property
    def imag(self):
        return 0

    def conjugate(self):
        return self

    def as_integer_ratio(self):
        return self.numerator, self.denominator

    def is_integer(self):
        return self.denominator == 1

    def __str__(self):
        top = str(self.numerator)
        return top if self.denominator == 1 else top + "/" + str(self.denominator)

    def __repr__(self):
        return "Fraction(" + str(self.numerator) + ", " + str(self.denominator) + ")"

    def __bool__(self):
        return self.numerator != 0

    def __float__(self):
        return self.numerator / self.denominator

    def __int__(self):
        return self.__trunc__()

    def __trunc__(self):
        top, bottom = self.as_integer_ratio()
        return top // bottom if top >= 0 else -((-top) // bottom)

    def __floor__(self):
        return self.numerator // self.denominator

    def __ceil__(self):
        return -((-self.numerator) // self.denominator)

    def __round__(self, ndigits=None):
        if ndigits is None:
            return _round_ratio(self.numerator, self.denominator)
        if not isinstance(ndigits, int):
            raise TypeError("ndigits must be an integer")
        scale = 10 ** abs(ndigits)
        if ndigits >= 0:
            return Fraction(_round_ratio(self.numerator * scale, self.denominator), scale)
        return Fraction(_round_ratio(self.numerator, self.denominator * scale) * scale)

    def __abs__(self):
        return Fraction(abs(self.numerator), self.denominator)

    def __pos__(self):
        return Fraction(self)

    def __neg__(self):
        return Fraction(-self.numerator, self.denominator)

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def _parts(self, other):
        if isinstance(other, Fraction):
            return other.as_integer_ratio()
        if isinstance(other, int):
            return int(other), 1
        return None

    def __add__(self, other):
        parts = self._parts(other)
        if parts is None:
            return float(self) + other if isinstance(other, float) else NotImplemented
        n, d = parts
        common = _gcd(self.denominator, d)
        a, b = self.denominator // common, d // common
        return Fraction(self.numerator * b + n * a, a * d)

    __radd__ = __add__

    def __sub__(self, other):
        if isinstance(other, (int, float, Fraction)):
            return self + (-other)
        return NotImplemented

    def __rsub__(self, other):
        if isinstance(other, (int, float, Fraction)):
            return (-self) + other
        return NotImplemented

    def __mul__(self, other):
        parts = self._parts(other)
        if parts is None:
            return float(self) * other if isinstance(other, float) else NotImplemented
        n, d = parts
        first, second = _gcd(self.numerator, d), _gcd(n, self.denominator)
        return Fraction((self.numerator // first) * (n // second), (self.denominator // second) * (d // first))

    __rmul__ = __mul__

    def __truediv__(self, other):
        parts = self._parts(other)
        if parts is None:
            return float(self) / other if isinstance(other, float) else NotImplemented
        n, d = parts
        return self * Fraction(d, n)

    def __rtruediv__(self, other):
        if isinstance(other, float):
            return other / float(self)
        parts = self._parts(other)
        if parts is None:
            return NotImplemented
        return Fraction(*parts) / self

    def __floordiv__(self, other):
        if isinstance(other, float):
            return float(self) // other
        parts = self._parts(other)
        if parts is None:
            return NotImplemented
        n, d = parts
        return (self.numerator * d) // (self.denominator * n)

    def __rfloordiv__(self, other):
        if isinstance(other, float):
            return other // float(self)
        parts = self._parts(other)
        return NotImplemented if parts is None else Fraction(*parts) // self

    def __mod__(self, other):
        if isinstance(other, float):
            return float(self) % other
        if self._parts(other) is None:
            return NotImplemented
        return self - other * (self // other)

    def __rmod__(self, other):
        if isinstance(other, float):
            return other % float(self)
        parts = self._parts(other)
        return NotImplemented if parts is None else Fraction(*parts) % self

    def __pow__(self, other):
        if isinstance(other, Fraction):
            if other.denominator == 1:
                other = other.numerator
            else:
                return float(self) ** float(other)
        if isinstance(other, int):
            if other >= 0:
                return Fraction(self.numerator ** other, self.denominator ** other)
            return Fraction(self.denominator ** (-other), self.numerator ** (-other))
        return float(self) ** other if isinstance(other, float) else NotImplemented

    def __rpow__(self, base):
        if isinstance(base, int) and self.denominator == 1:
            if self.numerator >= 0:
                return base ** self.numerator
            return Fraction(base) ** self.numerator
        if isinstance(base, (int, float)):
            return base ** float(self)
        return NotImplemented

    def _order(self, other):
        if isinstance(other, float):
            if _isnan(other):
                return 2
            if _isinf(other):
                return -1 if other > 0 else 1
            n, d = other.as_integer_ratio()
        else:
            parts = self._parts(other)
            if parts is None:
                return NotImplemented
            n, d = parts
        left = self.numerator * d
        right = n * self.denominator
        return (left > right) - (left < right)

    def __eq__(self, other):
        order = self._order(other)
        return NotImplemented if order is NotImplemented else order == 0

    def __lt__(self, other):
        order = self._order(other)
        return NotImplemented if order is NotImplemented else order == -1

    def __le__(self, other):
        order = self._order(other)
        return NotImplemented if order is NotImplemented else order in (-1, 0)

    def __gt__(self, other):
        order = self._order(other)
        return NotImplemented if order is NotImplemented else order == 1

    def __ge__(self, other):
        order = self._order(other)
        return NotImplemented if order is NotImplemented else order in (0, 1)

    def limit_denominator(self, max_denominator=1000000):
        if not isinstance(max_denominator, int):
            raise TypeError("max_denominator must be an integer")
        if max_denominator < 1:
            raise ValueError("max_denominator must be positive")
        if self.denominator <= max_denominator:
            return Fraction(self)
        p0, q0, p1, q1 = 0, 1, 1, 0
        n, d = self.as_integer_ratio()
        while True:
            a = n // d
            q = q0 + a * q1
            if q > max_denominator:
                break
            p0, q0, p1, q1 = p1, q1, p0 + a * p1, q
            n, d = d, n - a * d
        k = (max_denominator - q0) // q1
        bound1 = Fraction(p0 + k * p1, q0 + k * q1)
        bound2 = Fraction(p1, q1)
        return bound2 if abs(bound2 - self) <= abs(bound1 - self) else bound1
