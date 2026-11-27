pi = 3.141592653589793
tau = 6.283185307179586
e = 2.718281828459045


def _integer(value):
    if not isinstance(value, int):
        raise TypeError("expected an integer")
    return value


def _natural(value):
    _integer(value)
    if value < 0:
        raise ValueError("expected a nonnegative integer")
    return value


def factorial(n, /):
    _natural(n)
    result = 1
    while n > 1:
        result *= n
        n -= 1
    return result


def gcd(*integers):
    answer = 0
    for value in integers:
        a, b = answer, abs(_integer(value))
        while b:
            a, b = b, a % b
        answer = a
    return answer


def lcm(*integers):
    answer = 1
    for value in integers:
        value = abs(_integer(value))
        if answer and value:
            answer = answer // gcd(answer, value) * value
        else:
            answer = 0
    return answer


def isqrt(n, /):
    _natural(n)
    if n < 2:
        return n
    estimate = 1 << ((n.bit_length() + 1) // 2)
    while True:
        next_estimate = (estimate + n // estimate) // 2
        if next_estimate >= estimate:
            return estimate
        estimate = next_estimate


def comb(n, k, /):
    _natural(n)
    _natural(k)
    if k > n:
        return 0
    if n - k < k:
        k = n - k
    answer = 1
    for i in range(1, k + 1):
        answer = answer * (n - i + 1) // i
    return answer


def perm(n, k=None, /):
    _natural(n)
    if k is None:
        return factorial(n)
    _natural(k)
    if k > n:
        return 0
    answer = 1
    for value in range(n - k + 1, n + 1):
        answer *= value
    return answer


def prod(iterable, /, *, start=1):
    for item in iterable:
        start *= item
    return start


inf = float("inf")
nan = float("nan")


def isclose(a, b, *, rel_tol=1e-9, abs_tol=0.0):
    if rel_tol < 0 or abs_tol < 0:
        raise ValueError("tolerances must be non-negative")
    a, b = float(a), float(b)
    if a == b:
        return True
    if isinf(a) or isinf(b):
        return False
    difference = abs(a - b)
    return difference <= abs_tol or difference <= abs(rel_tol * a) or difference <= abs(rel_tol * b)


def hypot(*coordinates):
    magnitudes = [abs(float(value)) for value in coordinates]
    if inf in magnitudes:
        return inf
    if any(isnan(value) for value in magnitudes):
        return nan
    scale = max(magnitudes, default=0.0)
    if scale == 0:
        return 0.0
    return scale * sqrt(sum((value / scale) ** 2 for value in magnitudes))


def dist(p, q, /):
    return hypot(*(left - right for left, right in zip(p, q, strict=True)))


def fmod(x, y, /):
    x, y = float(x), float(y)
    if isnan(x) or isnan(y):
        return nan
    if isinf(x) or y == 0:
        raise ValueError("math domain error")
    if isinf(y):
        return x
    return copysign(abs(x) % abs(y), x)


def modf(x, /):
    x = float(x)
    if isnan(x):
        return x, x
    if isinf(x):
        return copysign(0.0, x), x
    whole = float(trunc(x))
    return copysign(abs(x - whole), x), copysign(abs(whole), x)


def expm1(x, /):
    x = float(x)
    if not isfinite(x):
        return x if isnan(x) or x > 0 else -1.0
    if abs(x) >= 0.5:
        return exp(x) - 1.0
    term = result = x
    for n in range(2, 80):
        term *= x / n
        updated = result + term
        if updated == result:
            break
        result = updated
    return result


def log1p(x, /):
    x = float(x)
    if isnan(x) or x == inf:
        return x
    if x <= -1:
        raise ValueError("math domain error")
    if x == 0:
        return x
    y = 1.0 + x
    if y == 1.0:
        return x
    return log(y) * x / (y - 1.0)


def exp2(x, /):
    x = float(x)
    if isnan(x):
        return nan
    if isinf(x):
        return inf if x > 0 else 0.0
    if x > 1024:
        raise OverflowError("math range error")
    if x < -1075:
        return 0.0
    result = 2.0 ** x
    if isinf(result):
        raise OverflowError("math range error")
    return result


def sinh(x, /):
    x = float(x)
    if not isfinite(x) or x == 0:
        return x
    a = abs(x)
    if a < 1.0:
        t = expm1(a)
        result = (t + t / (t + 1.0)) / 2.0
    elif a < 700:
        result = (exp(a) - exp(-a)) / 2.0
    else:
        result = exp(a - log(2.0))
    return copysign(result, x)


def cosh(x, /):
    x = abs(float(x))
    if not isfinite(x):
        return x
    if x < 700:
        return (exp(x) + exp(-x)) / 2.0
    return exp(x - log(2.0))


def tanh(x, /):
    x = float(x)
    if isnan(x) or x == 0:
        return x
    a = abs(x)
    if a > 20:
        return copysign(1.0, x)
    t = expm1(2.0 * a)
    return copysign(t / (t + 2.0), x)


def asinh(x, /):
    x = float(x)
    if not isfinite(x) or x == 0:
        return x
    a = abs(x)
    if a > 1e154:
        return copysign(log(a) + log(2.0), x)
    return copysign(log1p(a + a * a / (1.0 + sqrt(1.0 + a * a))), x)


def acosh(x, /):
    x = float(x)
    if isnan(x) or x == inf:
        return x
    if x < 1.0:
        raise ValueError("math domain error")
    if x > 1e154:
        return log(x) + log(2.0)
    return log1p((x - 1.0) + sqrt(x - 1.0) * sqrt(x + 1.0))


def atanh(x, /):
    x = float(x)
    if isnan(x) or x == 0:
        return x
    a = abs(x)
    if a >= 1.0:
        raise ValueError("math domain error")
    return copysign(0.5 * log1p(2.0 * a / (1.0 - a)), x)


def cbrt(x, /):
    x = float(x)
    if not isfinite(x) or x == 0:
        return x
    a = abs(x)
    estimate = a ** (1.0 / 3.0)
    for _ in range(3):
        estimate = (2.0 * estimate + (a / estimate) / estimate) / 3.0
    return copysign(estimate, x)


def ldexp(x, i, /):
    x = float(x)
    _integer(i)
    if not isfinite(x) or x == 0:
        return x
    if i > 4096:
        raise OverflowError("math range error")
    if i < -4096:
        return copysign(0.0, x)
    while i > 512:
        x *= 2.0 ** 512
        i -= 512
        if isinf(x):
            raise OverflowError("math range error")
    while i < -512:
        x *= 2.0 ** -512
        i += 512
        if not x:
            return x
    result = x * 2.0 ** i
    if isinf(result):
        raise OverflowError("math range error")
    return result


def frexp(x, /):
    x = float(x)
    if not isfinite(x) or x == 0:
        return x, 0
    numerator, denominator = abs(x).as_integer_ratio()
    exponent = numerator.bit_length() - denominator.bit_length()
    if exponent >= 0:
        if numerator < denominator << exponent:
            exponent -= 1
    elif numerator << -exponent < denominator:
        exponent -= 1
    exponent += 1
    return ldexp(x, -exponent), exponent


def pow(x, y, /):
    x, y = float(x), float(y)
    if y == 0 or x == 1:
        return 1.0
    if isnan(x) or isnan(y):
        return nan
    if isinf(y):
        if abs(x) == 1:
            return 1.0
        return inf if (abs(x) > 1) == (y > 0) else 0.0
    if x == 0 and y < 0:
        raise ValueError("math domain error")
    if x < 0 and isfinite(x) and not y.is_integer():
        raise ValueError("math domain error")
    if isinf(x):
        negative = x < 0 and y.is_integer() and fmod(abs(y), 2.0) == 1
        result = inf if y > 0 else 0.0
        return -result if negative else result
    result = x ** y
    if isinf(result):
        raise OverflowError("math range error")
    return float(result)


def remainder(x, y, /):
    x, y = float(x), float(y)
    if isnan(x) or isnan(y):
        return nan
    if isinf(x) or y == 0:
        raise ValueError("math domain error")
    if isinf(y):
        return x
    a, b = abs(x), abs(y)
    r = fmod(a, b)
    complement = b - r
    if r > complement:
        r -= b
    elif r == complement:
        odd = a >= b if isinf(b * 2.0) else fmod(a, b * 2.0) >= b
        if odd:
            r -= b
    if r == 0:
        return copysign(0.0, x)
    return r if x >= 0 else -r


def fsum(seq, /):
    partials = []
    positive_inf = negative_inf = saw_nan = False
    for value in seq:
        x = float(value)
        if not isfinite(x):
            if isnan(x):
                saw_nan = True
            elif x > 0:
                positive_inf = True
            else:
                negative_inf = True
            continue
        updated = []
        for y in partials:
            if abs(x) < abs(y):
                x, y = y, x
            hi = x + y
            lo = y - (hi - x)
            if isinf(hi):
                raise OverflowError("intermediate overflow in fsum")
            if lo:
                updated.append(lo)
            x = hi
        if x:
            updated.append(x)
        partials = updated
    if positive_inf and negative_inf:
        raise ValueError("-inf + inf in fsum")
    if saw_nan:
        return nan
    if positive_inf or negative_inf:
        return inf if positive_inf else -inf
    hi = 0.0
    lo = 0.0
    while partials:
        x, y = hi, partials.pop()
        hi = x + y
        lo = y - (hi - x)
        if lo:
            break
    if partials and ((lo < 0 and partials[-1] < 0) or (lo > 0 and partials[-1] > 0)):
        y = lo * 2.0
        x = hi + y
        if y == x - hi:
            hi = x
    return hi


def sumprod(p, q, /):
    pairs = list(zip(p, q, strict=True))
    if all(isinstance(a, int) and isinstance(b, int) for a, b in pairs):
        return sum(a * b for a, b in pairs)
    if all(isinstance(a, (int, float)) and isinstance(b, (int, float)) for a, b in pairs):
        return fsum(float(a) * float(b) for a, b in pairs)
    return sum(a * b for a, b in pairs)


_LANCZOS = (0.99999999999980993, 676.5203681218851, -1259.1392167224028,
            771.32342877765313, -176.61502916214059, 12.507343278686905,
            -0.13857109526572012, 9.984369578019572e-6, 1.5056327351493116e-7)


def _lgamma_positive(x):
    if x < 0.5:
        return log(pi) - log(sin(pi * x)) - _lgamma_positive(1.0 - x)
    z = x - 1.0
    total = _LANCZOS[0]
    for index in range(1, len(_LANCZOS)):
        total += _LANCZOS[index] / (z + index)
    t = z + 7.5
    return 0.9189385332046727 + (z + 0.5) * log(t) - t + log(total)


def lgamma(x, /):
    x = float(x)
    if isnan(x) or isinf(x):
        return abs(x)
    if x <= 0 and x.is_integer():
        raise ValueError("math domain error")
    if x == 1 or x == 2:
        return 0.0
    if x < 0.5:
        # Reduce the sine argument before reflection to keep its sign and precision.
        angle = pi * (x - floor(x))
        sign = -1 if floor(x) % 2 else 1
        result = log(pi) - log(abs(sign * sin(angle))) - _lgamma_positive(1.0 - x)
    else:
        result = _lgamma_positive(x)
    if isinf(result):
        raise OverflowError("math range error")
    return result


def gamma(x, /):
    x = float(x)
    if isnan(x) or x == inf:
        return x
    if x == -inf or x <= 0 and x.is_integer():
        raise ValueError("math domain error")
    if x > 0 and x.is_integer() and x <= 23:
        return float(factorial(int(x) - 1))
    result = exp(lgamma(x))
    if x < 0 and floor(x) % 2:
        result = -result
    return result


def _erf_small(x):
    term = result = x
    xx = x * x
    for n in range(1, 100):
        term *= -xx / n
        updated = result + term / (2 * n + 1)
        if updated == result:
            break
        result = updated
    return 1.1283791670955126 * result


def _erfc_positive(x):
    if x < 1.5:
        return 1.0 - _erf_small(x)
    if x > 27.3:
        return 0.0
    t = x * x
    b = t + 0.5
    c = 1e300
    d = 1.0 / b
    h = d
    for i in range(1, 300):
        an = -i * (i - 0.5)
        b += 2.0
        d = b + an * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = b + an / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 2e-16:
            break
    return exp(-t + 0.5 * log(t) - 0.5723649429247001) * h


def erf(x, /):
    x = float(x)
    if isnan(x) or x == 0:
        return x
    a = abs(x)
    result = _erf_small(a) if a < 1.5 else 1.0 - _erfc_positive(a)
    return copysign(result, x)


def erfc(x, /):
    x = float(x)
    if isnan(x):
        return x
    result = _erfc_positive(abs(x))
    return result if x >= 0 else 2.0 - result


def _float_rank(value):
    from struct import pack, unpack
    bits = unpack(">Q", pack(">d", value))[0]
    sign = 1 << 63
    return sign - (bits & (sign - 1)) if bits & sign else sign + bits


def _rank_float(rank, negative_zero):
    from struct import pack, unpack
    sign = 1 << 63
    bits = sign | (sign - rank) if rank < sign else rank - sign
    if rank == sign and negative_zero:
        bits = sign
    return unpack(">d", pack(">Q", bits))[0]


def nextafter(x, y, /, *, steps=1):
    x, y = float(x), float(y)
    _natural(steps)
    if not steps:
        return x
    if isnan(x) or isnan(y):
        return nan
    if x == y:
        return y
    a, b = _float_rank(x), _float_rank(y)
    distance = abs(b - a)
    if steps >= distance:
        return y
    direction = 1 if b > a else -1
    return _rank_float(a + direction * steps, direction > 0)


def ulp(x, /):
    x = abs(float(x))
    if not isfinite(x):
        return x
    greater = nextafter(x, inf)
    if isinf(greater):
        return x - nextafter(x, -inf)
    return greater - x
