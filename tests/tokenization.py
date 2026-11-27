import io
import token
import tokenize

source = "x = 1\n# comment\nif x:\n    y = (x +\n         2.5e-2)\n    z = 'a'\n    w = 0x2f\n"
tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
for t in tokens:
    print(token.tok_name[t.type], repr(t.string), t.start, t.end, token.tok_name[t.exact_type])
print("roundtrip:", [(t.type, t.string) for t in tokenize.generate_tokens(io.StringIO(tokenize.untokenize(tokens)).readline)] == [(t.type, t.string) for t in tokens])
binary = b"# coding: utf-8\nx = 7\n"
print(tokenize.detect_encoding(io.BytesIO(binary).readline))
print([(t.type, t.string) for t in tokenize.tokenize(io.BytesIO(binary).readline)])
pairs = [(token.NAME, "x"), (token.OP, "="), (token.NUMBER, "9"), (token.NEWLINE, "\n")]
print([(t.type, t.string) for t in tokenize.generate_tokens(io.StringIO(tokenize.untokenize(pairs)).readline)])
source = "x = '''one\ntwo'''\n"
print([(t.type, t.string, t.start, t.end) for t in tokenize.generate_tokens(io.StringIO(source).readline)])
