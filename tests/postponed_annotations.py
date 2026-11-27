from __future__ import annotations
import inspect
from typing import get_type_hints

class Outer:
    name: str = "outer"

    class Inner:
        value: Outer

    def method(self, item: Outer.Inner) -> list[int]:
        return [1, 2]

def factory():
    class Local:
        parent: Outer

    def nested(value: Local) -> Local:
        return value

    return Local, nested

Local, nested = factory()
print(Outer.__annotations__, Outer.Inner.__annotations__, Outer.method.__annotations__)
print(Outer.Inner.__qualname__, Local.__qualname__, nested.__qualname__)
print(nested.__module__, Local.__module__)
print(type(nested(Local())).__name__)
print(inspect.get_annotations(nested, locals={"Local": Local}, eval_str=True)["return"] is Local)
print(get_type_hints(nested, localns={"Local": Local})["value"] is Local)
