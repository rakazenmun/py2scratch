import zlib
import gzip

data = b"Scratch Scratch Scratch"
print(zlib.adler32(data), zlib.crc32(data))
print(zlib.decompress(zlib.compress(data)) == data)
print(zlib.compress(b"abc", level=0).hex())
print(zlib.decompress(zlib.compress(data, level=1, wbits=-15), wbits=-15))
print(gzip.decompress(gzip.compress(b"hi", compresslevel=0, mtime=0)))
print(gzip.decompress(gzip.compress(b"one", mtime=0) + gzip.compress(b"two", mtime=0)))
print(zlib.decompress(b'x\x01\x0bN.J,I\xceP\x08\xa8,\xc9\xc8\xcfS\x08F\xe1\x02\x00\xa2\xc3\n\xf5') == b'Scratch Python Scratch Python')
print(zlib.decompress(b'x\x9c\x15\x89K\n\x80@\x14\xc3\xce\x9a~\xd4A\xc7\xfb/}6\x04\x02\xdd\xfb&\x0ex\xa0v\xc5\x99\xf6\xd5\xa1L\xbbqA\x17\xff\xb2$\xe6\x1f\xbb\xc8\x93\xfd\x01-\x94\x19\x05') == b'mmkadcdaacacaaeccebagdeenbfbdebacedceaabhaaaaadibbaagdaageiadldm')
