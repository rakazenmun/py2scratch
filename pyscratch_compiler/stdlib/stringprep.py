def in_table_a1(code):
    return bool(_mask(code) & 1)


def in_table_b1(code):
    return bool(_mask(code) & 2)


def in_table_c11(code):
    return bool(_mask(code) & 4)


def in_table_c12(code):
    return bool(_mask(code) & 8)


def in_table_c21(code):
    return bool(_mask(code) & 16)


def in_table_c22(code):
    return bool(_mask(code) & 32)


def in_table_c3(code):
    return bool(_mask(code) & 64)


def in_table_c4(code):
    return bool(_mask(code) & 128)


def in_table_c5(code):
    return bool(_mask(code) & 256)


def in_table_c6(code):
    return bool(_mask(code) & 512)


def in_table_c7(code):
    return bool(_mask(code) & 1024)


def in_table_c8(code):
    return bool(_mask(code) & 2048)


def in_table_c9(code):
    return bool(_mask(code) & 4096)


def in_table_d1(code):
    return bool(_mask(code) & 8192)


def in_table_d2(code):
    return bool(_mask(code) & 16384)


def in_table_c11_c12(code):
    return bool(_mask(code) & 12)


def in_table_c21_c22(code):
    return bool(_mask(code) & 48)


def map_table_b2(code):
    return _case_map(2, code)


def map_table_b3(code):
    return _case_map(3, code)
