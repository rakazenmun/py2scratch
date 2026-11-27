from typing import *
p=ParamSpec("P")
print(p, p.args, get_origin(p.args) is p)
t=TypeVarTuple("Ts")
print(t)
Movie=TypedDict("Movie",{"name":str,"year":int})
print(Movie(name="Scratch",year=2024), is_typeddict(Movie), sorted(Movie.__required_keys__))
class Info(TypedDict):
    count: int
    note: NotRequired[str]
print(Info(count=2), sorted(Info.__required_keys__), sorted(Info.__optional_keys__))
Point=NamedTuple("Point",[("x",int),("y",int)])
print(Point(1,2), Point.__annotations__)
class Edge(NamedTuple):
    u:int
    v:int=7
print(Edge(5), Edge(3,4)._asdict())
@runtime_checkable
class Closeable(Protocol):
    def close(self): ...
class Obj:
    def close(self): pass
print(isinstance(Obj(),Closeable), isinstance(1,Closeable))
@overload
def f(x:int)->int: ...
@overload
def f(x:str)->str: ...
def f(x): return x
print(len(get_overloads(f)), f(4))
clear_overloads()
print(len(get_overloads(f)))
Alias=TypeAliasType("Alias",list[int])
print(Alias.__name__, Alias.__value__==list[int])
