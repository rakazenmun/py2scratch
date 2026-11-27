def inner():
    try:
        received = yield 1
        yield received + 1
        return 42
    except ValueError:
        yield 8
    finally:
        print("inner final")

def outer():
    try:
        returned = yield from inner()
        print("returned", returned)
    finally:
        print("outer final")

g = outer()
print(next(g))
print(g.send(20))
print(next(g, "done"))
h = outer()
print(next(h))
print(h.throw(ValueError("oops")))
h.close()

class Guard:
    def __init__(self, name):
        self.name = name
    def __enter__(self):
        print("enter", self.name)
        return self.name
    def __exit__(self, typ, exc, tb):
        print("exit", self.name, typ is ValueError)
        return typ is ValueError

with Guard("A") as a, Guard("B") as b:
    print(a + b)
    raise ValueError("ignored")

def cleanup():
    try:
        with Guard("C"):
            return 13
    finally:
        print("longer")

print(cleanup())
def val():
    yield 1
    return "hello"
v = val()
next(v)
try:
    next(v)
except StopIteration as e:
    print(e.value)
