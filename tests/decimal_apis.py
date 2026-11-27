from decimal import *
with localcontext() as ctx:
    ctx.prec=10
    print(Decimal("2").sqrt(), Decimal("4.00").sqrt())
    print(Decimal("-10.5") // 3, Decimal("-10.5") % 3, Decimal("10.5").remainder_near(4))
    print(Decimal("3.5") ** 3, Decimal("2") ** -3, pow(Decimal(2),Decimal(10),Decimal(7)))
    print(Decimal("2.1").fma(Decimal("3"),Decimal("0.2")))
    print(Decimal("1.0").compare_total(Decimal("1.00")),Decimal("-1.0").compare_total(Decimal("-1.00")))
    print(Decimal("NaN").number_class(),Decimal("-0").number_class(),Decimal("1").number_class())
    print(Decimal("1.23e10").to_eng_string(),Decimal("2.34").scaleb(4))
    print(Decimal("10101").logical_and(Decimal("11011")),Decimal("10101").logical_xor(Decimal("11011")))
    print(Decimal("12345").rotate(3),Decimal("12345").shift(-2))
    print(ctx.sqrt(Decimal("9")),ctx.remainder(7,3),ctx.Etiny(),ctx.Etop())
    print(Decimal("1.0").same_quantum(Decimal("2.0")), Decimal("1.00").same_quantum(Decimal("1.0")))
