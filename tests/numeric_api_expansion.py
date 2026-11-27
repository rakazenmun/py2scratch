import math
import cmath
import statistics as st
import random
from fractions import Fraction
from decimal import Decimal

def rounded(value):
    return round(value, 9)

for f, x in ((math.acosh, 2), (math.asinh, -3), (math.atanh, .25), (math.cbrt, -27),
             (math.cosh, 1.5), (math.sinh, -.5), (math.tanh, 2), (math.exp2, 2.5),
             (math.expm1, 1e-8), (math.log1p, 1e-8), (math.erf, 0.7), (math.erfc, 2.0),
             (math.gamma, -0.5), (math.lgamma, 4.5)):
    print(f.__name__, rounded(f(x)))
print(math.frexp(12.5), math.ldexp(.78125, 4))
print(math.fsum([1e16,1.0,-1e16]), math.sumprod([1,2,3],[4,5,6]))
print(math.pow(-2,3), math.remainder(7,2), math.remainder(5,2), math.remainder(-7,2))
x = math.nextafter(1.0, math.inf)
print(x > 1, (x - 1).as_integer_ratio(), math.ulp(1).as_integer_ratio())
print(math.nextafter(1.0, math.inf, steps=3) > x, math.nextafter(x, 1.0) == 1.0)
print(math.nextafter(3.0, 2.0, steps=0))
for function,arg in ((math.acosh, .5),(math.atanh,1),(math.gamma,-2)):
    try:
        function(arg)
    except ValueError:
        print("domain")
for f in (cmath.asin,cmath.acos,cmath.atan,cmath.asinh,cmath.acosh,cmath.atanh):
    result=f(0.5+0.75j)
    print(f.__name__, rounded(result.real), rounded(result.imag))
print(st.mean([1e16, 1, -1e16]), st.mean([Fraction(1,3), Fraction(2,3)]))
print(st.mean([Decimal("1.2"), Decimal("2.4")]))
print(st.fmean([1,2,3], weights=[1,1,2]), rounded(st.geometric_mean([1,4,16])), st.harmonic_mean([1,2,4]))
print(st.variance([1,2,3]), rounded(st.pvariance([1,2,3])), st.stdev([1,2,3]), rounded(st.pstdev([1,2,3])))
print(st.median_grouped([1,2,2,3]), st.quantiles([2,4,6,8]), st.quantiles([2,4,6,8],method="inclusive"))
print(rounded(st.covariance([1,2,3],[2,4,6])), rounded(st.correlation([1,2,3],[2,4,6])))
print(rounded(st.correlation([2,2,3,4],[3,1,2,4],method="ranked")))
print(st.linear_regression([1,2,3],[3,5,7]))
d=st.NormalDist(10,2)
print(d.mean,d.variance,rounded(d.pdf(10)),rounded(d.cdf(12)),rounded(d.inv_cdf(.95)),d.zscore(14))
print([rounded(x) for x in d.quantiles()],rounded(d.overlap(st.NormalDist(12,3))))
for name,args in (("normalvariate",(2,3)),("lognormvariate",(1,.5)),("gammavariate",(2,3)),("betavariate",(2,5)),
                  ("paretovariate",(2,)),("weibullvariate",(2,3)),("vonmisesvariate",(1,3)),("binomialvariate",(30,.4))):
    rng=random.Random(123)
    print(name, rounded(getattr(rng,name)(*args)))
print(random.Random(3.25).getrandbits(32))
rng=random.Random()
rng.seed("abc",version=1)
print(rng.getrandbits(32))
