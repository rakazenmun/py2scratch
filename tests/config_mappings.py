from collections import Counter, OrderedDict, UserDict, defaultdict, deque
from configparser import ConfigParser

parser = ConfigParser(defaults={"shared": "on"})
parser.update({"one": {"alpha": "1", "beta": "2"}}, two={"gamma": "3"})
section = parser["one"]
assert section is parser["one"]
assert section.name == "one" and section.parser is parser
assert section.pop("alpha") == "1" and section.pop("missing", "fallback") == "fallback"
assert section.setdefault("delta", "4") == "4" and section["delta"] == "4"
assert section.setdefault("shared", "off") == "on"
parser["one"] = section
assert dict(section) == {"beta": "2", "delta": "4", "shared": "on"}
name, removed = parser.popitem()
assert (name, removed.name) == ("one", "one")
parser.clear()
assert list(parser) == ["DEFAULT"] and parser.defaults() == {"shared": "on"}
assert parser.SECTCRE.match("[nested[header]] trailing").group("header") == "nested[header]"
assert parser.OPTCRE.match("alpha = last").groupdict() == {"option": "alpha", "vi": "=", "value": "last"}
assert parser.OPTCRE_NV.match("alpha").group("value") is None

parser["one"] = {"k": "7"}
parser.converters.update({"triple": lambda text: int(text) * 3})
assert parser["one"].gettriple("k") == 21
assert parser.converters.GETTERCRE.match("getint").group("name") == "int"
assert parser.converters.pop("triple")("4") == 12
assert not hasattr(parser["one"], "gettriple")
print(OrderedDict.fromkeys("ab", 2), defaultdict.fromkeys("ab", 2).popitem())
assert UserDict.fromkeys("ab", 2).popitem() == ("a", 2)
assert deque(range(3), maxlen=2).maxlen == 2
try:
    Counter.fromkeys("ab")
except NotImplementedError:
    print("counter fromkeys is undefined")
