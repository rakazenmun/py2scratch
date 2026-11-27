QUOTE_MINIMAL = 0
QUOTE_ALL = 1
QUOTE_NONNUMERIC = 2
QUOTE_NONE = 3
QUOTE_STRINGS = 4
QUOTE_NOTNULL = 5


class Error(Exception):
    pass


class Dialect:
    delimiter = ","
    quotechar = '"'
    escapechar = None
    doublequote = True
    skipinitialspace = False
    lineterminator = "\r\n"
    quoting = QUOTE_MINIMAL
    strict = False


class excel(Dialect):
    pass


class excel_tab(excel):
    delimiter = "\t"


class unix_dialect(Dialect):
    lineterminator = "\n"
    quoting = QUOTE_ALL


_attributes = ("delimiter", "quotechar", "escapechar", "doublequote", "skipinitialspace", "lineterminator", "quoting", "strict")
_dialects = {"excel": excel(), "excel-tab": excel_tab(), "unix": unix_dialect()}
_limit = 131072


def field_size_limit(new_limit=None):
    global _limit
    previous = _limit
    if new_limit is not None:
        if not isinstance(new_limit, int):
            raise TypeError("limit must be an integer")
        _limit = new_limit
    return previous


def get_dialect(name, /):
    if name not in _dialects:
        raise Error("unknown dialect")
    return _dialects[name]


def list_dialects():
    return list(_dialects)


def unregister_dialect(name, /):
    if name not in _dialects:
        raise Error("unknown dialect")
    del _dialects[name]


def _settings(dialect, options):
    if isinstance(dialect, str):
        dialect = get_dialect(dialect)
    if dialect is None:
        dialect = excel()
    result = Dialect()
    for name in _attributes:
        setattr(result, name, getattr(dialect, name, getattr(result, name)))
    for name, value in options.items():
        if name not in _attributes:
            raise TypeError("invalid CSV format parameter: " + name)
        setattr(result, name, value)
    for name in ("delimiter", "quotechar", "escapechar"):
        value = getattr(result, name)
        if value is None and name != "delimiter":
            continue
        if not isinstance(value, str) or len(value) != 1:
            raise TypeError(name + " must be one character")
    if result.quoting not in (0, 1, 2, 3, 4, 5):
        raise TypeError("bad quoting value")
    if result.quotechar is None and result.quoting != QUOTE_NONE:
        raise TypeError("quotechar must be set if quoting is enabled")
    if not isinstance(result.lineterminator, str):
        raise TypeError("lineterminator must be a string")
    return result


def register_dialect(name, dialect=excel, **fmtparams):
    if not isinstance(name, str):
        raise TypeError("dialect name must be a string")
    _dialects[name] = _settings(dialect, fmtparams)


class _Reader:
    def __init__(self, lines, dialect):
        self._source = iter(lines)
        self.dialect = dialect
        self.line_num = 0

    def __iter__(self):
        return self

    def __next__(self):
        d = self.dialect
        row, field = [], []
        quoted = False
        in_quote = False
        after_quote = False
        escaped = False
        began = False
        marker = object()
        while True:
            line = next(self._source, marker)
            if line is marker:
                if self.line_num == 0 or not began:
                    raise StopIteration
                if d.strict and (in_quote or escaped):
                    raise Error("unexpected end of data")
                row.append(self._field(field, quoted))
                return row
            if not isinstance(line, str):
                raise Error("iterator should return strings")
            self.line_num += 1
            if not line.rstrip("\r\n") and not began:
                return []
            began = True
            index = 0
            while index < len(line):
                char = line[index]
                index += 1
                if escaped:
                    field.append(char)
                    escaped = False
                elif in_quote:
                    if d.escapechar is not None and char == d.escapechar:
                        escaped = True
                    elif char == d.quotechar:
                        if d.doublequote and line[index:index + 1] == d.quotechar:
                            field.append(char)
                            index += 1
                        else:
                            in_quote = False
                            after_quote = d.doublequote
                    else:
                        field.append(char)
                elif char == d.delimiter or char in "\r\n":
                    row.append(self._field(field, quoted))
                    field, quoted, after_quote = [], False, False
                    if char in "\r\n":
                        if line[index:].strip("\r\n"):
                            raise Error("new-line character in unquoted field")
                        return row
                elif after_quote and d.strict:
                    raise Error("delimiter expected after quote")
                elif d.escapechar is not None and char == d.escapechar:
                    escaped = True
                    after_quote = False
                elif not field and not after_quote and char == d.quotechar and d.quoting != QUOTE_NONE:
                    in_quote, quoted = True, True
                elif not field and not after_quote and char == " " and d.skipinitialspace:
                    continue
                else:
                    field.append(char)
                    after_quote = False
                if len(field) > _limit:
                    raise Error("field larger than field limit")
            if escaped:
                field.append("\n")
                escaped = False
            elif not in_quote:
                row.append(self._field(field, quoted))
                return row

    def _field(self, pieces, quoted):
        value = "".join(pieces)
        if not quoted and value and self.dialect.quoting == QUOTE_NONNUMERIC:
            return float(value)
        return value


