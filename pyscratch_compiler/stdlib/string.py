ascii_lowercase = "abcdefghijklmnopqrstuvwxyz"
ascii_uppercase = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ascii_letters = ascii_lowercase + ascii_uppercase
digits = "0123456789"
hexdigits = digits + "abcdefABCDEF"
octdigits = "01234567"
punctuation = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~"
whitespace = " \t\n\r\v\f"
printable = digits + ascii_letters + punctuation + whitespace


Formatter = _StringFormatter


def capwords(s, sep=None):
    return (sep or " ").join(part.capitalize() for part in s.split(sep))


class Template:
    delimiter = "$"
    idpattern = r"(?a:[_a-z][_a-z0-9]*)"
    braceidpattern = None
    flags = 2

    def __init__(self, template):
        if not isinstance(template, str):
            raise TypeError("template must be a string")
        self.template = template

    def _valid_name(self, name, braced=False):
        pattern = self.braceidpattern if braced and self.braceidpattern is not None else self.idpattern
        if pattern == r"(?a:[_a-z][_a-z0-9]*)":
            first = "_abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
            return bool(name) and name[0] in first and all(char in first + "0123456789" for char in name)
        from re import fullmatch
        return fullmatch(pattern, name, self.flags) is not None

    def _tokens(self):
        text = self.template
        delimiter = self.delimiter
        index = 0
        while index < len(text):
            start = text.find(delimiter, index)
            if start < 0:
                yield text[index:], None, True
                return
            if start > index:
                yield text[index:start], None, True
            end = start + len(delimiter)
            if text.startswith(delimiter, end):
                yield delimiter, None, True
                index = end + len(delimiter)
                continue
            if end < len(text) and text[end] == "{":
                closing = text.find("}", end + 1)
                if closing >= 0:
                    name = text[end + 1:closing]
                    if self._valid_name(name, True):
                        yield text[start:closing + 1], name, True
                        index = closing + 1
                        continue
            else:
                finish = end
                while finish < len(text) and self._valid_name(text[end:finish + 1]):
                    finish += 1
                if finish > end:
                    yield text[start:finish], text[end:finish], True
                    index = finish
                    continue
            yield delimiter, None, False
            index = end

    def _substitute(self, mapping, keywords, safe):
        result = []
        for text, name, valid in self._tokens():
            if not valid and not safe:
                raise ValueError("invalid placeholder in string")
            if name is not None:
                try:
                    value = keywords[name] if name in keywords else mapping[name]
                    result.append(str(value))
                except KeyError:
                    if not safe:
                        raise
                    result.append(text)
            else:
                result.append(text)
        return "".join(result)

    def substitute(self, mapping=None, /, **kwargs):
        return self._substitute({} if mapping is None else mapping, kwargs, False)

    def safe_substitute(self, mapping=None, /, **kwargs):
        return self._substitute({} if mapping is None else mapping, kwargs, True)

    def is_valid(self):
        return all(valid for text, name, valid in self._tokens())

    def get_identifiers(self):
        result = []
        for text, name, valid in self._tokens():
            if name is not None and name not in result:
                result.append(name)
        return result
