from decimal import *
with localcontext() as c:
    c.prec = 7
    for value in ("0","1","-1","0.125","10"):
        print(value, c.exp(Decimal(value)))
    for value in ("1","2","0.5","100","1.00001","0.9999"):
        d = Decimal(value)
        print(value, d.ln(), c.log10(d))
    print(c.exp(Decimal("-Infinity")), c.exp(Decimal("Infinity")))
    print(Decimal("0").ln(), Decimal("NaN").log10())
    print(Decimal("4") ** Decimal("0.5"))
    print(Decimal("2") ** Decimal("0.5"))
    print(Decimal("2") ** Decimal("-1.5"))
    print(Decimal(1).real, Decimal(1).imag, Decimal(1).conjugate())
    print(Decimal("12.30").as_tuple().count(0), Decimal("12.30").as_tuple().index(-2))
    print(c.copy_decimal(Decimal("12.3000")))
with localcontext() as c:
    c.prec = 3
    c.Emin = -2
    c.Emax = 2
    c.clear_traps()
    for value in ("0","-0","1","-1","9.99","-9.99","-0.0001","999","Infinity","-Infinity","1.0001"):
        d=Decimal(value)
        print(value, d.next_plus(), d.next_minus())
    for value in ("1E+9","1.234E-9","1.234E-4","0E-9","9.999E+2","2.000E-4"):
        c.clear_flags()
        print(value,c.create_decimal(value),sorted(s.__name__ for s in c.flags if c.flags[s]))
    c.clear_flags()
    print(c.next_toward(Decimal("0.0001"),Decimal("0")),sorted(s.__name__ for s in c.flags if c.flags[s]))
    c.clamp=1
    c.clear_flags()
    print(c.create_decimal("1E+2"),sorted(s.__name__ for s in c.flags if c.flags[s]))
