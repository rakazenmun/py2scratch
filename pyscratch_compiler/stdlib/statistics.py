from collections import Counter as _Counter, namedtuple as _namedtuple
from fractions import Fraction as _Fraction
from decimal import Decimal as _Decimal
from itertools import repeat
import random
from math import fsum, sqrt, log, exp, fabs, hypot, erf, tau, isfinite


class StatisticsError(ValueError):
    pass


def _ratio(value):
    if isinstance(value, int):
        return _Fraction(value)
    numerator, denominator = value.as_integer_ratio()
    return _Fraction(numerator, denominator)


def _numeric_kind(values):
    kind = int
    for value in values:
        current = type(value)
        if current is bool:
            current = int
        if current not in (int, float, _Fraction, _Decimal):
            raise TypeError("unsupported statistics numeric type")
        if current is _Decimal:
            if kind not in (int, _Decimal):
                raise TypeError("cannot mix Decimal with other non-integer types")
            kind = _Decimal
        elif kind is _Decimal and current is not int:
            raise TypeError("cannot mix Decimal with other non-integer types")
        elif current is float:
            kind = float
        elif current is _Fraction and kind is int:
            kind = _Fraction
    return kind


def _convert_fraction(value, kind):
    if kind is _Fraction:
        return value
    if kind is _Decimal:
        return _Decimal(value.numerator) / _Decimal(value.denominator)
    if kind is int and value.denominator == 1:
        return value.numerator
    return float(value)


def mean(data):
    values = list(data)
    if not values:
        raise StatisticsError("mean requires at least one data point")
    kind = _numeric_kind(values)
    if any(not isfinite(float(value)) for value in values):
        return sum(values) / len(values)
    total = sum((_ratio(value) for value in values), _Fraction(0))
    return _convert_fraction(total / len(values), kind)


def fmean(data, weights=None):
    values = list(data)
    if not values:
        raise StatisticsError("fmean requires at least one data point")
    if weights is None:
        return fsum(values) / len(values)
    weights = list(weights)
    if len(weights) != len(values):
        raise StatisticsError("data and weights must be the same length")
    total = fsum(weights)
    if not total:
        raise StatisticsError("sum of weights must be nonzero")
    return fsum(float(value) * float(weight) for value, weight in zip(values, weights)) / total


def geometric_mean(data):
    values = list(data)
    if not values or any(value <= 0 for value in values):
        raise StatisticsError("geometric mean requires positive data")
    return exp(fsum(log(value) for value in values) / len(values))


def harmonic_mean(data, weights=None):
    values = list(data)
    if not values:
        raise StatisticsError("harmonic mean requires data")
    if weights is None:
        weights = [1] * len(values)
    else:
        weights = list(weights)
    if len(values) != len(weights):
        raise StatisticsError("data and weights must be the same length")
    if any(value < 0 for value in values) or any(weight < 0 for weight in weights):
        raise StatisticsError("harmonic mean requires nonnegative values")
    if not any(weights):
        raise StatisticsError("sum of weights must be positive")
    if any(value == 0 and weight != 0 for value, weight in zip(values, weights)):
        return 0
    kind = _numeric_kind(values + weights)
    numerator = sum((_ratio(weight) for weight in weights), _Fraction(0))
    denominator = sum((_ratio(weight) / _ratio(value) for value, weight in zip(values, weights) if weight), _Fraction(0))
    return _convert_fraction(numerator / denominator, kind)


def median(data):
    values = sorted(data)
    size = len(values)
    if not size:
        raise StatisticsError("no median for empty data")
    mid = size // 2
    if size % 2:
        return values[mid]
    return (values[mid - 1] + values[mid]) / 2


