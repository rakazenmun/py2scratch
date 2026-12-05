"""Build compact, versioned Unicode tables from the compiler's Python runtime."""

from functools import lru_cache

from .python_bytecode import string_encoding

TEXT_MASKS = {
    "isalnum": 1, "isalpha": 2, "isdecimal": 4, "isdigit": 8,
    "isspace": 16, "isascii": 32, "isnumeric": 64, "isprintable": 128,
}
CASE_METHODS = ("lower", "upper", "casefold", "capitalize", "title", "swapcase")
CASED_PREDICATES = ("islower", "isupper", "istitle")


@lru_cache(maxsize=1)
def character_ranges():
    starts, masks = [], []
    previous = -1
    for point in range(0x110000):
        char = chr(point)
        mask = (
            char.isalnum() | char.isalpha() << 1 | char.isdecimal() << 2
            | char.isdigit() << 3 | char.isspace() << 4 | (point < 128) << 5
            | char.isnumeric() << 6 | char.isprintable() << 7
            | char.isidentifier() << 8 | ("A" + char).isidentifier() << 9
        )
        cased = char.islower() or char.isupper() or char.istitle()
        ignorable = (
            ("AΣ" + char).lower()[1] == "ς" if cased
            else ("A" + char + "Σ").lower().endswith("ς")
        )
        mask |= cased << 10 | ignorable << 11 | char.islower() << 12 | char.isupper() << 13 | char.istitle() << 14
        if mask != previous:
            starts.append(point)
            masks.append(mask)
            previous = mask
    return starts, masks


@lru_cache(maxsize=1)
def unicode_case_data():
    keys, text, codes = [], [], []
    operations = ("lower", "upper", "casefold", "title")
    for index, operation in enumerate(operations, 1):
        transform = getattr(str, operation)
        for point in range(0x110000):
            original = chr(point)
            result = transform(original)
            if (result != original if operation != "title" else result != original.upper()):
                keys.append(point * len(operations) + index)
                text.append(result)
                codes.append(string_encoding(result))
    return {"unicode_case_operations": list(operations), "unicode_case_keys": keys,
            "unicode_case_text": text, "unicode_case_codes": codes}


@lru_cache(maxsize=1)
def unicode_property_data():
    import unicodedata as ud

    starts, row_ids, records = [], [], []
    known_rows, text_ids = {}, {}
    compose_keys, compose_values = [], []
    previous = None
    text_fields = {0, 3, 4, 8}
    for point in range(0x110000):
        char = chr(point)
        decomposition = ud.decomposition(char)
        record = (ud.category(char), ud.combining(char), ud.mirrored(char), ud.bidirectional(char),
                  ud.east_asian_width(char), ud.decimal(char, "?"), ud.digit(char, "?"),
                  ud.numeric(char, "?"), decomposition)
        if record != previous:
            row = known_rows.get(record)
            if row is None:
                row = len(known_rows) + 1
                known_rows[record] = row
                records.extend(text_ids.setdefault(value, len(text_ids) + 1) if index in text_fields
                               else value for index, value in enumerate(record))
            starts.append(point)
            row_ids.append(row)
            previous = record
        if decomposition and not decomposition.startswith("<"):
            parts = [int(code, 16) for code in decomposition.split()]
            if len(parts) == 2 and ud.normalize("NFC", "".join(map(chr, parts))) == char:
                compose_keys.append(parts[0] * 0x110000 + parts[1])
                compose_values.append(point)
    return {
        "unicode_property_starts": starts,
        "unicode_property_rows": row_ids,
        "unicode_property_values": records,
        # Unicode property strings consist of printable ASCII, including decomposition hex digits.
        "unicode_property_ascii": ["".join(map(chr, range(32, 127)))],
        "unicode_property_codes": ["".join(f"{ord(char) - 32:02d}" for char in value) for value in text_ids],
        "unicode_compose_keys": compose_keys,
        "unicode_compose_values": compose_values,
        "unicode_version": [ud.unidata_version],
    }


@lru_cache(maxsize=1)
def stringprep_data():
    import stringprep

    names = ("a1", "b1", "c11", "c12", "c21", "c22", "c3", "c4", "c5", "c6", "c7", "c8", "c9", "d1", "d2")
    predicates = tuple(getattr(stringprep, "in_table_" + name) for name in names)
    starts, masks, keys, texts, codes = [], [], [], [], []
    previous = -1
    for point in range(0x110000):
        char = chr(point)
        mask = sum(1 << index for index, predicate in enumerate(predicates) if predicate(char))
        if mask != previous:
            starts.append(point)
            masks.append(mask)
            previous = mask
        for index, transform in enumerate((stringprep.map_table_b2, stringprep.map_table_b3), 2):
            result = transform(char)
            if result != char:
                keys.append(str(index) + string_encoding(char))
                texts.append(result)
                codes.append(string_encoding(result))
    return {"stringprep_starts": starts, "stringprep_masks": masks, "stringprep_case_keys": keys,
            "stringprep_case_text": texts, "stringprep_case_codes": codes}
