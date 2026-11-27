import re
from fnmatch import filter
from pathlib import PurePosixPath, PureWindowsPath
import posixpath, ntpath, pprint, quopri, shlex, textwrap, html
print(re.findall(r"\w{2,4}", "ab x 123🙂čČ ée"))
pattern = re.compile(r"(?P<key>\w+)=(\d+)", re.I)
m = pattern.search("!Age=42, id=8")
print(m.group(0,1,2), m.groupdict(), m.span(), m.lastindex, m.lastgroup)
print(re.sub(r"(\w+)-(\d+)", r"\2:\1", "ab-12 cd-3"))
print(re.split(r"[,;]+","one,two;;three"))
print(re.findall(r"a*?","a"))
assert re.fullmatch(r"(ab)\1","abab") is not None
assert re.fullmatch(r"[a-z]+","AbCd",re.I) is not None
print(filter(["a.py","B.py","c.txt","x.PY"], "[a-c].py"))
p = PurePosixPath("//bin/../read.me.txt")
print(p.parts,p.anchor,p.suffixes,p.stem,p.with_suffix(".md"))
print((p.parent / "demo file").as_uri())
w = PureWindowsPath("c:/Foo\\Bar")
print(w.parts, w.match("foo/bar"), w.relative_to("C:/foo"), w.as_uri())
print(posixpath.normpath("//a//b/../"), ntpath.normpath("C:/A/b/.."))
print(posixpath.relpath("/a/b/c","/a/d"), ntpath.commonpath(["C:/foo/a","c:/foo/b"]))
print(pprint.pformat({"b":[1,2,3],"a":2},width=19))
print(html.unescape("&lt;&#x80;&notit;&NotEqualTilde;&amp;"))
print(shlex.split(r"""a "two words" '' c\ d"""), shlex.quote("that's it"))
print(textwrap.wrap("alpha beta gamma delta",9),textwrap.dedent("  a\n  b\n"))
data=b"alpha \t\n=\\\x90"
print(quopri.encodestring(data),quopri.decodestring(quopri.encodestring(data)))
print("IΣ Îßﬃ".lower(), "IΣ Îßﬃ".upper(), "IΣ Îßﬃ".casefold(), "1_".isidentifier(), "π2".isidentifier())
