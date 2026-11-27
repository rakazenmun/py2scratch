_WHITESPACE = "\t\n\v\f\r "


def dedent(text):
    lines = text.split("\n")
    margin = None
    for index, line in enumerate(lines):
        stripped = line.lstrip(" \t")
        if not stripped:
            lines[index] = ""
            continue
        candidate = line[:len(line) - len(stripped)]
        if margin is None:
            margin = candidate
        else:
            size = 0
            while size < min(len(margin), len(candidate)) and margin[size] == candidate[size]:
                size += 1
            margin = margin[:size]
        if margin == "":
            break
    if margin:
        lines = [line[len(margin):] if line.startswith(margin) else line for line in lines]
    return "\n".join(line if line.strip(" \t") else "" for line in lines)


def indent(text, prefix, predicate=None):
    if predicate is None:
        predicate = lambda line: bool(line.strip())
    return "".join(prefix + line if predicate(line) else line for line in text.splitlines(True))


class TextWrapper:
    def __init__(self, width=70, initial_indent="", subsequent_indent="", expand_tabs=True,
                 replace_whitespace=True, fix_sentence_endings=False, break_long_words=True,
                 drop_whitespace=True, break_on_hyphens=True, tabsize=8, *, max_lines=None,
                 placeholder=" [...]"):
        self.width = width
        self.initial_indent = initial_indent
        self.subsequent_indent = subsequent_indent
        self.expand_tabs = expand_tabs
        self.replace_whitespace = replace_whitespace
        self.fix_sentence_endings = fix_sentence_endings
        self.break_long_words = break_long_words
        self.drop_whitespace = drop_whitespace
        self.break_on_hyphens = break_on_hyphens
        self.tabsize = tabsize
        self.max_lines = max_lines
        self.placeholder = placeholder

    def _chunks(self, text):
        if self.expand_tabs:
            text = text.expandtabs(self.tabsize)
        if self.replace_whitespace:
            text = "".join(" " if char in _WHITESPACE else char for char in text)
        result = []
        index = 0
        while index < len(text):
            start = index
            spaces = text[index] in _WHITESPACE
            index += 1
            while index < len(text) and (text[index] in _WHITESPACE) == spaces:
                if not spaces and self.break_on_hyphens and text[index - 1] == "-" and index >= start + 2:
                    if text[index - 2].isalnum() and text[index].isalnum():
                        break
                index += 1
            result.append(text[start:index])
        if self.fix_sentence_endings:
            for index in range(len(result) - 1):
                word = result[index]
                if word.endswith(("'", '"')):
                    word = word[:-1]
                if len(word) >= 2 and word[-1] in ".!?" and "a" <= word[-2] <= "z" and result[index + 1] == " ":
                    result[index + 1] = "  "
        return result

    def wrap(self, text):
        if self.width <= 0:
            raise ValueError("invalid width")
        if self.max_lines is not None:
            last_prefix = self.initial_indent if self.max_lines <= 1 else self.subsequent_indent
            if len(last_prefix) + len(self.placeholder.lstrip()) > self.width:
                raise ValueError("placeholder too large for max width")
        chunks = self._chunks(text)
        lines = []
        index = 0
        while index < len(chunks):
            prefix = self.subsequent_indent if lines else self.initial_indent
            width = self.width - len(prefix)
            current = []
            size = 0
            if self.drop_whitespace and lines and not chunks[index].strip():
                index += 1
            while index < len(chunks) and size + len(chunks[index]) <= width:
                item = chunks[index]
                current.append(item)
                size += len(item)
                index += 1
            if index < len(chunks) and len(chunks[index]) > width:
                if self.break_long_words:
                    available = max(1, width - size)
                    word = chunks[index]
                    if self.break_on_hyphens and len(word) > available:
                        hyphen = word.rfind("-", 0, available)
                        if hyphen > 0 and word[:hyphen].strip("-"):
                            available = hyphen + 1
                    current.append(word[:available])
                    if available >= len(word):
                        index += 1
                    else:
                        chunks[index] = word[available:]
                elif not current:
                    current.append(chunks[index])
                    index += 1
            if self.drop_whitespace and current and not current[-1].strip():
                current.pop()
            if current:
                more = any(chunk.strip() for chunk in chunks[index:]) if self.drop_whitespace else index < len(chunks)
                if self.max_lines is not None and len(lines) + 1 >= self.max_lines and more:
                    while current:
                        if current[-1].strip() and len("".join(current)) + len(self.placeholder) <= width:
                            lines.append(prefix + "".join(current) + self.placeholder)
                            return lines
                        current.pop()
                    if lines and len(lines[-1].rstrip()) + len(self.placeholder) <= self.width:
                        lines[-1] = lines[-1].rstrip() + self.placeholder
                    else:
                        lines.append(prefix + self.placeholder.lstrip())
                    return lines
                lines.append(prefix + "".join(current))
        return lines

    def fill(self, text):
        return "\n".join(self.wrap(text))


def wrap(text, width=70, **kwargs):
    return TextWrapper(width, **kwargs).wrap(text)


def fill(text, width=70, **kwargs):
    return TextWrapper(width, **kwargs).fill(text)


def shorten(text, width, **kwargs):
    if "max_lines" in kwargs:
        raise TypeError("shorten sets max_lines")
    return TextWrapper(width=width, max_lines=1, **kwargs).fill(" ".join(text.split()))
