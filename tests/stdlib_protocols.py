from contextlib import ExitStack, closing, contextmanager, nullcontext, suppress
import getopt
from graphlib import CycleError, TopologicalSorter
from io import StringIO
import sys
from types import MappingProxyType, SimpleNamespace

order = []
@contextmanager
def tracked(name):
    order.append("enter " + name)
    try:
        yield name.upper()
    finally:
        order.append("exit " + name)

with ExitStack() as stack:
    print(stack.enter_context(tracked("first")))
    print(stack.enter_context(tracked("second")))
    stack.callback(order.append, "callback")
print(order)
assert order == ["enter first", "enter second", "callback", "exit second", "exit first"]
with suppress(KeyError):
    raise KeyError("hidden")
with nullcontext(12) as result:
    assert result == 12
buf = StringIO()
with closing(buf):
    assert not buf.closed
assert buf.closed

sorter = TopologicalSorter({"last": ["first", "first"], "middle": ["first"]})
sorter.prepare()
assert sorter.get_ready() == ("first",)
sorter.done("first")
print(sorter.get_ready())
sorter.done("last", "middle")
assert not sorter
try:
    list(TopologicalSorter({"a": ["b"], "b": ["a"]}).static_order())
except CycleError as error:
    assert error.args[1][0] == error.args[1][-1]
    print("cycle found", sorted(set(error.args[1])))

print(getopt.gnu_getopt(["run", "--out=name", "-v", "--", "-q"], "v", ["output="]))
try:
    getopt.getopt(["-x"], "q")
except getopt.GetoptError as error:
    print(error.opt, str(error))

ns = SimpleNamespace(answer=41)
ns.answer = 42
print(ns)
assert ns == SimpleNamespace(answer=42)

data = {"x": 1}
proxy = MappingProxyType(data)
data["y"] = 2
print(dict(proxy), bool(proxy))
try:
    proxy["x"] = 7
except TypeError:
    print("mapping remains read-only")


class Error(ValueError):
    def __init__(self, *, message):
        self.message = message

    def __str__(self):
        return self.message


try:
    raise Error(message="custom exception")
except ValueError as error:
    print(str(error), error.args)

try:
    sys.exit("safe")
except SystemExit as exc:
    print(exc.code)

sys.exit(0)
