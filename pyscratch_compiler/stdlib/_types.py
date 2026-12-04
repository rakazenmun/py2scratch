def _type_label(value):
    if _is_type(value):
        return value.__name__
    return repr(value)


class _GenericAlias:
    def __init__(self, origin, arguments):
        self.__origin__ = origin
        self.__args__ = arguments if isinstance(arguments, tuple) else (arguments,)

    def __repr__(self):
        return _type_label(self.__origin__) + "[" + ", ".join(_type_label(item) for item in self.__args__) + "]"

    def __eq__(self, other):
        return isinstance(other, _GenericAlias) and self.__origin__ == other.__origin__ and self.__args__ == other.__args__

    def __call__(self, *args, **kwargs):
        return self.__origin__(*args, **kwargs)

    def __mro_entries__(self, bases):
        return (self.__origin__,)

    def __or__(self, other):
        return _type_union(self, other)

    def __ror__(self, other):
        return _type_union(other, self)


class _TypeUnion:
    def __init__(self, arguments):
        self.__args__ = tuple(arguments)

    def __repr__(self):
        return " | ".join("None" if arg is type(None) else _type_label(arg) for arg in self.__args__)

    def __eq__(self, other):
        return isinstance(other, _TypeUnion) and len(self.__args__) == len(other.__args__) and all(arg in other.__args__ for arg in self.__args__)

    def __or__(self, other):
        return _type_union(self, other)

    def __ror__(self, other):
        return _type_union(other, self)


def _type_union(left, right):
    arguments = []
    for value in (left, right):
        if value is None:
            value = type(None)
        if isinstance(value, _TypeUnion):
            members = value.__args__
        elif _is_type(value) or isinstance(value, _GenericAlias):
            members = (value,)
        else:
            raise TypeError("union operands must be types")
        for member in members:
            if not any(member == previous for previous in arguments):
                arguments.append(member)
    return arguments[0] if len(arguments) == 1 else _TypeUnion(arguments)


class complex:
    def __init__(self, real=0, imag=0):
        if isinstance(real, str):
            if imag != 0:
                raise TypeError("second argument cannot accompany a string")
            parts = real.strip()
            if parts.startswith("(") and parts.endswith(")"):
                parts = parts[1:-1].strip()
            if parts.endswith(("j", "J")):
                parts = parts[:-1]
                split = -1
                for index in range(1, len(parts)):
                    if parts[index] in "+-" and parts[index - 1] not in "eE":
                        split = index
                if split < 0:
                    real, imag = 0, _imaginary_coefficient(parts)
                else:
                    real, imag = float(parts[:split]), _imaginary_coefficient(parts[split:])
            else:
                real = float(parts)
        if isinstance(real, complex):
            real, imag = real.real - (imag.imag if isinstance(imag, complex) else 0), real.imag + (imag.real if isinstance(imag, complex) else imag)
        elif isinstance(imag, complex):
            real, imag = real - imag.imag, imag.real
        self.real = float(real)
        self.imag = float(imag)

    def __bool__(self):
        return bool(self.real or self.imag)

    def __eq__(self, other):
        if isinstance(other, complex):
            return self.real == other.real and self.imag == other.imag
        if isinstance(other, (int, float, bool)):
            return self.real == other and self.imag == 0
        return NotImplemented

    def __add__(self, other):
        if not isinstance(other, (complex, int, float, bool)):
            return NotImplemented
        other = complex(other)
        return complex(self.real + other.real, self.imag + other.imag)

    __radd__ = __add__

    def __sub__(self, other):
        if not isinstance(other, (complex, int, float, bool)):
            return NotImplemented
        return self + -complex(other)

    def __rsub__(self, other):
        if not isinstance(other, (complex, int, float, bool)):
            return NotImplemented
        return complex(other) + -self

    def __mul__(self, other):
        if not isinstance(other, (complex, int, float, bool)):
            return NotImplemented
        other = complex(other)
        a, b, c, d = self.real, self.imag, other.real, other.imag
        return complex(a * c - b * d, a * d + b * c)

    __rmul__ = __mul__

    def __truediv__(self, other):
        if not isinstance(other, (complex, int, float, bool)):
            return NotImplemented
        other = complex(other)
        a, b, c, d = self.real, self.imag, other.real, other.imag
        if not other:
            raise ZeroDivisionError("complex division by zero")
        if abs(c) >= abs(d):
            r = d / c
            denominator = c + d * r
            return complex((a + b * r) / denominator, (b - a * r) / denominator)
        r = c / d
        denominator = c * r + d
        return complex((a * r + b) / denominator, (b * r - a) / denominator)

    def __rtruediv__(self, other):
        if not isinstance(other, (complex, int, float, bool)):
            return NotImplemented
        return complex(other) / self

    def __neg__(self):
        return complex(-self.real, -self.imag)

    def __pos__(self):
        return self

    def __abs__(self):
        scale = max(abs(self.real), abs(self.imag))
        if not scale:
            return 0.0
        return scale * ((self.real / scale) ** 2 + (self.imag / scale) ** 2) ** 0.5

    def __pow__(self, exponent):
        if isinstance(exponent, (int, bool)) or isinstance(exponent, float) and exponent.is_integer():
            exponent = int(exponent)
            base = self
            if exponent < 0:
                base, exponent = 1 / base, -exponent
            result = complex(1)
            while exponent:
                if exponent & 1:
                    result = result * base
                exponent >>= 1
                if exponent:
                    base = base * base
            return result
        return NotImplemented

    def conjugate(self):
        return complex(self.real, -self.imag)

    def __repr__(self):
        real = _complex_number_text(self.real)
        imaginary = _complex_number_text(self.imag)
        if self.real == 0 and not real.startswith("-"):
            return imaginary + "j"
        sign = "" if imaginary.startswith("-") else "+"
        return "(" + real + sign + imaginary + "j)"

    __str__ = __repr__


def _complex_number_text(number):
    text = str(number)
    return text[:-2] if text.endswith(".0") else text


def _imaginary_coefficient(text):
    if text == "+" or text == "":
        return 1
    if text == "-":
        return -1
    return float(text)
