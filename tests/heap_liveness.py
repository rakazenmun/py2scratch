def make(n):
    container = [{"seed": n}]
    def take(i):
        return container[0]["seed"] + i
    return take

def gen(f):
    try:
        yield f(1)
        yield f(2)
    finally:
        print("done")

saved = make(20)
stream = gen(saved)
print(next(stream))
for i in range(800):
    disposable = make(i)
    if disposable(1) < 0:
        print("bad")
    discard = [i, i + 1, {"n": i}]
    if i % 4 == 0:
        try:
            raise ValueError()
        except Exception:
            pass
print(next(stream))
print(next(stream, "end"), saved(3))
