from pathlib import Path
import posixpath
from contextlib import suppress
root = Path("pyscratch-files-fixture")
root.mkdir(exist_ok=True)
try:
    (root / "sub").mkdir()
    p = root / "sub" / "hello.txt"
    print(p.write_text("hello\nworld", encoding="utf-8"))
    print(p.exists(), p.is_file(), p.is_dir(), p.read_text())
    print(sorted(x.name for x in root.rglob("*.txt")))
    with open(p, "a", encoding="utf-8") as f:
        print(f.write("é"))
    print(p.read_bytes().hex(), posixpath.getsize(p))
    q = p.rename(p.with_suffix(".log"))
    print(p.exists(), q.exists(), posixpath.samefile(q, root / "sub" / "hello.log"))
    print(q.stat().st_size, q.resolve().is_absolute())
    print(sorted(x.name for x in root.iterdir()))
    q.unlink()
    (root / "sub").rmdir()
finally:
    root.rmdir()
print(root.exists())
