from string import ascii_letters as _letters, digits as _digits


def quote(s):
    if not s:
        return "''"
    safe = _letters + _digits + "_@%+=:,./-"
    if all(char in safe for char in s):
        return s
    return "'" + s.replace("'", "'\"'\"'") + "'"


def join(split_command):
    return " ".join(quote(arg) for arg in split_command)


class shlex:
    def __init__(self, instream=None, infile=None, posix=False, punctuation_chars=False):
        self.infile = infile
        self.posix = posix
        self.eof = None if posix else ""
        self.commenters = "#"
        self.wordchars = _letters + _digits + "_"
        if posix:
            self.wordchars += "ßàáâãäåæçèéêëìíîïðñòóôõöøùúûüýþÿÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖØÙÚÛÜÝÞ"
        self.whitespace = " \t\r\n"
        self.whitespace_split = False
        self.quotes = "'\""
        self.escape = "\\"
        self.escapedquotes = '"'
        self.lineno = 1
        self._punctuation = "();<>|&" if punctuation_chars is True else (punctuation_chars or "")
        self.punctuation_chars = self._punctuation
        if self._punctuation:
            self.wordchars += "~-./*?="
            self.wordchars = "".join(c for c in self.wordchars if c not in self._punctuation)
        self._text = "" if instream is None else (instream if isinstance(instream, str) else instream.read())
        self._index = 0
        self._pushed = []

    def push_token(self, token):
        self._pushed.append(token)

    def get_token(self):
        if self._pushed:
            return self._pushed.pop()
        return self.read_token()

    def read_token(self):
        text = self._text
        size = len(text)
        active = False
        quote_char = ""
        token = ""
        while self._index < size:
            char = text[self._index]
            self._index += 1
            if char == "\n":
                self.lineno += 1
            if quote_char:
                if char == quote_char:
                    quote_char = ""
                    if not self.posix:
                        return token + char
                elif self.posix and char in self.escape and quote_char in self.escapedquotes:
                    if self._index >= size:
                        raise ValueError("No escaped character")
                    follow = text[self._index]
                    self._index += 1
                    if follow not in (char, quote_char):
                        token += char
                    token += follow
                    if follow == "\n":
                        self.lineno += 1
                else:
                    token += char
                continue
            if char in self.whitespace:
                if active:
                    return token
                continue
            if char in self.commenters:
                while self._index < size and text[self._index] != "\n":
                    self._index += 1
                if self._index < size:
                    self._index += 1
                    self.lineno += 1
                if active:
                    return token
                continue
            if char in self._punctuation:
                if active:
                    self._index -= 1
                    return token
                token = char
                while self._index < size and text[self._index] in self._punctuation:
                    token += text[self._index]
                    self._index += 1
                return token
            if char in self.quotes and (self.posix or not active):
                quote_char = char
                active = True
                if not self.posix:
                    token += char
                continue
            if char in self.escape and self.posix:
                if self._index >= size:
                    raise ValueError("No escaped character")
                follow = text[self._index]
                self._index += 1
                token += follow
                if follow == "\n":
                    self.lineno += 1
                active = True
                continue
            if self.whitespace_split or char in self.wordchars or char in self.quotes and not self.posix:
                token += char
                active = True
            elif active:
                self._index -= 1
                return token
            else:
                return char
        if quote_char:
            raise ValueError("No closing quotation")
        return token if active else self.eof

    def __iter__(self):
        while True:
            token = self.get_token()
            if token == self.eof:
                return
            yield token


def split(s, comments=False, posix=True):
    if not isinstance(s, str):
        raise ValueError("s argument must be a string")
    lexer = shlex(s, posix=posix)
    lexer.whitespace_split = True
    if not comments:
        lexer.commenters = ""
    return list(lexer)
