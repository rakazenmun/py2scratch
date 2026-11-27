from bisect import bisect_right as _bisect_right
from itertools import accumulate as _accumulate
from math import ceil as _ceil, cos as _cos, floor as _floor, isfinite as _isfinite
from math import log as _log, sin as _sin, sqrt as _sqrt, tau as _tau
from math import exp as _exp, acos as _acos, pi as _pi, e as _e, log2 as _log2, fabs as _fabs, lgamma as _lgamma
from math import isnan as _isnan, isinf as _isinf

NV_MAGICCONST = 4 * _exp(-0.5) / _sqrt(2.0)
LOG4 = _log(4.0)
SG_MAGICCONST = 1.0 + _log(4.5)
TWOPI = _tau
_index = int


class Random:
    def __init__(self, x=None):
        self.seed(x)

    def seed(self, a=None, version=2):
        if a is None:
            a = _entropy_word()
        if isinstance(a, float):
            if _isnan(a):
                a = id(a)
            elif _isinf(a):
                a = 314159 if a > 0 else -314159
            else:
                numerator, denominator = a.as_integer_ratio()
                modulus = (1 << 61) - 1
                hashed = abs(numerator) * pow(denominator, -1, modulus) % modulus
                a = -hashed if numerator < 0 else hashed
                if a == -1:
                    a = -2
            a %= 1 << 64
        elif version == 1 and isinstance(a, (str, bytes)):
            a = a.decode("latin-1") if isinstance(a, bytes) else a
            hashed = ord(a[0]) << 7 if a else 0
            for char in a:
                hashed = ((1000003 * hashed) ^ ord(char)) & ((1 << 64) - 1)
            a = hashed ^ len(a)
        if not isinstance(a, int):
            raise TypeError("this build supports integer, float and version-1 text seeds")
        self._seed = abs(a)
        self._engine = None
        self.gauss_next = None

    def _state(self):
        if self._engine is None:
            n = self._seed
            words = [n % 4294967296]
            n //= 4294967296
            while n:
                words.append(n % 4294967296)
                n //= 4294967296
            self._engine = _seed_words(words)
        return self._engine

    def getstate(self):
        return 3, _get_state(self._state()), self.gauss_next

    def setstate(self, state):
        version, words, gaussian = state
        if version == 2:
            words = tuple(word % 4294967296 for word in words[:-1]) + (words[-1],)
        elif version != 3:
            raise ValueError("unsupported random state version")
        self._engine = _set_state(words)
        self.gauss_next = gaussian

    def random(self):
        state = self._state()
        high = _next_word(state) >> 5
        low = _next_word(state) >> 6
        return (high * 67108864 + low) / 9007199254740992

    def getrandbits(self, k, /):
        if not isinstance(k, int):
            raise TypeError("number of bits must be an integer")
        if k < 0:
            raise ValueError("number of bits must be non-negative")
        if k == 0:
            return 0
        state = self._state()
        result = 0
        shift = 0
        while k > 0:
            word = _next_word(state)
            if k < 32:
                word >>= 32 - k
            result |= word << shift
            k -= 32
            shift += 32
        return result

    def randbytes(self, n):
        value = self.getrandbits(n * 8)
        data = []
        for _ in range(n):
            data.append(value % 256)
            value //= 256
        return bytes(data)

    def _randbelow(self, n):
        k = n.bit_length()
        value = self.getrandbits(k)
        while value >= n:
            value = self.getrandbits(k)
        return value

    def randrange(self, start, stop=None, step=1):
        if not isinstance(start, int) or (stop is not None and not isinstance(stop, int)) or not isinstance(step, int):
            raise TypeError("range arguments must be integers")
        if stop is None:
            if step != 1:
                raise TypeError("step requires a stop argument")
            start, stop = 0, start
        if step > 0:
            size = (stop - start + step - 1) // step
        elif step < 0:
            size = (stop - start + step + 1) // step
        else:
            raise ValueError("zero step for randrange")
        if size <= 0:
            raise ValueError("empty range for randrange")
        return start + step * self._randbelow(size)

    def randint(self, a, b):
        return self.randrange(a, b + 1)

    def choice(self, seq):
        if not len(seq):
            raise IndexError("cannot choose from an empty sequence")
        return seq[self._randbelow(len(seq))]

    def shuffle(self, x):
        for i in range(len(x) - 1, 0, -1):
            j = self._randbelow(i + 1)
            x[i], x[j] = x[j], x[i]

    def sample(self, population, k, *, counts=None):
        if isinstance(population, (set, dict)):
            raise TypeError("sample requires a sequence")
        n = len(population)
        if counts is not None:
            total_counts = list(_accumulate(counts))
            if len(total_counts) != n:
                raise ValueError("the counts and population sizes must match")
            total = total_counts[-1] if total_counts else 0
            if not isinstance(total, int):
                raise TypeError("counts must be integers")
            if total <= 0:
                raise ValueError("total count must be positive")
            return [population[_bisect_right(total_counts, index, 0, n - 1)] for index in self.sample(range(total), k)]
        if not isinstance(k, int):
            raise TypeError("sample size must be an integer")
        if not 0 <= k <= n:
            raise ValueError("sample size outside the population")
        set_size = 21
        if k > 5:
            power = 1
            while power < 3 * k:
                power *= 4
            set_size += power
        result = []
        if n <= set_size:
            pool = list(population)
            for i in range(k):
                j = self._randbelow(n - i)
                result.append(pool[j])
                pool[j] = pool[n - 1 - i]
        else:
            selected = set()
            for _ in range(k):
                j = self._randbelow(n)
                while j in selected:
                    j = self._randbelow(n)
                selected.add(j)
                result.append(population[j])
        return result

    def choices(self, population, weights=None, *, cum_weights=None, k=1):
        n = len(population)
        if cum_weights is None:
            if weights is None:
                return [population[_floor(self.random() * n)] for _ in range(k)]
            cum_weights = list(_accumulate(weights))
        elif weights is not None:
            raise TypeError("supply weights or cumulative weights")
        if len(cum_weights) != n:
            raise ValueError("the weights and population sizes must match")
        total = cum_weights[-1] + 0.0
        if total <= 0 or not _isfinite(total):
            raise ValueError("total weight must be positive and finite")
        return [population[_bisect_right(cum_weights, self.random() * total, 0, n - 1)] for _ in range(k)]

    def uniform(self, a, b):
        return a + (b - a) * self.random()

    def triangular(self, low=0.0, high=1.0, mode=None):
        u = self.random()
        if high == low:
            return low
        c = 0.5 if mode is None else (mode - low) / (high - low)
        if u > c:
            u, c, low, high = 1 - u, 1 - c, high, low
        return low + (high - low) * _sqrt(u * c)

    def gauss(self, mu=0.0, sigma=1.0):
        z = self.gauss_next
        self.gauss_next = None
        if z is None:
            angle = self.random() * _tau
            magnitude = _sqrt(-2.0 * _log(1.0 - self.random()))
            z = _cos(angle) * magnitude
            self.gauss_next = _sin(angle) * magnitude
        return mu + z * sigma

    def expovariate(self, lambd=1.0):
        return -_log(1.0 - self.random()) / lambd


    def normalvariate(self, mu=0.0, sigma=1.0):
        random = self.random
        while True:
            u1 = random()
            u2 = 1.0 - random()
            z = NV_MAGICCONST * (u1 - 0.5) / u2
            zz = z * z / 4.0
            if zz <= -_log(u2):
                break
        return mu + z * sigma

    def lognormvariate(self, mu, sigma):
        return _exp(self.normalvariate(mu, sigma))

    def gammavariate(self, alpha, beta):
        if alpha <= 0.0 or beta <= 0.0:
            raise ValueError('gammavariate: alpha and beta must be > 0.0')
        random = self.random
        if alpha > 1.0:
            ainv = _sqrt(2.0 * alpha - 1.0)
            bbb = alpha - LOG4
            ccc = alpha + ainv
            while True:
                u1 = random()
                if not 1e-07 < u1 < 0.9999999:
                    continue
                u2 = 1.0 - random()
                v = _log(u1 / (1.0 - u1)) / ainv
                x = alpha * _exp(v)
                z = u1 * u1 * u2
                r = bbb + ccc * v - x
                if r + SG_MAGICCONST - 4.5 * z >= 0.0 or r >= _log(z):
                    return x * beta
        elif alpha == 1.0:
            return -_log(1.0 - random()) * beta
        else:
            while True:
                u = random()
                b = (_e + alpha) / _e
                p = b * u
                if p <= 1.0:
                    x = p ** (1.0 / alpha)
                else:
                    x = -_log((b - p) / alpha)
                u1 = random()
                if p > 1.0:
                    if u1 <= x ** (alpha - 1.0):
                        break
                elif u1 <= _exp(-x):
                    break
            return x * beta

    def betavariate(self, alpha, beta):
        y = self.gammavariate(alpha, 1.0)
        if y:
            return y / (y + self.gammavariate(beta, 1.0))
        return 0.0

    def paretovariate(self, alpha):
        u = 1.0 - self.random()
        return u ** (-1.0 / alpha)

    def weibullvariate(self, alpha, beta):
        u = 1.0 - self.random()
        return alpha * (-_log(u)) ** (1.0 / beta)

    def vonmisesvariate(self, mu, kappa):
        random = self.random
        if kappa <= 1e-06:
            return TWOPI * random()
        s = 0.5 / kappa
        r = s + _sqrt(1.0 + s * s)
        while True:
            u1 = random()
            z = _cos(_pi * u1)
            d = z / (r + z)
            u2 = random()
            if u2 < 1.0 - d * d or u2 <= (1.0 - d) * _exp(d):
                break
        q = 1.0 / r
        f = (q + z) / (1.0 + q * z)
        u3 = random()
        if u3 > 0.5:
            theta = (mu + _acos(f)) % TWOPI
        else:
            theta = (mu - _acos(f)) % TWOPI
        return theta

    def binomialvariate(self, n=1, p=0.5):
        if n < 0:
            raise ValueError('n must be non-negative')
        if p <= 0.0 or p >= 1.0:
            if p == 0.0:
                return 0
            if p == 1.0:
                return n
            raise ValueError('p must be in the range 0.0 <= p <= 1.0')
        random = self.random
        if n == 1:
            return _index(random() < p)
        if p > 0.5:
            return n - self.binomialvariate(n, 1.0 - p)
        if n * p < 10.0:
            x = y = 0
            c = _log2(1.0 - p)
            if not c:
                return x
            while True:
                y += _floor(_log2(random()) / c) + 1
                if y > n:
                    return x
                x += 1
        assert n * p >= 10.0 and p <= 0.5
        setup_complete = False
        spq = _sqrt(n * p * (1.0 - p))
        b = 1.15 + 2.53 * spq
        a = -0.0873 + 0.0248 * b + 0.01 * p
        c = n * p + 0.5
        vr = 0.92 - 4.2 / b
        while True:
            u = random()
            u -= 0.5
            us = 0.5 - _fabs(u)
            k = _floor((2.0 * a / us + b) * u + c)
            if k < 0 or k > n:
                continue
            v = random()
            if us >= 0.07 and v <= vr:
                return k
            if not setup_complete:
                alpha = (2.83 + 5.1 / b) * spq
                lpq = _log(p / (1.0 - p))
                m = _floor((n + 1) * p)
                h = _lgamma(m + 1) + _lgamma(n - m + 1)
                setup_complete = True
            v *= alpha / (a / (us * us) + b)
            if _log(v) <= h - _lgamma(k + 1) - _lgamma(n - k + 1) + (k - m) * lpq:
                return k


_inst = Random()
seed = _inst.seed
getstate = _inst.getstate
setstate = _inst.setstate
random = _inst.random
getrandbits = _inst.getrandbits
randbytes = _inst.randbytes
randrange = _inst.randrange
randint = _inst.randint
choice = _inst.choice
shuffle = _inst.shuffle
sample = _inst.sample
choices = _inst.choices
uniform = _inst.uniform
triangular = _inst.triangular
gauss = _inst.gauss
expovariate = _inst.expovariate

normalvariate = _inst.normalvariate
lognormvariate = _inst.lognormvariate
gammavariate = _inst.gammavariate
betavariate = _inst.betavariate
paretovariate = _inst.paretovariate
weibullvariate = _inst.weibullvariate
vonmisesvariate = _inst.vonmisesvariate
binomialvariate = _inst.binomialvariate
