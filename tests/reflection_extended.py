import inspect
import sys
import types

global_bonus = 11

# comment for source inspection
def make_counter(delta):
    count = 3
    def add(a, /, b=2, *rest, c=4, **extra):
        increment = len(rest)
        return a + b + c + count + delta + global_bonus + increment
    return add

f = make_counter(7)
code = f.__code__
print(isinstance(code, types.CodeType), inspect.iscode(code))
print(code.co_name, code.co_qualname, code.co_argcount, code.co_posonlyargcount, code.co_kwonlyargcount)
print(code.co_varnames, code.co_freevars, make_counter.__code__.co_cellvars)
print(inspect.getargs(code))
print(inspect.getsource(f).splitlines()[0], inspect.getcomments(make_counter).strip())
print(inspect.getsourcelines(f)[1] == code.co_firstlineno)
closure = inspect.getclosurevars(f)
print(sorted(closure.nonlocals.items()), closure.globals["global_bonus"], "len" in closure.builtins, sorted(closure.unbound))
print(inspect.getblock(["def sample():\n", "    return 2\n", "other = 1\n"]))
print(inspect.formatargvalues(["x"], "rest", None, {"x": 2, "rest": (4,)}))

def walk_stack(x, *rest, **options):
    frame = inspect.currentframe()
    names = inspect.getargvalues(frame)
    print(isinstance(frame, types.FrameType), names.args, names.varargs, names.keywords)
    print(names.locals["x"], names.locals["rest"], names.locals["options"])
    print([entry.function for entry in inspect.stack(0)])
    info = inspect.getframeinfo(frame)
    print(info.function, info.code_context[info.index].strip())
    return sys._getframe(0)

saved = walk_stack(1, "two", three="four")
for _ in range(200):
    list(range(6))
print(saved.f_code.co_name, saved.f_back.f_code.co_name, saved.f_locals["rest"])
assert saved.f_code is walk_stack.__code__


def nested_frame(captured):
    def inner():
        return captured, inspect.currentframe().f_locals["captured"]
    return inner

print(nested_frame(17)())

def values(x):
    print(inspect.getgeneratorstate(g))
    yield x
    yield from iter([x + 1])

g = values(5)
print(inspect.getgeneratorstate(g), inspect.getgeneratorlocals(g), g.gi_code.co_name)
print(next(g), inspect.getgeneratorstate(g), g.gi_frame.f_locals["x"])
print(next(g), g.gi_yieldfrom is not None)
g.close()
print(inspect.getgeneratorstate(g), inspect.getgeneratorlocals(g))

class Parent:
    field = 1
    @classmethod
    def one(cls): return 1

class Child(Parent):
    @staticmethod
    def two(): return 2
    @property
    def size(self): return 5

print([(attr.name, attr.kind, attr.defining_class.__name__)
       for attr in inspect.classify_class_attrs(Child) if attr.name in ("field", "one", "two", "size")])
assert inspect.ismethoddescriptor(str.upper)
assert isinstance(str.upper, types.MethodDescriptorType)
print(inspect.BufferFlags.READ.value, inspect.BufferFlags.WRITE.value)
