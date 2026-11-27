import zlib, gzip, io
from pathlib import Path

data = b'hello test 123\n'
for bits in (15, -15, 31):
    c = zlib.compressobj(wbits=bits)
    first = c.compress(data[:5]) + c.flush(zlib.Z_SYNC_FLUSH)
    last = c.compress(data[5:]) + c.flush()
    d = zlib.decompressobj(bits)
    print(d.decompress(first), d.eof)
    print(d.decompress(last + b'tail'), d.eof, d.unused_data)
    print(zlib.decompress(first+last,bits) == data)
encoded = zlib.compress(data)
d = zlib.decompressobj()
output = d.decompress(encoded, 4)
while d.unconsumed_tail:
    output += d.decompress(d.unconsumed_tail,4)
output += d.flush()
print(output, d.eof)
dictionary = b'hello test'
c = zlib.compressobj(zdict=dictionary)
encoded = c.compress(data) + c.flush()
d = zlib.decompressobj(zdict=dictionary)
print(d.decompress(encoded) == data)
b = io.BytesIO()
with gzip.GzipFile(fileobj=b, mode='wb', mtime=0) as f:
    print(f.write(data[:6]))
    f.flush()
    f.write(data[6:])
with gzip.GzipFile(fileobj=io.BytesIO(b.getvalue()), mode='rb') as f:
    print(f.read(5), f.tell(), f.read(), f.mtime)
p=Path('pyscratch-gzip-test.gz')
try:
    with gzip.open(p, 'wt', encoding='utf-8') as f:
        f.write('héllo\n')
    with gzip.open(p, 'rt', encoding='utf-8') as f:
        print(repr(f.read()))
finally:
    p.unlink()
