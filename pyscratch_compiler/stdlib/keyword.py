kwlist = [
    "False", "None", "True", "and", "as", "assert", "async", "await", "break", "class",
    "continue", "def", "del", "elif", "else", "except", "finally", "for", "from", "global",
    "if", "import", "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise",
    "return", "try", "while", "with", "yield",
]
softkwlist = ["_", "case", "match", "type"]
_keywords = set(kwlist)
_soft_keywords = set(softkwlist)


def iskeyword(value, /):
    return value in _keywords


def issoftkeyword(value, /):
    return value in _soft_keywords