def reader(csvfile, dialect="excel", **fmtparams):
    return _Reader(csvfile, _settings(dialect, fmtparams))


class _Writer:
    def __init__(self, output, dialect):
        self._output = output
        self.dialect = dialect

    def _piece(self, value, single):
        d = self.dialect
        numeric = isinstance(value, (int, float))
        text = "" if value is None else str(value)
        mode = d.quoting
        quote = (mode == QUOTE_ALL or mode == QUOTE_NONNUMERIC and not numeric
                 or mode == QUOTE_STRINGS and isinstance(value, str) or mode == QUOTE_NOTNULL and value is not None)
        if single and not text:
            if mode == QUOTE_NONE:
                raise Error("single empty field record must be quoted")
            quote = True
        out = []
        for char in text:
            special = char == d.delimiter or char in "\r\n" or char in d.lineterminator
            if d.escapechar is not None and char == d.escapechar:
                out.append(d.escapechar)
            elif mode == QUOTE_NONE and (special or char == d.quotechar):
                if d.escapechar is None:
                    raise Error("need to escape, but no escapechar set")
                out.append(d.escapechar)
            elif mode != QUOTE_NONE and char == d.quotechar:
                if d.doublequote:
                    out.append(char)
                    quote = True
                elif d.escapechar is None:
                    raise Error("need to escape, but no escapechar set")
                else:
                    out.append(d.escapechar)
            elif special:
                quote = True
            out.append(char)
        piece = "".join(out)
        return d.quotechar + piece + d.quotechar if quote else piece

    def writerow(self, row, /):
        row = list(row)
        return self._output.write(self.dialect.delimiter.join(self._piece(value, len(row) == 1) for value in row) + self.dialect.lineterminator)

    def writerows(self, rows, /):
        for row in rows:
            self.writerow(row)


def writer(csvfile, dialect="excel", **fmtparams):
    return _Writer(csvfile, _settings(dialect, fmtparams))


class DictReader:
    def __init__(self, f, fieldnames=None, restkey=None, restval=None, dialect="excel", **kwargs):
        self._fieldnames = list(fieldnames) if fieldnames is not None else None
        self.restkey, self.restval = restkey, restval
        self.reader = reader(f, dialect, **kwargs)
        self.dialect = dialect
        self.line_num = 0

    @property
    def fieldnames(self):
        if self._fieldnames is None:
            self._fieldnames = next(self.reader, None)
            self.line_num = self.reader.line_num
        return self._fieldnames

    @fieldnames.setter
    def fieldnames(self, value):
        self._fieldnames = value

    def __iter__(self):
        return self

    def __next__(self):
        names = self.fieldnames
        row = next(self.reader)
        self.line_num = self.reader.line_num
        while not row:
            row = next(self.reader)
        result = dict(zip(names, row))
        if len(row) > len(names):
            result[self.restkey] = row[len(names):]
        else:
            for key in names[len(row):]:
                result[key] = self.restval
        return result


class DictWriter:
    def __init__(self, f, fieldnames, restval="", extrasaction="raise", dialect="excel", **kwargs):
        self.fieldnames, self.restval = list(fieldnames), restval
        self.extrasaction = extrasaction.lower()
        if self.extrasaction not in ("raise", "ignore"):
            raise ValueError("extrasaction must be raise or ignore")
        self.writer = writer(f, dialect, **kwargs)

    def writeheader(self):
        return self.writer.writerow(self.fieldnames)

    def writerow(self, rowdict):
        if self.extrasaction == "raise" and any(key not in self.fieldnames for key in rowdict):
            raise ValueError("dict contains fields not in fieldnames")
        return self.writer.writerow(rowdict.get(name, self.restval) for name in self.fieldnames)

    def writerows(self, rows):
        for row in rows:
            self.writerow(row)


