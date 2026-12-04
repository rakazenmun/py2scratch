import io
import token
import tokenize

for name in token.__all__:
    assert getattr(tokenize, name) == getattr(token, name)
for source in (
    'f"a{x + 3!r:>{width}}b"\n',
    'f"{{x}} {x=}"\n',
    'f"{x:.{p}f}"\n',
    'f"{(lambda a: a)(3)!s}"\n',
    'f"one {f\'nested {a}\'}"\n',
    'f"""one\n{x + 2}\nend"""\n',
    'f"{x # comment\n+3}"\n',
    'f"{a:}"\n',
    'f"{a:{{}}}"\n',
    'f"\\N{LATIN SMALL LETTER A}={value}"\n',
):
    tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    print([(t.type, t.string, t.start, t.end, t.line) for t in tokens])
    pairs = [(t.type, t.string) for t in tokens]
    for mode in (tokens, pairs):
        reconstructed = tokenize.untokenize(mode)
        print(repr(reconstructed))
