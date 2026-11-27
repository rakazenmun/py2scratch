import string
import base64
import binascii

for value in (0, 1, -12, 1234567):
    print(format(value, "+08d"), format(value, "#012x"), format(value, "12,d"))
for value in (0.0, -0.0, 1.234567, -12.3456, 1234567.89, .00000123456):
    print(format(value, ".3f"), format(value, ".4e"), format(value, ".5g"), format(value, "+12,.2f"))
print(f"{12:08b} {2.5:.2f} {'é'!a}")
print("{0[1]} / {name:>8} / {1:.{width}f}".format([2,3],1.2345,name="hi",width=2))
print("{} {}".format(3,"x"), "{name}".format_map({"name":"ready"}))
fmt=string.Formatter()
print(list(fmt.parse("a {x!r:>4} b {{c}}")))
print(fmt.format("{a[0]}:{b:.2g}",a=[9],b=.1234))
print("%s:%04d %.2f" % ("x",7,2.5), "%(name)s %(score)d" % {"name":"A","score":4})
print("ßHELLO".capitalize(), "o'NEIL ΣΟΣ".title(), "HelloßΣ".swapcase())
print("Abc".istitle(), "abc".islower(), "ABC!".isupper(), "12".islower())
print(string.capwords("  aBC   dEF  "))
print("abcabc".translate(str.maketrans("abc","ABC","b")))
t=string.Template("Hello $name $$" + "{cost} $" + "{score}")
print(t.substitute(name="A",score=12),t.safe_substitute(name="B"),t.is_valid(),t.get_identifiers())
print(string.Template("$!").is_valid())
for data in [b"", b"abc", b"hello world", b"\x00\x00\x00\x00    x"]:
    a=base64.a85encode(data)
    b=base64.b85encode(data)
    print(a,b,base64.a85decode(a)==data,base64.b85decode(b)==data)
data=b"hello    \x00\x00\x00\x00!"
encoded=base64.a85encode(data,foldspaces=True,adobe=True,wrapcol=9)
print(encoded,base64.a85decode(encoded,foldspaces=True,adobe=True)==data)
print(base64.b85encode(b"abc",pad=True))
for data in (b"",b"abc",b"\x00hello"):
    encoded=binascii.b2a_uu(data,backtick=True)
    print(encoded,binascii.a2b_uu(encoded)==data)
print(binascii.b2a_qp(b"x \n\xff",quotetabs=True),binascii.a2b_qp(b"x=20\n=FF"))