class Sniffer:

    def __init__(self):
        self.preferred = [',', '\t', ';', ' ', ':']

    def sniff(self, sample, delimiters=None):
        sample = sample.replace('\r\n', '\n').replace('\r', '\n')
        quotechar, doublequote, delimiter, skipinitialspace = self._guess_quote_and_delimiter(sample, delimiters)
        if not delimiter:
            delimiter, skipinitialspace = self._guess_delimiter(sample, delimiters)
        if not delimiter:
            raise Error('Could not determine delimiter')

        class dialect(Dialect):
            _name = 'sniffed'
            lineterminator = '\r\n'
            quoting = QUOTE_MINIMAL
        dialect.doublequote = doublequote
        dialect.delimiter = delimiter
        dialect.quotechar = quotechar or '"'
        dialect.skipinitialspace = skipinitialspace
        return dialect

    def _guess_quote_and_delimiter(self, data, delimiters):
        quotes = {}
        delims = {}
        quoted_fields = []
        position = 0
        while position < len(data):
            quote = data[position]
            if quote not in ('"', "'"):
                position += 1
                continue
            before = position - 1
            while before >= 0 and data[before] == " ":
                before -= 1
            left = data[before] if before >= 0 else "\n"
            padding = position - before - 1
            if left != "\n" and (left.isalnum() or left in ('"', "'", "_")):
                position += 1
                continue
            end = position + 1
            doubled = False
            while end < len(data):
                if data[end] == quote:
                    if data[end:end + 2] == quote * 2:
                        doubled = True
                        end += 2
                        continue
                    break
                end += 1
            if end == len(data):
                position += 1
                continue
            right = data[end + 1:end + 2] or "\n"
            valid = right == "\n" or not (right.isalnum() or right in ('"', "'", "_"))
            if valid and (left == right or left == "\n" or right == "\n"):
                quotes[quote] = quotes.get(quote, 0) + 1
                delim = left if left != "\n" else right
                if delim != "\n" and (delimiters is None or delim in delimiters):
                    delims[delim] = delims.get(delim, 0) + 1
                    quoted_fields.append((quote, delim, (data[end + 2:end + 3] == " " if left == "\n" else padding > 0), doubled))
                position = end + 1
            else:
                position += 1
        if not quotes:
            return '', False, None, False
        quote = max(quotes, key=quotes.get)
        delim = max(delims, key=delims.get) if delims else ''
        matches = [item for item in quoted_fields if item[0] == quote and item[1] == delim]
        return quote, any(item[3] for item in matches), delim, bool(matches) and all(item[2] for item in matches)

    def _guess_delimiter(self, data, delimiters):
        data = list(filter(None, data.split('\n')))
        ascii = sorted({c for line in data for c in line if ord(c) < 127})
        chunkLength = min(10, len(data))
        iteration = 0
        charFrequency = {}
        modes = {}
        delims = {}
        start, end = (0, chunkLength)
        while start < len(data):
            iteration += 1
            for line in data[start:end]:
                for char in ascii:
                    metaFrequency = charFrequency.get(char, {})
                    freq = line.count(char)
                    metaFrequency[freq] = metaFrequency.get(freq, 0) + 1
                    charFrequency[char] = metaFrequency
            for char in charFrequency.keys():
                items = list(charFrequency[char].items())
                if len(items) == 1 and items[0][0] == 0:
                    continue
                if len(items) > 1:
                    modes[char] = max(items, key=lambda x: x[1])
                    items.remove(modes[char])
                    modes[char] = (modes[char][0], modes[char][1] - sum((item[1] for item in items)))
                else:
                    modes[char] = items[0]
            modeList = modes.items()
            total = float(min(chunkLength * iteration, len(data)))
            consistency = 1.0
            threshold = 0.9
            while len(delims) == 0 and consistency >= threshold:
                for k, v in modeList:
                    if v[0] > 0 and v[1] > 0:
                        if v[1] / total >= consistency and (delimiters is None or k in delimiters):
                            delims[k] = v
                consistency -= 0.01
            if len(delims) == 1:
                delim = list(delims.keys())[0]
                skipinitialspace = data[0].count(delim) == data[0].count('%c ' % delim)
                return (delim, skipinitialspace)
            start = end
            end += chunkLength
        if not delims:
            return ('', 0)
        if len(delims) > 1:
            for d in self.preferred:
                if d in delims.keys():
                    skipinitialspace = data[0].count(d) == data[0].count('%c ' % d)
                    return (d, skipinitialspace)
        items = [(v, k) for k, v in delims.items()]
        items.sort()
        delim = items[-1][1]
        skipinitialspace = data[0].count(delim) == data[0].count('%c ' % delim)
        return (delim, skipinitialspace)

    def has_header(self, sample):
        rdr = reader(sample.splitlines(True), self.sniff(sample))
        header = next(rdr)
        columns = len(header)
        columnTypes = {}
        for i in range(columns):
            columnTypes[i] = None
        checked = 0
        for row in rdr:
            if checked > 20:
                break
            checked += 1
            if len(row) != columns:
                continue
            for col in list(columnTypes.keys()):
                thisType = complex
                try:
                    thisType(row[col])
                except (ValueError, OverflowError):
                    thisType = len(row[col])
                if thisType != columnTypes[col]:
                    if columnTypes[col] is None:
                        columnTypes[col] = thisType
                    else:
                        del columnTypes[col]
        hasHeader = 0
        for col, colType in columnTypes.items():
            if isinstance(colType, int):
                if len(header[col]) != colType:
                    hasHeader += 1
                else:
                    hasHeader -= 1
            else:
                try:
                    colType(header[col])
                except (ValueError, TypeError):
                    hasHeader += 1
                else:
                    hasHeader -= 1
        return hasHeader > 0
