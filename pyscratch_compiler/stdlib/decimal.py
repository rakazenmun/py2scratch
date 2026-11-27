import math as _math

ROUND_CEILING = "ROUND_CEILING"
ROUND_DOWN = "ROUND_DOWN"
ROUND_FLOOR = "ROUND_FLOOR"
ROUND_HALF_DOWN = "ROUND_HALF_DOWN"
ROUND_HALF_EVEN = "ROUND_HALF_EVEN"
ROUND_HALF_UP = "ROUND_HALF_UP"
ROUND_UP = "ROUND_UP"
ROUND_05UP = "ROUND_05UP"

_ROUNDINGS = (ROUND_CEILING, ROUND_DOWN, ROUND_FLOOR, ROUND_HALF_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_UP, ROUND_05UP)


class DecimalException(ArithmeticError):
    pass


class InvalidOperation(DecimalException):
    pass


class ConversionSyntax(InvalidOperation):
    pass


class DivisionImpossible(InvalidOperation):
    pass


class DivisionUndefined(InvalidOperation, ZeroDivisionError):
    pass


class InvalidContext(InvalidOperation):
    pass


class Clamped(DecimalException):
    pass


class Subnormal(DecimalException):
    pass


MAX_PREC = MAX_EMAX = 999999999999999999
MIN_EMIN = -999999999999999999
MIN_ETINY = MIN_EMIN - MAX_PREC + 1
HAVE_THREADS = HAVE_CONTEXTVAR = False


class DivisionByZero(DecimalException, ZeroDivisionError):
    pass


class Inexact(DecimalException):
    pass


class Rounded(DecimalException):
    pass


class Overflow(Inexact, Rounded):
    pass


class Underflow(Inexact, Rounded, Subnormal):
    pass


class FloatOperation(DecimalException, TypeError):
    pass


class _DecimalTuple:
    def __init__(self, sign, digits, exponent):
        self.sign, self.digits, self.exponent = sign, digits, exponent

    def __iter__(self):
        return iter((self.sign, self.digits, self.exponent))

    def __len__(self):
        return 3

    def __getitem__(self, index):
        return (self.sign, self.digits, self.exponent)[index]

    def __eq__(self, other):
        return tuple(self) == (tuple(other) if isinstance(other, _DecimalTuple) else other)

    def count(self, value):
        return tuple(self).count(value)

    def index(self, value, *args):
        return tuple(self).index(value, *args)

    def __hash__(self):
        return hash(tuple(self))

    def __repr__(self):
        return "DecimalTuple(sign=" + str(self.sign) + ", digits=" + repr(self.digits) + ", exponent=" + str(self.exponent) + ")"


DecimalTuple = _DecimalTuple


class Context:
    def __init__(self, prec=28, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999, capitals=1, clamp=0,
                 flags=None, traps=None):
        if not isinstance(prec, int) or prec < 1:
            raise ValueError("precision must be positive")
        if rounding not in _ROUNDINGS:
            raise TypeError("invalid rounding mode")
        self.prec, self.rounding, self.Emin, self.Emax = prec, rounding, Emin, Emax
        self.capitals, self.clamp = capitals, clamp
        signals = (InvalidOperation, DivisionByZero, Inexact, Rounded, Overflow, Underflow, FloatOperation, Clamped, Subnormal)
        self.flags = {signal: flags is not None and (flags.get(signal, False) if isinstance(flags, dict) else signal in flags) for signal in signals}
        if traps is None:
            traps = (InvalidOperation, DivisionByZero, Overflow)
        self.traps = {signal: traps.get(signal, False) if isinstance(traps, dict) else signal in traps for signal in signals}

    def copy(self):
        return Context(self.prec, self.rounding, self.Emin, self.Emax, self.capitals, self.clamp,
                       self.flags, self.traps)

    def clear_flags(self):
        for signal in self.flags:
            self.flags[signal] = False

    def clear_traps(self):
        for signal in self.traps:
            self.traps[signal] = False

    def create_decimal(self, value="0", /):
        decimal = Decimal(value)
        return _apply(decimal, self)

    def add(self, a, b, /):
        return _with_context(self, a, b, "+")

    def subtract(self, a, b, /):
        return _with_context(self, a, b, "-")

    def multiply(self, a, b, /):
        return _with_context(self, a, b, "*")

    def divide(self, a, b, /):
        return _with_context(self, a, b, "/")

    def quantize(self, a, b, /):
        return Decimal(a).quantize(Decimal(b), context=self)


    def canonical(self, a, /):
        return _coerce(a).canonical()

    def copy_abs(self, a, /):
        return _coerce(a).copy_abs()

    def copy_negate(self, a, /):
        return _coerce(a).copy_negate()

    def is_canonical(self, a, /):
        return _coerce(a).is_canonical()

    def is_finite(self, a, /):
        return _coerce(a).is_finite()

    def is_infinite(self, a, /):
        return _coerce(a).is_infinite()

    def is_nan(self, a, /):
        return _coerce(a).is_nan()

    def is_qnan(self, a, /):
        return _coerce(a).is_qnan()

    def is_snan(self, a, /):
        return _coerce(a).is_snan()

    def is_signed(self, a, /):
        return _coerce(a).is_signed()

    def is_zero(self, a, /):
        return _coerce(a).is_zero()

    def radix(self):
        return Decimal(10)

    def is_normal(self, a, /):
        return _coerce(a).is_normal(context=self)

    def is_subnormal(self, a, /):
        return _coerce(a).is_subnormal(context=self)

    def number_class(self, a, /):
        return _coerce(a).number_class(context=self)

    def normalize(self, a, /):
        return _coerce(a).normalize(context=self)

    def sqrt(self, a, /):
        return _coerce(a).sqrt(context=self)

    def logb(self, a, /):
        return _coerce(a).logb(context=self)

    def logical_invert(self, a, /):
        return _coerce(a).logical_invert(context=self)

    def to_eng_string(self, a, /):
        return _coerce(a).to_eng_string(context=self)

    def to_integral(self, a, /):
        return _coerce(a).to_integral(context=self)

    def to_integral_exact(self, a, /):
        return _coerce(a).to_integral_exact(context=self)

    def to_integral_value(self, a, /):
        return _coerce(a).to_integral_value(context=self)

    def compare(self, a, b, /):
        return _coerce(a).compare(b, context=self)

    def compare_signal(self, a, b, /):
        return _coerce(a).compare_signal(b, context=self)

    def compare_total(self, a, b, /):
        return _coerce(a).compare_total(b, context=self)

    def compare_total_mag(self, a, b, /):
        return _coerce(a).compare_total_mag(b, context=self)

    def copy_sign(self, a, b, /):
        return _coerce(a).copy_sign(b, context=self)

    def same_quantum(self, a, b, /):
        return _coerce(a).same_quantum(b, context=self)

    def max(self, a, b, /):
        return _coerce(a).max(b, context=self)

    def min(self, a, b, /):
        return _coerce(a).min(b, context=self)

    def max_mag(self, a, b, /):
        return _coerce(a).max_mag(b, context=self)

    def min_mag(self, a, b, /):
        return _coerce(a).min_mag(b, context=self)

    def remainder_near(self, a, b, /):
        return _coerce(a).remainder_near(b, context=self)

    def scaleb(self, a, b, /):
        return _coerce(a).scaleb(b, context=self)

    def shift(self, a, b, /):
        return _coerce(a).shift(b, context=self)

    def rotate(self, a, b, /):
        return _coerce(a).rotate(b, context=self)

    def logical_and(self, a, b, /):
        return _coerce(a).logical_and(b, context=self)

    def logical_or(self, a, b, /):
        return _coerce(a).logical_or(b, context=self)

    def logical_xor(self, a, b, /):
        return _coerce(a).logical_xor(b, context=self)

    def abs(self, a, /):
        return _apply(_coerce(a).copy_abs(), self)

    def plus(self, a, /):
        return _apply(_coerce(a), self)

    def minus(self, a, /):
        return _apply(_coerce(a).copy_negate(), self)

    def divide_int(self, a, b, /):
        return _decimal_divmod(_coerce(a), b, self)[0]

    def divmod(self, a, b, /):
        return _decimal_divmod(_coerce(a), b, self)

    def remainder(self, a, b, /):
        return _decimal_divmod(_coerce(a), b, self)[1]

    def fma(self, a, b, c, /):
        return _coerce(a).fma(b, c, context=self)

    def power(self, a, b, modulo=None, /):
        return _decimal_power(_coerce(a), b, modulo, self)

    def create_decimal_from_float(self, f, /):
        return _apply(Decimal.from_float(f), self)

    def to_sci_string(self, a, /):
        return str(_coerce(a))

    def copy_decimal(self, a, /):
        return Decimal(_coerce(a))

    def exp(self, a, /):
        return _coerce(a).exp(context=self)

    def ln(self, a, /):
        return _coerce(a).ln(context=self)

    def log10(self, a, /):
        return _coerce(a).log10(context=self)

    def next_plus(self, a, /):
        return _coerce(a).next_plus(context=self)

    def next_minus(self, a, /):
        return _coerce(a).next_minus(context=self)

    def next_toward(self, a, b, /):
        return _coerce(a).next_toward(b, context=self)

    def Etiny(self):
        return self.Emin - self.prec + 1

    def Etop(self):
        return self.Emax - self.prec + 1


