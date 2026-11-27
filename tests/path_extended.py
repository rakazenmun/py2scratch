import ntpath
import posixpath
from pathlib import Path, PurePosixPath, PureWindowsPath

class TaggedPath(PurePosixPath):
    def __init__(self, *segments, tag):
        super().__init__(*segments)
        self.tag=tag

    def with_segments(self,*segments):
        return type(self)(*segments,tag=self.tag)

p=TaggedPath("/home/demo/file.txt",tag=42)
print(p.parent,p.parent.tag,p.with_suffix(".log"),p.with_suffix(".log").tag)
q=p.relative_to("/home")
print(q,q.tag,(p.parent/"next").tag,p.with_segments("/other").tag)
print(PureWindowsPath("C:/demo").with_segments("D:/example"))
print(PurePosixPath("/A").is_relative_to("/a"))
print(ntpath.abspath("C:/one/../two"))
print(ntpath.realpath("C:/one/../two"))
print(ntpath.ismount("C:/"),ntpath.ismount("C:/a"),ntpath.ismount("//server/share"))
print(ntpath.expandvars("%PY_SCRATCH_UNKNOWN%/$PY_SCRATCH_UNKNOWN"))
print(ntpath.isjunction("C:/a"),posixpath.isjunction("/a"))
root=Path("pyscratch-extended-path-test.txt")
try:
    root.write_text("data")
    print(ntpath.exists(root),ntpath.isfile(root),ntpath.isdir(root),ntpath.getsize(root))
    print(ntpath.samefile(root,root),ntpath.lexists(root),ntpath.islink(root))
    print(posixpath.realpath("/this-file-is-absent",strict=posixpath.ALLOW_MISSING))
finally:
    root.unlink(missing_ok=True)