def median_low(data):
    values = sorted(data)
    if not values:
        raise StatisticsError("no median for empty data")
    return values[(len(values) - 1) // 2]


def median_high(data):
    values = sorted(data)
    if not values:
        raise StatisticsError("no median for empty data")
    return values[len(values) // 2]


def median_grouped(data, interval=1.0):
    values = sorted(data)
    n = len(values)
    if not n:
        raise StatisticsError("no median for empty data")
    middle = values[n // 2]
    first = 0
    while values[first] != middle:
        first += 1
    last = first
    while last < n and values[last] == middle:
        last += 1
    return float(middle) - float(interval) / 2.0 + float(interval) * (n / 2.0 - first) / (last - first)


def mode(data):
    counts = _Counter(data).most_common(1)
    if not counts:
        raise StatisticsError("no mode for empty data")
    return counts[0][0]


def multimode(data):
    counts = _Counter(data)
    biggest = max(counts.values(), default=0)
    return [value for value, count in counts.items() if count == biggest]


def _variance(data, center, sample):
    values = list(data)
    n = len(values)
    if n < (2 if sample else 1):
        raise StatisticsError("insufficient data for variance")
    kind = _numeric_kind(values)
    if any(not isfinite(float(value)) for value in values):
        return float("nan") if kind is not _Decimal else _Decimal("NaN")
    ratios = [_ratio(value) for value in values]
    middle = sum(ratios, _Fraction(0)) / n if center is None else _ratio(center)
    differences = [value - middle for value in ratios]
    total = sum((value * value for value in differences), _Fraction(0))
    return _convert_fraction(total / (n - int(sample)), kind)


def variance(data, xbar=None):
    return _variance(data, xbar, True)


def pvariance(data, mu=None):
    return _variance(data, mu, False)


def _std(value):
    if isinstance(value, _Decimal):
        return value.sqrt() if hasattr(value, "sqrt") else _Decimal(str(sqrt(float(value))))
    return sqrt(float(value))


def stdev(data, xbar=None):
    return _std(variance(data, xbar))


def pstdev(data, mu=None):
    return _std(pvariance(data, mu))


def covariance(x, y, /):
    x, y = list(x), list(y)
    n = len(x)
    if n != len(y) or n < 2:
        raise StatisticsError("covariance requires equal-length data with at least two values")
    mx, my = fmean(x), fmean(y)
    return fsum((a - mx) * (b - my) for a, b in zip(x, y)) / (n - 1)


def _ranks(values):
    ranks = [0.0] * len(values)
    indices = sorted(range(len(values)), key=lambda i: values[i])
    left = 0
    while left < len(indices):
        right = left + 1
        while right < len(indices) and values[indices[right]] == values[indices[left]]:
            right += 1
        rank = (left + right + 1.0) / 2.0
        for index in range(left, right):
            ranks[indices[index]] = rank
        left = right
    return ranks


def correlation(x, y, /, *, method="linear"):
    x, y = list(x), list(y)
    if len(x) != len(y) or len(x) < 2:
        raise StatisticsError("correlation requires equal-length data with at least two values")
    if method == "ranked":
        x, y = _ranks(x), _ranks(y)
    elif method != "linear":
        raise ValueError("unknown correlation method")
    mx, my = fmean(x), fmean(y)
    dx, dy = [value - mx for value in x], [value - my for value in y]
    xx, yy = fsum(value * value for value in dx), fsum(value * value for value in dy)
    if xx == 0 or yy == 0:
        raise StatisticsError("at least one input is constant")
    return fsum(a * b for a, b in zip(dx, dy)) / (sqrt(xx) * sqrt(yy))


_LinearRegression = _namedtuple("LinearRegression", "slope intercept")


def linear_regression(x, y, /, *, proportional=False):
    x, y = list(x), list(y)
    if len(x) != len(y) or len(x) < 2:
        raise StatisticsError("linear regression requires equal-length data with at least two values")
    mx, my = (0.0, 0.0) if proportional else (fmean(x), fmean(y))
    dx, dy = [value - mx for value in x], [value - my for value in y]
    denominator = fsum(value * value for value in dx)
    if denominator == 0:
        raise StatisticsError("x is constant")
    slope = fsum(a * b for a, b in zip(dx, dy)) / denominator
    return _LinearRegression(slope, 0.0 if proportional else my - slope * mx)


def _mean_stdev(data):
    values = list(data)
    return float(mean(values)), float(stdev(values))


_SQRT2 = sqrt(2.0)


def quantiles(data, *, n=4, method='exclusive'):
    if n < 1:
        raise StatisticsError('n must be at least 1')
    data = sorted(data)
    ld = len(data)
    if ld < 2:
        raise StatisticsError('must have at least two data points')
    if method == 'inclusive':
        m = ld - 1
        result = []
        for i in range(1, n):
            j, delta = divmod(i * m, n)
            interpolated = (data[j] * (n - delta) + data[j + 1] * delta) / n
            result.append(interpolated)
        return result
    if method == 'exclusive':
        m = ld + 1
        result = []
        for i in range(1, n):
            j = i * m // n
            j = 1 if j < 1 else ld - 1 if j > ld - 1 else j
            delta = i * m - j * n
            interpolated = (data[j - 1] * (n - delta) + data[j] * delta) / n
            result.append(interpolated)
        return result
    raise ValueError(f'Unknown method: {method!r}')

def _normal_dist_inv_cdf(p, mu, sigma):
    q = p - 0.5
    if fabs(q) <= 0.425:
        r = 0.180625 - q * q
        num = (((((((2509.0809287301227 * r + 33430.57558358813) * r + 67265.7709270087) * r + 45921.95393154987) * r + 13731.69376550946) * r + 1971.5909503065513) * r + 133.14166789178438) * r + 3.3871328727963665) * q
        den = ((((((5226.495278852854 * r + 28729.085735721943) * r + 39307.89580009271) * r + 21213.794301586597) * r + 5394.196021424751) * r + 687.1870074920579) * r + 42.31333070160091) * r + 1.0
        x = num / den
        return mu + x * sigma
    r = p if q <= 0.0 else 1.0 - p
    r = sqrt(-log(r))
    if r <= 5.0:
        r = r - 1.6
        num = ((((((0.0007745450142783414 * r + 0.022723844989269184) * r + 0.2417807251774506) * r + 1.2704582524523684) * r + 3.6478483247632045) * r + 5.769497221460691) * r + 4.630337846156546) * r + 1.4234371107496835
        den = ((((((1.0507500716444169e-09 * r + 0.0005475938084995345) * r + 0.015198666563616457) * r + 0.14810397642748008) * r + 0.6897673349851) * r + 1.6763848301838038) * r + 2.053191626637759) * r + 1.0
    else:
        r = r - 5.0
        num = ((((((2.0103343992922881e-07 * r + 2.7115555687434876e-05) * r + 0.0012426609473880784) * r + 0.026532189526576124) * r + 0.29656057182850487) * r + 1.7848265399172913) * r + 5.463784911164114) * r + 6.657904643501103
        den = ((((((2.0442631033899397e-15 * r + 1.421511758316446e-07) * r + 1.8463183175100548e-05) * r + 0.0007868691311456133) * r + 0.014875361290850615) * r + 0.1369298809227358) * r + 0.599832206555888) * r + 1.0
    x = num / den
    if q < 0.0:
        x = -x
    return mu + x * sigma

class NormalDist:
    __slots__ = {'_mu': 'Arithmetic mean of a normal distribution', '_sigma': 'Standard deviation of a normal distribution'}

    def __init__(self, mu=0.0, sigma=1.0):
        if sigma < 0.0:
            raise StatisticsError('sigma must be non-negative')
        self._mu = float(mu)
        self._sigma = float(sigma)

    @classmethod
    def from_samples(cls, data):
        return cls(*_mean_stdev(data))

    def samples(self, n, *, seed=None):
        gauss = random.gauss if seed is None else random.Random(seed).gauss
        mu, sigma = (self._mu, self._sigma)
        return [gauss(mu, sigma) for _ in repeat(None, n)]

    def pdf(self, x):
        variance = self._sigma * self._sigma
        if not variance:
            raise StatisticsError('pdf() not defined when sigma is zero')
        diff = x - self._mu
        return exp(diff * diff / (-2.0 * variance)) / sqrt(tau * variance)

    def cdf(self, x):
        if not self._sigma:
            raise StatisticsError('cdf() not defined when sigma is zero')
        return 0.5 * (1.0 + erf((x - self._mu) / (self._sigma * _SQRT2)))

    def inv_cdf(self, p):
        if p <= 0.0 or p >= 1.0:
            raise StatisticsError('p must be in the range 0.0 < p < 1.0')
        return _normal_dist_inv_cdf(p, self._mu, self._sigma)

    def quantiles(self, n=4):
        return [self.inv_cdf(i / n) for i in range(1, n)]

    def overlap(self, other):
        if not isinstance(other, NormalDist):
            raise TypeError('Expected another NormalDist instance')
        X, Y = (self, other)
        if (Y._sigma, Y._mu) < (X._sigma, X._mu):
            X, Y = (Y, X)
        X_var, Y_var = (X.variance, Y.variance)
        if not X_var or not Y_var:
            raise StatisticsError('overlap() not defined when sigma is zero')
        dv = Y_var - X_var
        dm = fabs(Y._mu - X._mu)
        if not dv:
            return 1.0 - erf(dm / (2.0 * X._sigma * _SQRT2))
        a = X._mu * Y_var - Y._mu * X_var
        b = X._sigma * Y._sigma * sqrt(dm * dm + dv * log(Y_var / X_var))
        x1 = (a + b) / dv
        x2 = (a - b) / dv
        return 1.0 - (fabs(Y.cdf(x1) - X.cdf(x1)) + fabs(Y.cdf(x2) - X.cdf(x2)))

    def zscore(self, x):
        if not self._sigma:
            raise StatisticsError('zscore() not defined when sigma is zero')
        return (x - self._mu) / self._sigma

    @property
    def mean(self):
        return self._mu

    @property
    def median(self):
        return self._mu

    @property
    def mode(self):
        return self._mu

    @property
    def stdev(self):
        return self._sigma

    @property
    def variance(self):
        return self._sigma * self._sigma

    def __add__(x1, x2):
        if isinstance(x2, NormalDist):
            return NormalDist(x1._mu + x2._mu, hypot(x1._sigma, x2._sigma))
        return NormalDist(x1._mu + x2, x1._sigma)

    def __sub__(x1, x2):
        if isinstance(x2, NormalDist):
            return NormalDist(x1._mu - x2._mu, hypot(x1._sigma, x2._sigma))
        return NormalDist(x1._mu - x2, x1._sigma)

    def __mul__(x1, x2):
        return NormalDist(x1._mu * x2, x1._sigma * fabs(x2))

    def __truediv__(x1, x2):
        return NormalDist(x1._mu / x2, x1._sigma / fabs(x2))

    def __pos__(x1):
        return NormalDist(x1._mu, x1._sigma)

    def __neg__(x1):
        return NormalDist(-x1._mu, x1._sigma)
    __radd__ = __add__

    def __rsub__(x1, x2):
        return -(x1 - x2)
    __rmul__ = __mul__

    def __eq__(x1, x2):
        if not isinstance(x2, NormalDist):
            return NotImplemented
        return x1._mu == x2._mu and x1._sigma == x2._sigma

    def __hash__(self):
        return hash((self._mu, self._sigma))

    def __repr__(self):
        return f'{type(self).__name__}(mu={self._mu!r}, sigma={self._sigma!r})'

    def __getstate__(self):
        return (self._mu, self._sigma)

    def __setstate__(self, state):
        self._mu, self._sigma = state
