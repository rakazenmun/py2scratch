from collections import namedtuple, OrderedDict
from itertools import batched, tee, count
from typing import List, Optional, Union, TypeVar, cast, get_args, get_origin, get_type_hints, ClassVar
from dataclasses import dataclass, field, fields, asdict, astuple, replace, make_dataclass
from types import GenericAlias, UnionType
import cmath

def solve(nums: List[int]) -> Optional[int]:
    values: list[int] = [x for x in nums]
    return sum(values) if values else None

print(solve([2, 3, 5]), solve([]))
print(get_origin(solve.__annotations__["nums"]) is list)
print(get_args(solve.__annotations__["nums"]) == (int,))
print(get_args(solve.__annotations__["return"]) == (int, type(None)))
print(get_origin(int | str) is UnionType, get_args(int | None) == (int, type(None)))
print(get_origin(list[str]) is list, isinstance(list[str], GenericAlias))
print(get_type_hints(solve)["return"] == Optional[int])
T = TypeVar("T", int, str)
print(T.__name__, T.__constraints__ == (int, str), cast(int, 4))

Point = namedtuple("Point", "x y", defaults=[9])
p = Point(2)
q = Point(y=3, x=1)
print(p, q, p.x, p.y, p == (2, 9), isinstance(p, tuple), isinstance(p, Point))
print(type(p) is Point, issubclass(Point, tuple), p < Point(3, 0))
print({p: "found"}[(2, 9)], q._asdict(), q._replace(y=7), Point._make([7, 8]))
print(q.index(3), q.count(1))

data = OrderedDict([("a", 1), ("b", 2), ("c", 3)])
data.move_to_end("b", last=False)
print(list(data.items()), data.popitem(), data)
print(list(batched(range(7), 3)))
a, b = tee(count(5))
print(next(a), next(a), next(b), next(a), next(b))
a = list(tee([], 0))
print(a)

@dataclass(order=True)
class Edge:
    source: int
    target: int
    weight: int = 1
    info: list[int] = field(default_factory=list, compare=False)
    kind: ClassVar[str] = "edge"

e = Edge(1, 3)
w = Edge(2, 1, weight=4)
e.info.append(7)
print(e, w.info, e < w, fields(Edge)[1].name, e.kind)
print(asdict(e), astuple(e), replace(e, weight=5))
Vertex = make_dataclass("Vertex", [("id", int), ("color", str, "red")])
print(Vertex(5))

z = 3 + 4j
print(z, abs(z), z.conjugate(), z + (1-2j), z * 2, z / (2+1j), 1j ** 4)
print(complex("2-3j"), cmath.sqrt(-4), cmath.isclose(cmath.exp(1j * cmath.pi), -1))
print(tuple(round(x, 6) for x in cmath.polar(z)))