DefaultContext = Context()
BasicContext = Context(9, ROUND_HALF_UP)
ExtendedContext = Context(9, ROUND_HALF_EVEN, traps=[])
_context = DefaultContext.copy()


def getcontext():
    return _context


def setcontext(context):
    global _context
    if not isinstance(context, Context):
        raise TypeError("context must be a Context")
    _context = context


class _LocalContext:
    def __init__(self, context, options):
        self.context = context.copy()
        allowed = ("prec", "rounding", "Emin", "Emax", "capitals", "clamp")
        for key, value in options.items():
            if key not in allowed:
                raise TypeError("unknown decimal context setting")
            setattr(self.context, key, value)
        if not isinstance(self.context.prec, int) or self.context.prec < 1:
            raise ValueError("precision must be positive")
        if self.context.rounding not in _ROUNDINGS:
            raise TypeError("invalid rounding mode")

    def __enter__(self):
        self.previous = getcontext()
        setcontext(self.context)
        return self.context

    def __exit__(self, exc_type, exc, traceback):
        setcontext(self.previous)


def localcontext(ctx=None, **kwargs):
    return _LocalContext(getcontext() if ctx is None else ctx, kwargs)


def _signal(context, name, message):
    context.flags[name] = True
    if name is Overflow:
        context.flags[Inexact] = context.flags[Rounded] = True
    if context.traps.get(name, False):
        raise name(message)


def _digits(text):
    output = []
    for character in text:
        if character == "_":
            continue
        if character not in "0123456789":
            raise InvalidOperation("invalid decimal digit")
        output.append(character)
    return "".join(output)


def _parse(text):
    text = text.strip()
    sign = 0
    if text and text[0] in "+-":
        sign = int(text[0] == "-")
        text = text[1:]
    lower = text.lower()
    if lower in ("inf", "infinity"):
        return sign, 0, "F"
    if lower.startswith(("nan", "snan")):
        kind = "N" if lower.startswith("snan") else "n"
        digits = _digits(text[4:] if kind == "N" else text[3:])
        return sign, int(digits) if digits else 0, kind
    mantissa, marker, exponent = lower.partition("e")
    power = 0
    if marker:
        exp_sign = 1
        if exponent and exponent[0] in "+-":
            exp_sign = -1 if exponent[0] == "-" else 1
            exponent = exponent[1:]
        digits = _digits(exponent)
        if not digits:
            raise InvalidOperation("invalid decimal exponent")
        power = exp_sign * int(digits)
    integral, _, decimal = mantissa.partition(".")
    integral, decimal = _digits(integral), _digits(decimal)
    if not integral and not decimal:
        raise InvalidOperation("invalid decimal literal")
    return sign, int(integral + decimal), power - len(decimal)


def _parts(value):
    if isinstance(value, Decimal):
        return value._sign, value._coefficient, value._exponent
    if isinstance(value, int):
        return int(value < 0), abs(int(value)), 0
    if isinstance(value, str):
        return _parse(value)
    if isinstance(value, (list, tuple, _DecimalTuple)):
        sign, digits, exponent = tuple(value)
        if not isinstance(sign, int) or sign not in (0, 1):
            raise ValueError("invalid sign")
        if not all(isinstance(digit, int) and 0 <= digit <= 9 for digit in digits):
            raise ValueError("invalid digit tuple")
        if not isinstance(exponent, int) and exponent not in ("F", "n", "N"):
            raise ValueError("invalid exponent")
        return sign, int("".join(str(digit) for digit in digits) or "0"), exponent
    if isinstance(value, float):
        sign = int(_math.copysign(1.0, value) < 0)
        if _math.isnan(value):
            return sign, 0, "n"
        if _math.isinf(value):
            return sign, 0, "F"
        numerator, denominator = abs(value).as_integer_ratio()
        exponent = denominator.bit_length() - 1
        return sign, numerator * 5 ** exponent, -exponent
    raise TypeError("conversion to Decimal is unsupported for this type")


