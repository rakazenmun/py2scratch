import io
import codecs
from pathlib import Path
print(issubclass(io.BytesIO, io.BufferedIOBase), issubclass(io.StringIO, io.TextIOBase))
s = io.StringIO("a\r\nb\rc\n", newline=None)
print(repr(s.read()), s.newlines)
b=io.BytesIO()
w=io.TextIOWrapper(b, encoding="utf-8", newline="\r\n")
print(w.write("héllo\nworld"))
w.flush()
print(b.getvalue().hex())
w.seek(0)
print(repr(w.readline()), w.read())
print(w.detach() is b)
raw = io.BytesIO("é\nworld".encode())
r = codecs.getreader("utf-8")(raw)
print(repr(r.readline()), r.read())
b=io.BytesIO()
writer=codecs.getwriter("utf-16")(b)
writer.write("X")
writer.write("é")
print(b.getvalue().hex())
dec=io.IncrementalNewlineDecoder(None, True)
print(repr(dec.decode("a\r")), repr(dec.decode("\nb\r")), repr(dec.decode("c\n",True)), dec.newlines)
p=Path("pyscratch-stream-test.txt")
try:
    with io.FileIO(p, "w+") as f:
        print(f.write(b"hello"))
        f.seek(0)
        print(f.read(2))
    with io.BufferedReader(io.FileIO(p,"r")) as f:
        print(f.peek(2), f.read(2), f.read())
finally:
    p.unlink()
