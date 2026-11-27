from math import (
    pi, e, tau, inf, nan, sqrt as _sqrt, exp as _exp, log as _log, atan2 as _atan2,
    sin as _sin, cos as _cos, hypot as _hypot, copysign as _copysign,
    isfinite as _isfinite, isinf as _isinf, isnan as _isnan,
)

infj = complex(0, inf)
nanj = complex(0, nan)


def phase(z, /):
    z = complex(z)
    return _atan2(z.imag, z.real)


def polar(z, /):
    z = complex(z)
    return abs(z), phase(z)


def rect(r, phi, /):
    return complex(r * _cos(phi), r * _sin(phi))


def exp(z, /):
    z = complex(z)
    return rect(_exp(z.real), z.imag)


def log(z, base=None, /):
    z = complex(z)
    value = complex(_log(abs(z)), phase(z))
    return value if base is None else value / log(base)


def log10(z, /):
    return log(z, 10)


def sqrt(z, /):
    z = complex(z)
    if z.imag == 0:
        if z.real >= 0:
            return complex(_sqrt(z.real), z.imag)
        return complex(0, _copysign(_sqrt(-z.real), z.imag))
    magnitude = abs(z)
    if z.real >= 0:
        real = _sqrt((magnitude + z.real) / 2)
        return complex(real, z.imag / (2 * real))
    imaginary = _copysign(_sqrt((magnitude - z.real) / 2), z.imag)
    return complex(z.imag / (2 * imaginary), imaginary)


def _sinh(x):
    return (_exp(x) - _exp(-x)) / 2


def _cosh(x):
    return (_exp(x) + _exp(-x)) / 2


def sin(z, /):
    z = complex(z)
    return complex(_sin(z.real) * _cosh(z.imag), _cos(z.real) * _sinh(z.imag))


def cos(z, /):
    z = complex(z)
    return complex(_cos(z.real) * _cosh(z.imag), -_sin(z.real) * _sinh(z.imag))


def tan(z, /):
    return sin(z) / cos(z)


def sinh(z, /):
    z = complex(z)
    return complex(_sinh(z.real) * _cos(z.imag), _cosh(z.real) * _sin(z.imag))


def cosh(z, /):
    z = complex(z)
    return complex(_cosh(z.real) * _cos(z.imag), _sinh(z.real) * _sin(z.imag))


def tanh(z, /):
    return sinh(z) / cosh(z)


def isfinite(z, /):
    z = complex(z)
    return _isfinite(z.real) and _isfinite(z.imag)


def isinf(z, /):
    z = complex(z)
    return _isinf(z.real) or _isinf(z.imag)


def isnan(z, /):
    z = complex(z)
    return _isnan(z.real) or _isnan(z.imag)


def isclose(a, b, *, rel_tol=1e-9, abs_tol=0.0):
    if rel_tol < 0 or abs_tol < 0:
        raise ValueError("tolerances must be nonnegative")
    a, b = complex(a), complex(b)
    if a == b:
        return True
    if isinf(a) or isinf(b):
        return False
    return abs(a - b) <= max(rel_tol * max(abs(a), abs(b)), abs_tol)


def asin(z, /):
    from math import asin as real_asin, acosh as real_acosh
    z = complex(z)
    x, y = z.real, z.imag
    if y == 0.0:
        if abs(x) <= 1:
            return complex(real_asin(x), y)
        return complex(_copysign(pi / 2, x), _copysign(real_acosh(abs(x)), y))
    if x < 0:
        return -asin(-z)
    answer = log(1j * z + sqrt(1 - z * z))
    return complex(answer.imag, -answer.real)


def acos(z, /):
    value = asin(z)
    return complex(pi / 2 - value.real, -value.imag)


def atan(z, /):
    from math import atan as real_atan
    z = complex(z)
    if z.imag == 0:
        return complex(real_atan(z.real), z.imag)
    value = log(1 - 1j * z) - log(1 + 1j * z)
    return complex(-value.imag / 2, value.real / 2)


def asinh(z, /):
    from math import asinh as real_asinh
    z = complex(z)
    if z.imag == 0:
        return complex(real_asinh(z.real), z.imag)
    if z.real < 0:
        return -asinh(-z)
    if z.real == 0 and abs(z.imag) <= 1:
        return complex(z.real, asin(z.imag).real)
    return log(z + sqrt(z * z + 1))


def acosh(z, /):
    from math import acosh as real_acosh, acos as real_acos
    z = complex(z)
    if z.imag == 0:
        if z.real >= 1:
            return complex(real_acosh(z.real), z.imag)
        if z.real >= -1:
            return complex(0, _copysign(real_acos(z.real), z.imag))
        return complex(real_acosh(-z.real), _copysign(pi, z.imag))
    return log(z + sqrt(z + 1) * sqrt(z - 1))


def atanh(z, /):
    from math import atanh as real_atanh
    z = complex(z)
    if z.imag == 0:
        if abs(z.real) <= 1:
            return complex(real_atanh(z.real), z.imag)
        return complex(real_atanh(1 / z.real), _copysign(pi / 2, z.imag))
    return (log(1 + z) - log(1 - z)) / 2.0