def _make(sign, coefficient, exponent):
    return Decimal((sign, tuple(int(digit) for digit in str(coefficient)), exponent))


def _rounding_add(value, remainder, unit, sign, mode):
    if not remainder:
        return 0
    if mode == ROUND_UP:
        return 1
    if mode == ROUND_DOWN:
        return 0
    if mode == ROUND_CEILING:
        return int(not sign)
    if mode == ROUND_FLOOR:
        return sign
    if mode == ROUND_05UP:
        return int(value % 10 in (0, 5))
    return int(remainder * 2 > unit or remainder * 2 == unit and
               (mode == ROUND_HALF_UP or mode == ROUND_HALF_EVEN and value % 2))


def _rescale(value, exponent, rounding, context):
    difference = exponent - value._exponent
    if difference <= 0:
        return _make(value._sign, value._coefficient * 10 ** (-difference), exponent)
    coefficient = value._coefficient
    if difference > len(str(coefficient)):
        leading, remainder, unit = 0, coefficient, 10 * max(coefficient, 1)
    else:
        unit = 10 ** difference
        leading, remainder = divmod(coefficient, unit)
    _signal(context, Rounded, "decimal rounded")
    if remainder:
        _signal(context, Inexact, "inexact decimal")
    leading += _rounding_add(leading, remainder, unit, value._sign, rounding)
    return _make(value._sign, leading, exponent)


def _indicate(context, signals):
    for signal in signals:
        context.flags[signal] = True
    for signal in signals:
        if context.traps.get(signal, False):
            raise signal(signal.__name__)


def _overflow(value, context):
    mode = context.rounding
    finite = mode in (ROUND_DOWN, ROUND_05UP) or mode == ROUND_CEILING and value._sign or mode == ROUND_FLOOR and not value._sign
    _indicate(context, (Overflow, Inexact, Rounded))
    return _make(value._sign, 10 ** context.prec - 1, context.Etop()) if finite else _make(value._sign, 0, "F")


def _apply(value, context):
    if not value.is_finite():
        if value.is_snan():
            _signal(context, InvalidOperation, "signaling NaN")
            return _make(value._sign, value._coefficient, "n")
        return value
    low = context.Etiny()
    high = context.Etop() if context.clamp else context.Emax
    if value.is_zero():
        exponent = min(max(value._exponent, low), high)
        if exponent != value._exponent:
            _signal(context, Clamped, "zero exponent clamped")
            return _make(value._sign, 0, exponent)
        return value
    adjusted = value.adjusted()
    if adjusted > context.Emax:
        return _overflow(value, context)
    digits = len(str(value._coefficient))
    exponent = max(low, value._exponent + digits - context.prec)
    subnormal = adjusted < context.Emin
    if value._exponent < exponent:
        difference = exponent - value._exponent
        if difference > digits:
            leading, remainder, unit = 0, value._coefficient, value._coefficient * 10
        else:
            unit = 10 ** difference
            leading, remainder = divmod(value._coefficient, unit)
        leading += _rounding_add(leading, remainder, unit, value._sign, context.rounding)
        if len(str(leading)) > context.prec:
            leading //= 10
            exponent += 1
        if exponent > context.Etop():
            return _overflow(value, context)
        signals = []
        if subnormal:
            if remainder:
                signals.append(Underflow)
            signals.append(Subnormal)
        if remainder:
            signals.append(Inexact)
        signals.append(Rounded)
        if not leading:
            signals.append(Clamped)
        _indicate(context, signals)
        value = _make(value._sign, leading, exponent)
    elif subnormal:
        _signal(context, Subnormal, "subnormal decimal")
    if context.clamp and value._exponent > high:
        _signal(context, Clamped, "exponent clamped")
        value = _make(value._sign, value._coefficient * 10 ** (value._exponent - high), high)
    return value


def _coerce(value):
    return value if isinstance(value, Decimal) else Decimal(value) if isinstance(value, int) else NotImplemented


def _with_context(context, a, b, operation):
    with localcontext(context) as current:
        left, right = _coerce(a), _coerce(b)
        if left is NotImplemented or right is NotImplemented:
            raise TypeError("expected Decimal or int")
        result = left._calculate(right, operation, current)
        for signal in current.flags:
            context.flags[signal] = current.flags[signal]
        return result


def _signed(value):
    return -value._coefficient if value._sign else value._coefficient


