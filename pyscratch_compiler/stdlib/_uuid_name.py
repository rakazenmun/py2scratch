_MASK = 0xffffffff
_INITIAL = (0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476)
_MD5_SHIFTS = (7, 12, 17, 22, 5, 9, 14, 20, 4, 11, 16, 23, 6, 10, 15, 21)
_MD5_CONSTANTS = (
    0xd76aa478, 0xe8c7b756, 0x242070db, 0xc1bdceee, 0xf57c0faf, 0x4787c62a, 0xa8304613, 0xfd469501,
    0x698098d8, 0x8b44f7af, 0xffff5bb1, 0x895cd7be, 0x6b901122, 0xfd987193, 0xa679438e, 0x49b40821,
    0xf61e2562, 0xc040b340, 0x265e5a51, 0xe9b6c7aa, 0xd62f105d, 0x02441453, 0xd8a1e681, 0xe7d3fbc8,
    0x21e1cde6, 0xc33707d6, 0xf4d50d87, 0x455a14ed, 0xa9e3e905, 0xfcefa3f8, 0x676f02d9, 0x8d2a4c8a,
    0xfffa3942, 0x8771f681, 0x6d9d6122, 0xfde5380c, 0xa4beea44, 0x4bdecfa9, 0xf6bb4b60, 0xbebfbc70,
    0x289b7ec6, 0xeaa127fa, 0xd4ef3085, 0x04881d05, 0xd9d4d039, 0xe6db99e5, 0x1fa27cf8, 0xc4ac5665,
    0xf4292244, 0x432aff97, 0xab9423a7, 0xfc93a039, 0x655b59c3, 0x8f0ccc92, 0xffeff47d, 0x85845dd1,
    0x6fa87e4f, 0xfe2ce6e0, 0xa3014314, 0x4e0811a1, 0xf7537e82, 0xbd3af235, 0x2ad7d2bb, 0xeb86d391,
)


def _rotate(word, count):
    word &= _MASK
    cutoff = 1 << (32 - count)
    return ((word % cutoff) << count) | (word // cutoff)


def _blocks(data, order):
    size = len(data)
    padded = data + b"\x80" + b"\0" * ((55 - size) % 64) + (size * 8).to_bytes(8, order)
    for offset in range(0, len(padded), 64):
        yield [int.from_bytes(padded[start:start + 4], order) for start in range(offset, offset + 64, 4)]


def _digest(state, order):
    return bytes(part for word in state for part in word.to_bytes(4, order))


def md5_name(data):
    state = _INITIAL
    for words in _blocks(data, "little"):
        a, b, c, d = state
        for index, constant in enumerate(_MD5_CONSTANTS):
            if index < 16:
                mix, word = (b & c) | (~b & d), index
            elif index < 32:
                mix, word = (d & b) | (~d & c), (5 * index + 1) % 16
            elif index < 48:
                mix, word = b ^ c ^ d, (3 * index + 5) % 16
            else:
                mix, word = c ^ (b | ~d), (7 * index) % 16
            shifted = _rotate(a + mix + constant + words[word], _MD5_SHIFTS[index // 16 * 4 + index % 4])
            a, b, c, d = d, (b + shifted) & _MASK, b, c
        state = tuple((old + new) & _MASK for old, new in zip(state, (a, b, c, d)))
    return _digest(state, "little")


def sha1_name(data):
    state = _INITIAL + (0xc3d2e1f0,)
    for words in _blocks(data, "big"):
        for index in range(16, 80):
            words.append(_rotate(words[index - 3] ^ words[index - 8] ^ words[index - 14] ^ words[index - 16], 1))
        a, b, c, d, e = state
        for index, word in enumerate(words):
            if index < 20:
                mix, constant = (b & c) | (~b & d), 0x5a827999
            elif index < 40:
                mix, constant = b ^ c ^ d, 0x6ed9eba1
            elif index < 60:
                mix, constant = (b & c) | (b & d) | (c & d), 0x8f1bbcdc
            else:
                mix, constant = b ^ c ^ d, 0xca62c1d6
            a, b, c, d, e = (_rotate(a, 5) + mix + e + constant + word) & _MASK, a, _rotate(b, 30), c, d
        state = tuple((old + new) & _MASK for old, new in zip(state, (a, b, c, d, e)))
    return _digest(state, "big")
