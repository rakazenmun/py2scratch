import shlex
from pathlib import Path
lex=shlex.shlex("one two",infile="parent",posix=True,punctuation_chars=True)
print(lex.punctuation_chars,lex.get_token())
lex.push_source("alpha 'beta gamma'", "child")
print(lex.infile,lex.error_leader(),lex.get_token(),lex.get_token())
print(lex.get_token(),lex.infile,lex.get_token())
lex=shlex.shlex("before after",infile="main",posix=True)
lex.push_source("discard","extra")
lex.pop_source()
print(list(lex))
root=Path("pyscratch-shlex-test")
root.mkdir(exist_ok=True)
try:
    child=root/"child"
    child.write_text("first 'second item'")
    lex=shlex.shlex("include child tail",infile=str(root/"main"),posix=True)
    lex.source="include"
    print(list(lex))
finally:
    child.unlink(missing_ok=True)
    root.rmdir()