class Decimal:
    def __init__(self, value="0", context=None):
        try:
            self._sign, self._coefficient, self._exponent = _parts(value)
        except InvalidOperation:
            _signal(getcontext() if context is None else context, InvalidOperation, "invalid decimal literal")
            self._sign, self._coefficient, self._exponent = 0, 0, "n"

    @classmethod
    def from_float(cls, value):
        if not isinstance(value, (int, float)):
            raise TypeError("argument must be int or float")
        return cls(value)

    def as_tuple(self):
        digits = tuple(int(digit) for digit in str(self._coefficient))
        if self.is_nan() and not self._coefficient:
            digits = ()
        return DecimalTuple(self._sign, digits, self._exponent)

    def is_finite(self):
        return isinstance(self._exponent, int)

    def is_infinite(self):
        return self._exponent == "F"

    def is_nan(self):
        return self._exponent in ("n", "N")

    def is_qnan(self):
        return self._exponent == "n"

    def is_snan(self):
        return self._exponent == "N"

    def is_signed(self):
        return bool(self._sign)

    def is_zero(self):
        return self.is_finite() and self._coefficient == 0

    def __bool__(self):
        return not self.is_zero()

    def adjusted(self):
        return self._exponent + len(str(self._coefficient)) - 1 if self.is_finite() else 0

    def __str__(self):
        sign = "-" if self._sign else ""
        digits = str(self._coefficient)
        exp = self._exponent
        if exp == "F":
            return sign + "Infinity"
        if self.is_nan():
            return sign + ("sNaN" if exp == "N" else "NaN") + (digits if self._coefficient else "")
        adjusted = self.adjusted()
        if exp <= 0 and adjusted >= -6:
            position = len(digits) + exp
            if position == len(digits):
                return sign + digits
            if position > 0:
                return sign + digits[:position] + "." + digits[position:]
            return sign + "0." + "0" * (-position) + digits
        mantissa = digits[0] + ("." + digits[1:] if len(digits) > 1 else "")
        return sign + mantissa + ("E" if getcontext().capitals else "e") + ("+" if adjusted >= 0 else "") + str(adjusted)

    def __repr__(self):
        return "Decimal(" + repr(str(self)) + ")"

    def __float__(self):
        return float(str(self))

    def as_integer_ratio(self):
        if self.is_infinite():
            raise OverflowError("cannot convert Infinity to ratio")
        if self.is_nan():
            raise ValueError("cannot convert NaN to ratio")
        numerator = _signed(self)
        if self._exponent >= 0:
            return numerator * 10 ** self._exponent, 1
        denominator = 10 ** (-self._exponent)
        divisor = _math.gcd(numerator, denominator)
        return numerator // divisor, denominator // divisor

    def __int__(self):
        numerator, denominator = self.as_integer_ratio()
        return numerator // denominator if numerator >= 0 else -((-numerator) // denominator)

    __trunc__ = __int__

    def __floor__(self):
        numerator, denominator = self.as_integer_ratio()
        return numerator // denominator

    def __ceil__(self):
        numerator, denominator = self.as_integer_ratio()
        return -((-numerator) // denominator)

    def copy_abs(self):
        return _make(0, self._coefficient, self._exponent)

    def copy_negate(self):
        return _make(1 - self._sign, self._coefficient, self._exponent)

    def __abs__(self):
        return _apply(self.copy_abs(), getcontext())

    def __neg__(self):
        return _apply(self.copy_negate() if not self.is_zero() else self.copy_abs(), getcontext())

    def __pos__(self):
        return _apply(self.copy_abs() if self.is_zero() else self, getcontext())

    def _special(self, other, operation, context):
        if self.is_nan() or other.is_nan():
            selected = self if self.is_nan() else other
            if selected.is_snan():
                _signal(context, InvalidOperation, "signaling NaN")
            return _make(selected._sign, selected._coefficient, "n")
        if operation == "+":
            if self.is_infinite() and other.is_infinite() and self._sign != other._sign:
                _signal(context, InvalidOperation, "opposite infinities")
                return Decimal("NaN")
            return self if self.is_infinite() else other
        sign = (self._sign + other._sign) % 2
        if operation == "*":
            if self.is_zero() or other.is_zero():
                _signal(context, InvalidOperation, "zero times infinity")
                return Decimal("NaN")
            return _make(sign, 0, "F")
        if self.is_infinite() and other.is_infinite():
            _signal(context, InvalidOperation, "infinity divided by infinity")
            return Decimal("NaN")
        if self.is_infinite():
            return _make(sign, 0, "F")
        return _make(sign, 0, context.Emin - context.prec + 1)

    def _calculate(self, other, operation, context):
        if operation == "-":
            return self._calculate(other.copy_negate(), "+", context)
        if not self.is_finite() or not other.is_finite():
            return self._special(other, operation, context)
        if operation == "+":
            exp = min(self._exponent, other._exponent)
            amount = _signed(self) * 10 ** (self._exponent - exp) + _signed(other) * 10 ** (other._exponent - exp)
            sign = int(amount < 0 or (not amount and (self._sign == other._sign == 1 or self._sign != other._sign and context.rounding == ROUND_FLOOR)))
            return _apply(_make(sign, abs(amount), exp), context)
        sign = (self._sign + other._sign) % 2
        if operation == "*":
            return _apply(_make(sign, self._coefficient * other._coefficient, self._exponent + other._exponent), context)
        if other.is_zero():
            if self.is_zero():
                _signal(context, InvalidOperation, "zero divided by zero")
                return Decimal("NaN")
            _signal(context, DivisionByZero, "division by zero")
            return _make(sign, 0, "F")
        top, bottom = self._coefficient, other._coefficient
        ideal = self._exponent - other._exponent
        if not top:
            return _make(sign, 0, ideal)
        adjust = len(str(top)) - len(str(bottom))
        if adjust >= 0 and top < bottom * 10 ** adjust or adjust < 0 and top * 10 ** (-adjust) < bottom:
            adjust -= 1
        scale = context.prec - 1 - adjust
        if scale >= 0:
            top *= 10 ** scale
        else:
            bottom *= 10 ** (-scale)
        coefficient, remainder = divmod(top, bottom)
        exponent = ideal - scale
        if remainder:
            _signal(context, Rounded, "decimal division rounded")
            _signal(context, Inexact, "inexact division")
            coefficient += _rounding_add(coefficient, remainder, bottom, sign, context.rounding)
        else:
            while coefficient and coefficient % 10 == 0 and exponent < ideal:
                coefficient //= 10
                exponent += 1
        return _apply(_make(sign, coefficient, exponent), context)

    def __add__(self, other):
        other = _coerce(other)
        return NotImplemented if other is NotImplemented else self._calculate(other, "+", getcontext())

    __radd__ = __add__

    def __sub__(self, other):
        other = _coerce(other)
        return NotImplemented if other is NotImplemented else self._calculate(other, "-", getcontext())

    def __rsub__(self, other):
        other = _coerce(other)
        return NotImplemented if other is NotImplemented else other - self

    def __mul__(self, other):
        other = _coerce(other)
        return NotImplemented if other is NotImplemented else self._calculate(other, "*", getcontext())

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = _coerce(other)
        return NotImplemented if other is NotImplemented else self._calculate(other, "/", getcontext())

    def __rtruediv__(self, other):
        other = _coerce(other)
        return NotImplemented if other is NotImplemented else other / self

    def _order(self, other, ordered):
        other = Decimal(other) if isinstance(other, float) else _coerce(other)
        if other is NotImplemented:
            return NotImplemented
        if self.is_nan() or other.is_nan():
            if ordered or self.is_snan() or other.is_snan():
                _signal(getcontext(), InvalidOperation, "comparison with NaN")
            return 2
        if self.is_infinite():
            if other.is_infinite():
                return other._sign - self._sign
            return -1 if self._sign else 1
        if other.is_infinite():
            return 1 if other._sign else -1
        if self.is_zero():
            return 0 if other.is_zero() else 1 if other._sign else -1
        if other.is_zero():
            return -1 if self._sign else 1
        if self._sign != other._sign:
            return -1 if self._sign else 1
        left, right = self.adjusted(), other.adjusted()
        if left == right:
            a, b = str(self._coefficient), str(other._coefficient)
            width = max(len(a), len(b))
            left, right = a.ljust(width, "0"), b.ljust(width, "0")
        order = (left > right) - (left < right)
        return -order if self._sign else order

    def _compare(self, other, operation):
        result = self._order(other, operation != "==")
        if result is NotImplemented:
            return result
        if operation == "==":
            return result == 0
        if operation == "<":
            return result == -1
        if operation == "<=":
            return result in (-1, 0)
        if operation == ">":
            return result == 1
        return result in (0, 1)

    def __eq__(self, other):
        return self._compare(other, "==")

    def __lt__(self, other):
        return self._compare(other, "<")

    def __le__(self, other):
        return self._compare(other, "<=")

    def __gt__(self, other):
        return self._compare(other, ">")

    def __ge__(self, other):
        return self._compare(other, ">=")

    def quantize(self, exp, rounding=None, context=None):
        ctx = getcontext() if context is None else context
        target = _coerce(exp)
        if target is NotImplemented:
            raise TypeError("quantize requires a Decimal or int")
        if self.is_nan() or target.is_nan():
            return self._special(target, "+", ctx)
        if self.is_infinite() and target.is_infinite():
            return self
        if self.is_infinite() or target.is_infinite():
            _signal(ctx, InvalidOperation, "cannot quantize infinity")
            return Decimal("NaN")
        if target._exponent < ctx.Emin - ctx.prec + 1 or target._exponent > ctx.Emax:
            _signal(ctx, InvalidOperation, "quantize exponent out of range")
            return Decimal("NaN")
        if self._coefficient and self.adjusted() - target._exponent + 1 > ctx.prec:
            _signal(ctx, InvalidOperation, "quantize exceeds context precision")
            return Decimal("NaN")
        mode = ctx.rounding if rounding is None else rounding
        if mode not in _ROUNDINGS:
            raise TypeError("invalid rounding mode")
        result = _rescale(self, target._exponent, mode, ctx)
        if len(str(result._coefficient)) > ctx.prec:
            _signal(ctx, InvalidOperation, "quantize exceeds context precision")
            return Decimal("NaN")
        return result

    def to_integral_value(self, rounding=None, context=None):
        if not self.is_finite():
            return self
        ctx = (getcontext() if context is None else context).copy()
        ctx.traps[Rounded] = ctx.traps[Inexact] = False
        return _rescale(self, 0, ctx.rounding if rounding is None else rounding, ctx)

    to_integral = to_integral_value

    def normalize(self, context=None):
        ctx = getcontext() if context is None else context
        value = _apply(self, ctx)
        if not value.is_finite():
            return value
        coefficient, exponent = value._coefficient, value._exponent
        if not coefficient:
            return _make(value._sign, 0, 0)
        while not coefficient % 10:
            coefficient //= 10
            exponent += 1
        return _make(value._sign, coefficient, exponent)

    def __round__(self, ndigits=None):
        if ndigits is None:
            return int(self.to_integral_value(ROUND_HALF_EVEN))
        return self.quantize(_make(0, 1, -ndigits))

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self


    def canonical(self):
        return self

    def is_canonical(self):
        return True

    def is_normal(self, context=None):
        ctx = getcontext() if context is None else context
        return self.is_finite() and not self.is_zero() and self.adjusted() >= ctx.Emin

    def is_subnormal(self, context=None):
        ctx = getcontext() if context is None else context
        return self.is_finite() and not self.is_zero() and self.adjusted() < ctx.Emin

    def number_class(self, context=None):
        if self.is_snan():
            return "sNaN"
        if self.is_nan():
            return "NaN"
        sign = "-" if self._sign else "+"
        if self.is_infinite():
            return sign + "Infinity"
        if self.is_zero():
            return sign + "Zero"
        return sign + ("Subnormal" if self.is_subnormal(context) else "Normal")

    def radix(self):
        return Decimal(10)

    def copy_sign(self, other, context=None):
        other = _coerce(other)
        if other is NotImplemented:
            raise TypeError("expected Decimal or int")
        return _make(other._sign, self._coefficient, self._exponent)

    def same_quantum(self, other, context=None):
        other = _coerce(other)
        if other is NotImplemented:
            raise TypeError("expected Decimal or int")
        return (self.is_nan() and other.is_nan() or self.is_infinite() and other.is_infinite() or
                self.is_finite() and other.is_finite() and self._exponent == other._exponent)

    def compare(self, other, context=None):
        ctx = getcontext() if context is None else context
        other = _coerce(other)
        if other is NotImplemented:
            raise TypeError("expected Decimal or int")
        if self.is_nan() or other.is_nan():
            return self._special(other, "+", ctx)
        return Decimal(self._order(other, False))

    def compare_signal(self, other, context=None):
        ctx = getcontext() if context is None else context
        other = _coerce(other)
        if self.is_nan() or other.is_nan():
            _signal(ctx, InvalidOperation, "comparison with NaN")
            return Decimal("NaN")
        return self.compare(other, ctx)

    def compare_total(self, other, context=None):
        other = _coerce(other)
        if other is NotImplemented:
            raise TypeError("expected Decimal or int")
        if self._sign != other._sign:
            return Decimal(other._sign - self._sign)
        direction = -1 if self._sign else 1
        if self.is_nan() or other.is_nan():
            if self.is_nan() != other.is_nan():
                return Decimal(direction if self.is_nan() else -direction)
            if self.is_snan() != other.is_snan():
                return Decimal(-direction if self.is_snan() else direction)
            return Decimal(direction * ((self._coefficient > other._coefficient) - (self._coefficient < other._coefficient)))
        ordered = self._order(other, False)
        if ordered:
            return Decimal(ordered)
        if self.is_infinite():
            return Decimal(0)
        return Decimal(direction * ((self._exponent > other._exponent) - (self._exponent < other._exponent)))

    def compare_total_mag(self, other, context=None):
        return self.copy_abs().compare_total(_coerce(other).copy_abs(), context)

    def max(self, other, context=None):
        return _select_decimal(self, other, context, False, False)

    def min(self, other, context=None):
        return _select_decimal(self, other, context, True, False)

    def max_mag(self, other, context=None):
        return _select_decimal(self, other, context, False, True)

    def min_mag(self, other, context=None):
        return _select_decimal(self, other, context, True, True)

    def to_integral_exact(self, rounding=None, context=None):
        ctx = getcontext() if context is None else context
        if not self.is_finite():
            return self
        if self._exponent >= 0:
            return self
        return _rescale(self, 0, ctx.rounding if rounding is None else rounding, ctx)

    def to_eng_string(self, context=None):
        ctx = getcontext() if context is None else context
        if not self.is_finite() or self._exponent <= 0 and self.adjusted() >= -6:
            return str(self)
        if self.is_zero():
            exponent = 3 * ((self._exponent + 2) // 3)
            digits = "0" + ("." + "0" * (exponent - self._exponent) if exponent != self._exponent else "")
        else:
            exponent = self.adjusted() // 3 * 3
            width = self.adjusted() - exponent + 1
            raw = str(self._coefficient)
            digits = raw[:width].ljust(width,"0") + ("." + raw[width:] if len(raw) > width else "")
        marker = "E" if ctx.capitals else "e"
        return ("-" if self._sign else "") + digits + (marker + ("+" if exponent >= 0 else "") + str(exponent) if exponent else "")

    def __floordiv__(self, other):
        return _decimal_divmod(self, other, getcontext())[0]

    def __rfloordiv__(self, other):
        return _coerce(other) // self

    def __mod__(self, other):
        return _decimal_divmod(self, other, getcontext())[1]

    def __rmod__(self, other):
        return _coerce(other) % self

    def __divmod__(self, other):
        return _decimal_divmod(self, other, getcontext())

    def __rdivmod__(self, other):
        return divmod(_coerce(other), self)

    def remainder_near(self, other, context=None):
        ctx = getcontext() if context is None else context
        quotient, remainder = _decimal_divmod(self, other, ctx, nearest=True)
        return remainder

    def fma(self, other, third, context=None):
        ctx = getcontext() if context is None else context
        other, third = _coerce(other), _coerce(third)
        if other is NotImplemented or third is NotImplemented:
            raise TypeError("fma requires decimal operands")
        if self.is_finite() and other.is_finite():
            product = _make(self._sign ^ other._sign, self._coefficient * other._coefficient, self._exponent + other._exponent)
        else:
            product = self._calculate(other, "*", ctx)
        return product._calculate(third, "+", ctx)

    def __pow__(self, other, modulo=None):
        return _decimal_power(self, other, modulo, getcontext())

    def __rpow__(self, other):
        return _decimal_power(_coerce(other), self, None, getcontext())

    @property
    def real(self):
        return self

    @property
    def imag(self):
        return Decimal(0)

    def conjugate(self):
        return self

    def exp(self, context=None):
        ctx = getcontext() if context is None else context
        if self.is_nan():
            return self._special(self, "+", ctx)
        if self.is_infinite():
            return Decimal(0) if self._sign else self
        if self.is_zero():
            return Decimal(1)
        p = ctx.prec
        adj = self.adjusted()
        if not self._sign and adj > len(str((ctx.Emax + 1) * 3)):
            ans = _make(0, 1, ctx.Emax + 1)
        elif self._sign and adj > len(str((-ctx.Etiny() + 1) * 3)):
            ans = _make(0, 1, ctx.Etiny() - 1)
        elif not self._sign and adj < -p:
            ans = _make(0, 10 ** p + 1, -p)
        elif self._sign and adj < -p - 1:
            ans = _make(0, 10 ** (p + 1) - 1, -p - 1)
        else:
            extra = 3
            while True:
                coeff, exponent = _dexp(_signed(self), self._exponent, p + extra)
                if len(str(coeff)) > p and coeff % (5 * 10 ** (len(str(coeff)) - p - 1)):
                    break
                extra += 3
            ans = _make(0, coeff, exponent)
        return _round_half_even(ans, ctx)

    def _log(self, base10, context):
        ctx = getcontext() if context is None else context
        if self.is_nan():
            return self._special(self, "+", ctx)
        if self.is_zero():
            return Decimal("-Infinity")
        if self._sign:
            _signal(ctx, InvalidOperation, "logarithm of negative decimal")
            return Decimal("NaN")
        if self.is_infinite():
            return self
        digits = str(self._coefficient)
        if digits == "1" + "0" * (len(digits) - 1):
            if base10:
                return _round_half_even(Decimal(self.adjusted()), ctx)
            if self.adjusted() == 0:
                return Decimal(0)
        p = ctx.prec
        adj = self.adjusted()
        # near one requires more absolute fractional places to retain p significant digits
        places = p + 4
        if adj in (-1, 0):
            delta = abs(self._coefficient - 10 ** (-self._exponent))
            places += max(0, -self._exponent - len(str(delta)) + 1)
        elif abs(adj) > 10:
            places -= len(str(abs(adj))) - 1
        while True:
            coeff = _dlog10(self._coefficient, self._exponent, places) if base10 else _dlog(self._coefficient, self._exponent, places)
            count = len(str(abs(coeff)))
            if count > p and coeff and coeff % (5 * 10 ** (count - p - 1)):
                break
            places += 3
        return _round_half_even(_make(int(coeff < 0), abs(coeff), -places), ctx)

    def ln(self, context=None):
        return self._log(False, context)

    def log10(self, context=None):
        return self._log(True, context)

    def _next(self, direction, context):
        ctx = getcontext() if context is None else context
        if self.is_nan():
            return self._special(self, "+", ctx)
        if self.is_infinite():
            if bool(self._sign) == (direction < 0):
                return self
            return _make(self._sign, 10 ** ctx.prec - 1, ctx.Etop())
        if self.is_zero():
            return _make(int(direction < 0), 1, ctx.Etiny())
        work = ctx.copy()
        work.clear_traps()
        work.rounding = ROUND_CEILING if direction > 0 else ROUND_FLOOR
        rounded = _apply(self, work)
        if rounded != self:
            return rounded
        # the last point in the preceding decade has a smaller spacing
        exponent = max(ctx.Etiny(), rounded.adjusted() - ctx.prec + 1)
        shift = rounded._exponent - exponent
        coefficient = rounded._coefficient * 10 ** shift if shift >= 0 else rounded._coefficient // 10 ** (-shift)
        if coefficient == 10 ** (ctx.prec - 1) and bool(rounded._sign) == (direction > 0) and exponent > ctx.Etiny():
            coefficient *= 10
            exponent -= 1
        number = -coefficient if rounded._sign else coefficient
        number += direction
        sign = int(number < 0 or number == 0 and rounded._sign)
        return _apply(_make(sign, abs(number), exponent), work)

    def next_plus(self, context=None):
        return self._next(1, context)

    def next_minus(self, context=None):
        return self._next(-1, context)

    def next_toward(self, other, context=None):
        ctx = getcontext() if context is None else context
        other = _coerce(other)
        if other is NotImplemented:
            raise TypeError("expected Decimal or int")
        if self.is_nan() or other.is_nan():
            return self._special(other, "+", ctx)
        if self == other:
            return self.copy_sign(other)
        answer = self._next(1 if self < other else -1, ctx)
        if answer.is_infinite():
            _indicate(ctx, (Overflow, Inexact, Rounded))
        elif answer.adjusted() < ctx.Emin:
            signals = [Underflow, Subnormal, Inexact, Rounded]
            if answer.is_zero():
                signals.append(Clamped)
            _indicate(ctx, signals)
        return answer

    def sqrt(self, context=None):
        ctx = getcontext() if context is None else context
        if self.is_nan():
            return self._special(self, "+", ctx)
        if self.is_zero():
            return _make(self._sign, 0, self._exponent // 2)
        if self._sign:
            _signal(ctx, InvalidOperation, "square root of negative value")
            return Decimal("NaN")
        if self.is_infinite():
            return self
        scale = self._exponent // 2
        coefficient = self._coefficient * (10 if self._exponent % 2 else 1)
        exact = _math.isqrt(coefficient)
        if exact * exact == coefficient:
            return _apply(_make(0, exact, scale), ctx)
        target = self.adjusted() // 2 - ctx.prec - 2
        shift = self._exponent - 2 * target
        if shift < 0:
            scaled = coefficient * 10 ** max(0, 2 * (scale - target))
        else:
            scaled = self._coefficient * 10 ** shift
        root = _math.isqrt(scaled)
        approximation = _make(0, root * 10 + int(root * root != scaled), target - 1)
        return _round_half_even(approximation, ctx)

    def logb(self, context=None):
        ctx = getcontext() if context is None else context
        if self.is_nan():
            return self._special(self, "+", ctx)
        if self.is_infinite():
            return Decimal("Infinity")
        if self.is_zero():
            _signal(ctx, DivisionByZero, "logb of zero")
            return Decimal("-Infinity")
        return _apply(Decimal(self.adjusted()), ctx)

    def scaleb(self, other, context=None):
        ctx = getcontext() if context is None else context
        scale = _coerce(other)
        if scale is NotImplemented or not scale.is_finite() or scale._exponent != 0:
            _signal(ctx, InvalidOperation, "invalid scale")
            return Decimal("NaN")
        if not self.is_finite():
            return self
        return _apply(_make(self._sign, self._coefficient, self._exponent + int(scale)), ctx)

    def shift(self, other, context=None):
        return _decimal_shift(self, other, context, False)

    def rotate(self, other, context=None):
        return _decimal_shift(self, other, context, True)

    def logical_and(self, other, context=None):
        return _logical(self, other, context, "&")

    def logical_or(self, other, context=None):
        return _logical(self, other, context, "|")

    def logical_xor(self, other, context=None):
        return _logical(self, other, context, "^")

    def logical_invert(self, context=None):
        return _logical(self, None, context, "~")



def _round_half_even(value, context):
    old = context.rounding
    context.rounding = ROUND_HALF_EVEN
    try:
        return _apply(value, context)
    finally:
        context.rounding = old


def _select_decimal(left, right, context, smaller, magnitude):
    ctx = getcontext() if context is None else context
    right = _coerce(right)
    if right is NotImplemented:
        raise TypeError("expected Decimal or int")
    if left.is_snan() or right.is_snan() or left.is_nan() and right.is_nan():
        return left._special(right, "+", ctx)
    if left.is_nan():
        return _apply(right, ctx)
    if right.is_nan():
        return _apply(left, ctx)
    a, b = (left.copy_abs(), right.copy_abs()) if magnitude else (left, right)
    order = a._order(b, False)
    if not order:
        order = int(left.compare_total(right))
    return _apply(left if (order <= 0 if smaller else order >= 0) else right, ctx)


def _decimal_divmod(left, right, context, nearest=False):
    right = _coerce(right)
    if right is NotImplemented:
        return NotImplemented, NotImplemented
    if not left.is_finite() or not right.is_finite() or right.is_zero():
        if left.is_finite() and right.is_infinite():
            return Decimal(0), left
        _signal(context, InvalidOperation if right.is_zero() and left.is_zero() else DivisionByZero if right.is_zero() else InvalidOperation, "invalid decimal division")
        return Decimal("NaN"), Decimal("NaN")
    exponent = min(left._exponent, right._exponent)
    a = _signed(left) * 10 ** (left._exponent - exponent)
    b = _signed(right) * 10 ** (right._exponent - exponent)
    sign = int((a < 0) != (b < 0))
    quotient, rem = divmod(abs(a), abs(b))
    if nearest and (rem * 2 > abs(b) or rem * 2 == abs(b) and quotient % 2):
        quotient += 1
    if len(str(quotient)) > context.prec:
        _signal(context, InvalidOperation, "division impossible")
        return Decimal("NaN"), Decimal("NaN")
    q = -quotient if sign else quotient
    remainder = a - q*b
    return _make(sign, quotient, 0), _apply(_make(int(remainder < 0 or remainder == 0 and left._sign), abs(remainder), exponent), context)


def _decimal_power(left, right, modulo, context):
    right = _coerce(right)
    if right is NotImplemented:
        return NotImplemented
    if modulo is not None:
        modulo = _coerce(modulo)
        if not left.is_finite() or not right.is_finite() or not modulo.is_finite() or left != int(left) or right != int(right) or modulo != int(modulo) or int(right) < 0 or not modulo or len(str(abs(int(modulo)))) > context.prec:
            _signal(context, InvalidOperation, "invalid modular power")
            return Decimal("NaN")
        return Decimal(pow(int(left), int(right), int(modulo)))
    if left.is_nan() or right.is_nan():
        return left._special(right, "+", context)
    if not right.is_finite() or right != int(right):
        return _decimal_real_power(left, right, context)
    exponent = int(right)
    if exponent == 0:
        if left.is_zero():
            _signal(context, InvalidOperation, "zero to zero")
            return Decimal("NaN")
        return Decimal(1)
    if left.is_infinite():
        return _make(left._sign if exponent % 2 else 0, 0, "F" if exponent > 0 else 0)
    power = _make(left._sign if exponent % 2 else 0, left._coefficient ** abs(exponent), left._exponent * abs(exponent))
    return _apply(power, context) if exponent > 0 else Decimal(1)._calculate(power, "/", context)


def _decimal_shift(left, right, context, rotate):
    ctx = getcontext() if context is None else context
    right = _coerce(right)
    if right is NotImplemented or not right.is_finite() or right._exponent != 0 or abs(int(right)) > ctx.prec:
        _signal(ctx, InvalidOperation, "invalid shift")
        return Decimal("NaN")
    if not left.is_finite():
        return left
    shift = int(right)
    digits = str(left._coefficient).zfill(ctx.prec)[-ctx.prec:]
    if rotate:
        shift %= ctx.prec
        digits = digits[shift:] + digits[:shift]
    elif shift > 0:
        digits = digits[shift:] + "0"*shift
    elif shift < 0:
        digits = "0"*(-shift) + digits[:shift]
    return _make(left._sign, int(digits or "0"), left._exponent)


def _logical(left, right, context, operation):
    ctx = getcontext() if context is None else context
    values = [left] if right is None else [left, _coerce(right)]
    digits = []
    for value in values:
        if value is NotImplemented or not value.is_finite() or value._sign or value._exponent != 0 or any(char not in "01" for char in str(value._coefficient)):
            _signal(ctx, InvalidOperation, "invalid logical operand")
            return Decimal("NaN")
        digits.append(str(value._coefficient).zfill(ctx.prec)[-ctx.prec:])
    if operation == "~":
        result = "".join("0" if char == "1" else "1" for char in digits[0])
    else:
        output = []
        for a, b in zip(digits[0],digits[1]):
            x,y=int(a),int(b)
            output.append(str(x & y if operation == "&" else x | y if operation == "|" else x ^ y))
        result = "".join(output)
    return Decimal(result)



def _decimal_real_power(left, right, context):
    if left < 0:
        _signal(context, InvalidOperation, "negative base to nonintegral power")
        return Decimal("NaN")
    if left.is_zero():
        return Decimal("Infinity") if right._sign else Decimal(0)
    if right.is_infinite():
        if left == 1:
            _indicate(context, (Inexact, Rounded))
            return _make(0, 10 ** (context.prec - 1), 1 - context.prec)
        return Decimal("Infinity") if (left > 1) != bool(right._sign) else Decimal(0)
    if left.is_infinite():
        return Decimal(0) if right._sign else Decimal("Infinity")
    # evaluate with guard digits and make sure the rounded values stabilize
    previous = None
    extra = 6
    while True:
        if left == 1:
            value = _make(0, 10 ** (context.prec + extra - 1), 1 - context.prec - extra)
        else:
            coeff, exp = _dpower(left._coefficient, left._exponent, _signed(right), right._exponent, context.prec + extra)
            value = _make(0, coeff, exp)
        work = context.copy()
        work.clear_traps()
        answer = _apply(value, work)
        if answer.as_tuple() == previous:
            _indicate(context, (Inexact, Rounded))
            return _apply(value, context)
        previous = answer.as_tuple()
        extra += 6


def _sqrt_nearest(n, a):
    if n <= 0 or a <= 0:
        raise ValueError('Both arguments to _sqrt_nearest should be positive.')
    b = 0
    while a != b:
        b, a = (a, a - -n // a >> 1)
    return a


def _rshift_nearest(x, shift):
    b, q = (1 << shift, x >> shift)
    return q + (2 * (x & b - 1) + (q & 1) > b)


def _div_nearest(a, b):
    q, r = divmod(a, b)
    return q + (2 * r + (q & 1) > b)


def _ilog(x, M, L=8):
    y = x - M
    R = 0
    while R <= L and abs(y) << L - R >= M or (R > L and abs(y) >> R - L >= M):
        y = _div_nearest(M * y << 1, M + _sqrt_nearest(M * (M + _rshift_nearest(y, R)), M))
        R += 1
    T = -int(-10 * len(str(M)) // (3 * L))
    yshift = _rshift_nearest(y, R)
    w = _div_nearest(M, T)
    for k in range(T - 1, 0, -1):
        w = _div_nearest(M, k) - _div_nearest(yshift * w, M)
    return _div_nearest(w * y, M)


def _dlog10(c, e, p):
    p += 2
    l = len(str(c))
    f = e + l - (e + l >= 1)
    if p > 0:
        M = 10 ** p
        k = e + p - f
        if k >= 0:
            c *= 10 ** k
        else:
            c = _div_nearest(c, 10 ** (-k))
        log_d = _ilog(c, M)
        log_10 = _log10_digits(p)
        log_d = _div_nearest(log_d * M, log_10)
        log_tenpower = f * M
    else:
        log_d = 0
        log_tenpower = _div_nearest(f, 10 ** (-p))
    return _div_nearest(log_tenpower + log_d, 100)


def _dlog(c, e, p):
    p += 2
    l = len(str(c))
    f = e + l - (e + l >= 1)
    if p > 0:
        k = e + p - f
        if k >= 0:
            c *= 10 ** k
        else:
            c = _div_nearest(c, 10 ** (-k))
        log_d = _ilog(c, 10 ** p)
    else:
        log_d = 0
    if f:
        extra = len(str(abs(f))) - 1
        if p + extra >= 0:
            f_log_ten = _div_nearest(f * _log10_digits(p + extra), 10 ** extra)
        else:
            f_log_ten = 0
    else:
        f_log_ten = 0
    return _div_nearest(f_log_ten + log_d, 100)


class _Log10Memoize(object):

    def __init__(self):
        self.digits = '23025850929940456840179914546843642076011014886'

    def getdigits(self, p):
        if p < 0:
            raise ValueError('p should be nonnegative')
        if p >= len(self.digits):
            extra = 3
            while True:
                M = 10 ** (p + extra + 2)
                digits = str(_div_nearest(_ilog(10 * M, M), 100))
                if digits[-extra:] != '0' * extra:
                    break
                extra += 3
            self.digits = digits.rstrip('0')[:-1]
        return int(self.digits[:p + 1])


def _iexp(x, M, L=8):
    R = ((x << L) // M).bit_length()
    T = -int(-10 * len(str(M)) // (3 * L))
    y = _div_nearest(x, T)
    Mshift = M << R
    for i in range(T - 1, 0, -1):
        y = _div_nearest(x * (Mshift + y), Mshift * i)
    for k in range(R - 1, -1, -1):
        Mshift = M << k + 2
        y = _div_nearest(y * (y + Mshift), Mshift)
    return M + y


def _dexp(c, e, p):
    p += 2
    extra = max(0, e + len(str(c)) - 1)
    q = p + extra
    shift = e + q
    if shift >= 0:
        cshift = c * 10 ** shift
    else:
        cshift = c // 10 ** (-shift)
    quot, rem = divmod(cshift, _log10_digits(q))
    rem = _div_nearest(rem, 10 ** extra)
    return (_div_nearest(_iexp(rem, 10 ** p), 1000), quot - p + 3)


def _dpower(xc, xe, yc, ye, p):
    b = len(str(abs(yc))) + ye
    lxc = _dlog(xc, xe, p + b + 1)
    shift = ye - b
    if shift >= 0:
        pc = lxc * yc * 10 ** shift
    else:
        pc = _div_nearest(lxc * yc, 10 ** (-shift))
    if pc == 0:
        if (len(str(xc)) + xe >= 1) == (yc > 0):
            coeff, exp = (10 ** (p - 1) + 1, 1 - p)
        else:
            coeff, exp = (10 ** p - 1, -p)
    else:
        coeff, exp = _dexp(pc, -(p + 1), p + 1)
        coeff = _div_nearest(coeff, 10)
        exp += 1
    return (coeff, exp)

_log10_digits = _Log10Memoize().getdigits
