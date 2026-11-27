def emit(a, /, b=2, *rest, x=3, **named):
    return (a, b, rest, x, named)

def gen():
    yield 7
    yield 8

print(emit(1, *gen(), **{"x": 9, "a": 10, "Ü": "yes"}))
print(emit(1))
print(*["A", "b"], **{"sep": "/", "end": "!"})
print("ok")
try:
    print(emit(3, b=4, **{"b": 5}))
except TypeError:
    print("duplicate caught")

class Parent:
    def name(self):
        return "parent"
class Child(Parent):
    def name(self):
        def owner():
            return __class__
        print(owner() is Child)
        return super().name()
print(Child.name(Child()))
