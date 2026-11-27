import argparse
import copy
import copyreg
import inspect
import reprlib
import stat
import token
import uuid
import ipaddress
from collections import deque
from typing import Optional

parser = argparse.ArgumentParser(prog="solve", add_help=False, exit_on_error=False)
parser.add_argument("file")
parser.add_argument("-n", "--number", type=int, default=2)
parser.add_argument("-v", action="count", default=0)
parser.add_argument("--tags", nargs="+", choices=["a", "b"])
parser.add_argument("--flag", action="store_true")
group = parser.add_mutually_exclusive_group()
group.add_argument("--left", action="store_true")
group.add_argument("--right", action="store_true")
print(parser.parse_args(["input.txt", "-vv", "--number=5", "--tags", "a", "b", "--right", "--flag"]))
args, extra = parser.parse_known_args(["input.txt", "--unrecognized"])
print(args.number, extra)
try:
    parser.parse_args(["input.txt", "--left", "--right"])
except argparse.ArgumentError:
    print("exclusive")
try:
    parser.parse_args(["input.txt", "--number", "x"])
except argparse.ArgumentError:
    print("conversion")

class Box:
    def __init__(self, value):
        self.value = value

def reduce_box(value):
    return Box, (value.value + 1,)

copyreg.pickle(Box, reduce_box)
box = Box(4)
print(copy.copy(box).value, copy.deepcopy(box).value, copyreg.dispatch_table[Box] is reduce_box)
copyreg.add_extension("shape", "Box", 19)
copyreg.add_extension("shape", "Box", 19)
try:
    copyreg.add_extension("other", "Box", 19)
except ValueError:
    print("extension collision")
copyreg.remove_extension("shape", "Box", 19)
copyreg.clear_extension_cache()

def function(a: int, /, b=2, *rest, c: str="q", **other) -> bool:
    return True
sig = inspect.signature(function)
print(sig)
bound = sig.bind(1, 3, 5, c="z", x=9)
print(bound.arguments, bound.args, bound.kwargs)
partial = sig.bind_partial(1)
partial.apply_defaults()
print(partial.arguments)
print(inspect.isclass(Box), inspect.isfunction(function), inspect.ismethod(box.__init__), inspect.isgenerator(iter(range(3))), inspect.isbuiltin(len))
print(inspect.get_annotations(function)["a"] is int, inspect.get_annotations(function)["return"] is bool, inspect.getmro(Box)[1] is object)
print(inspect.signature(box.__init__))

r = reprlib.Repr(maxlist=3, maxdict=1, maxstring=12)
print(r.repr(list(range(8))), r.repr({"b": 2, "a": 1}), r.repr("abcdefghijklmnopqrst"))
print(r.repr(deque([1, 2, 3])))
class Recursive:
    @reprlib.recursive_repr()
    def __repr__(self):
        return "Recursive(" + repr(self) + ")"
print(Recursive())
print(stat.filemode(stat.S_IFREG | 0o4755), stat.filemode(stat.S_IFDIR | 0o1777), stat.S_IMODE(0o104754), stat.S_ISDIR(0o40755))
print(token.tok_name[token.NAME], token.EXACT_TOKEN_TYPES["**"], token.ISTERMINAL(token.NAME), token.ISEOF(token.ENDMARKER))

u = uuid.UUID("12345678-1234-4678-9234-567812345678")
print(u, u.hex, u.version, u.variant, u.fields)
print(u.bytes.hex(), u.bytes_le.hex(), uuid.UUID(bytes_le=u.bytes_le) == u, uuid.UUID(int=u.int) == u)
print(uuid.NAMESPACE_DNS.urn, uuid.UUID(int=0, version=4))

a = ipaddress.ip_address("192.168.1.3")
n = ipaddress.ip_network("192.168.1.3/29", strict=False)
print(a, int(a), a.packed.hex(), a.reverse_pointer, a in n, n.netmask, n.hostmask)
print(n, n.num_addresses, list(map(str, n.hosts())), n[-1])
print([str(s) for s in n.subnets()], n.supernet())
print([str(s) for s in ipaddress.summarize_address_range(ipaddress.ip_address("192.168.1.3"), ipaddress.ip_address("192.168.1.6"))])
print([str(s) for s in ipaddress.collapse_addresses([ipaddress.ip_network("10.0.0.0/25"), ipaddress.ip_network("10.0.0.128/25")])])
v = ipaddress.IPv6Address("2001:db8:0:0:0:0:0:1")
print(v, v.exploded, v.packed.hex(), int(v))
print(ipaddress.IPv6Address("::ffff:192.0.2.1").ipv4_mapped)
i = ipaddress.ip_interface("10.0.0.9/24")
print(i, i.ip, i.network, i.with_netmask)
print(format(65535, "08x"), hex(-255), oct(9), bin(12))
