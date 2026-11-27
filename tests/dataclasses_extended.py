from dataclasses import dataclass, fields, field, KW_ONLY, InitVar, asdict, astuple, replace, FrozenInstanceError, make_dataclass
from typing import ClassVar
from copy import deepcopy

@dataclass(frozen=True, order=True)
class Point:
    x: int
    y: int = 1
    label: ClassVar[str] = "point"
a=Point(2); b=Point(2,1)
print(a, a==b, hash(a)==hash(b), a.label, tuple(f.name for f in fields(a)))
try:a.x=8
except FrozenInstanceError:print("frozen assignment")
try:del a.y
except FrozenInstanceError:print("frozen deletion")
print(replace(a,x=4), deepcopy(a)==a)
object.__setattr__(a,"x",5)
print(a.x)

@dataclass
class Data:
    x: int
    seed: InitVar[int]
    y: int = field(init=False)
    _: KW_ONLY
    name: str = "item"
    def __post_init__(self,seed):
        self.y=self.x+seed
d=Data(3,7,name="test")
print(d,asdict(d),astuple(d),[f.name for f in fields(d)])
print(replace(d,x=4,seed=8))
try:replace(d,x=1)
except ValueError:print("initvar required")
try:hash(d)
except TypeError:print("unhashable")

@dataclass(slots=True)
class Slot:
    x:int
    y:int=field(default=4,init=False)
s=Slot(2)
print(Slot.__slots__,s.x,s.y)
try:s.extra=5
except AttributeError:print("slot restricted")
s.x=9
print(s.x)

@dataclass(frozen=True,slots=True)
class FrozenSlot:
    x:int
    y:int=4
f=FrozenSlot(5)
print(f,hash(f)==hash(FrozenSlot(5)))
try:object.__setattr__(f,"extra",1)
except AttributeError:print("raw slot restricted")

D=make_dataclass("Dynamic",[("x",int),("y",int,field(default=3))],frozen=True)
print(D(2),asdict(D(1)))
