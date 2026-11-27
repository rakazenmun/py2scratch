class A:
    def path(self):
        return "A"
class B(A):
    def path(self):
        return "B" + super().path()
class C(A):
    def path(self):
        return "C" + super().path()
class D(B, C):
    def path(self):
        return "D" + super().path()
    @classmethod
    def echo(cls):
        return cls
print(D().path(), B.path(D()), D.echo() is D)
print(isinstance(D(), C))
class E(C, B):
    pass
try:
    class Broken(D, E):
        pass
except TypeError:
    print("bad mro caught")
