import random
r = random.Random(42)
print(r.getrandbits(32), r.getrandbits(64))
print(r.randint(1, 100), r.random(), r.randrange(100, -4, -6))
print(r.sample(list(range(20)), 6), r.choices("abc", [1, 4, 2], k=5))
data = list(range(8))
r.shuffle(data)
print(data, r.randbytes(7))
checkpoint = r.getstate()
assert checkpoint[0] == 3 and len(checkpoint[1]) == 625
before = r.getrandbits(10)
r.setstate(checkpoint)
print(before, r.getrandbits(10))
print(random.Random(-(2**53 + 19)).getrandbits(100))
